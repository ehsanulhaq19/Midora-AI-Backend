import hashlib
from typing import Callable, Optional
from fastapi import Request, Response, HTTPException
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.datastructures import MutableHeaders, Headers
from sqlalchemy.orm import Session
from jose import JWTError, jwt
from app.core.database import get_db
from app.core.config import settings
from app.services.auth_service import AuthService
from app.utils.response_handler import handle_system_error
from app.constants.error_types import (
    ERROR_INVALID_TOKEN, 
    ERROR_TOKEN_EXPIRED,
    ERROR_INTERNAL_SERVER_ERROR,
    ERROR_STATUS_CODES
)
from app.constants.error_messages import ERROR_MESSAGES


class TokenRefreshMiddleware(BaseHTTPMiddleware):
    """
    Middleware for automatic token refresh.
    
    This middleware intercepts all API calls to check if the access token is expired.
    If the access token is expired, it checks the refresh token from x-refresh-token header
    and creates a new access token if the refresh token is valid.
    """
    
    def __init__(self, app):
        """
        Initialize the token refresh middleware.
        
        Args:
            app: FastAPI application instance
        """
        super().__init__(app)
        
        self.excluded_paths = {
            "/",
            "/health",
            "/docs",
            "/redoc",
            "/openapi.json",
            "/api/docs",
            "/api/openapi.json",
            "/ws"
        }
        
        self.excluded_auth_paths = {
            "/api/v1/auth/register",
            "/api/v1/auth/login",
            "/api/v1/auth/check-email",
            "/api/v1/auth/forgot-password",
            "/api/v1/auth/reset-password",
            "/api/v1/auth/google/auth-url",
            "/api/v1/auth/microsoft/auth-url",
            "/api/v1/auth/github/auth-url",
            "/api/v1/auth/google/callback",
            "/api/v1/auth/microsoft/callback",
            "/api/v1/auth/github/callback",
            "/ws"
        }
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """
        Process the request and handle token refresh if needed.
        
        Args:
            request: FastAPI request object
            call_next: Next middleware or endpoint handler
            
        Returns:
            Response: HTTP response
        """
        if self._should_skip_token_refresh(request):
            return await call_next(request)
        
        db = next(get_db())
        
        try:
            auth_header = request.headers.get("Authorization")
            if not auth_header or not auth_header.startswith("Bearer "):
                return await call_next(request)
            
            access_token = auth_header.split(" ")[1]
            auth_service = AuthService(db)
            token_payload = auth_service.verify_token(access_token)
            
            if self._is_token_expired(token_payload):
                new_access_token = await self._refresh_access_token(request, auth_service)
                if new_access_token:
                    # CRITICAL: Modify the scope's headers BEFORE creating MutableHeaders
                    # We need to replace the authorization header in the raw scope
                    new_headers = []
                    authorization_added = False
                    
                    for name, value in request.scope["headers"]:
                        if name.lower() == b"authorization":
                            # Replace the old authorization header
                            new_headers.append((b"authorization", f"Bearer {new_access_token}".encode()))
                            authorization_added = True
                        else:
                            new_headers.append((name, value))
                    
                    # If authorization header wasn't present, add it
                    if not authorization_added:
                        new_headers.append((b"authorization", f"Bearer {new_access_token}".encode()))
                    
                    # Replace the headers in the scope
                    request.scope["headers"] = new_headers
                    
                    # Clear the cached headers property if it exists
                    if hasattr(request, "_headers"):
                        delattr(request, "_headers")
                    
                    response = await call_next(request)
                    
                    # Set the new access token in cookie
                    response.set_cookie(
                        key="access_token",
                        value=new_access_token,
                        httponly=True,
                        secure=settings.ENVIRONMENT == "production",
                        samesite="lax",
                        max_age=settings.JWT_EXPIRE_MINUTES * 60
                    )
                    
                    # Also set the new refresh token in cookie
                    new_refresh_token = getattr(request.state, 'new_refresh_token', None)
                    if new_refresh_token:
                        response.set_cookie(
                            key="refresh_token",
                            value=new_refresh_token,
                            httponly=True,
                            secure=settings.ENVIRONMENT == "production",
                            samesite="lax",
                            max_age=settings.JWT_REFRESH_EXPIRE_MINUTES * 60
                        )
                    
                    return response
                else:
                    return await call_next(request)
            else:
                return await call_next(request)
                
        except Exception as e:
            return await call_next(request)
        finally:
            db.close()
    
    def _should_skip_token_refresh(self, request: Request) -> bool:
        """
        Check if token refresh should be skipped for this request.
        
        Args:
            request: FastAPI request object
            
        Returns:
            bool: True if token refresh should be skipped
        """
        path = request.url.path
        
        if path in self.excluded_paths:
            return True
            
        if path in self.excluded_auth_paths:
            return True
            
        if path.startswith("/public/") or path.startswith("/ws"):
            return True
            
        if request.headers.get("upgrade") == "websocket":
            return True
            
        return False
    
    def _is_token_expired(self, token_payload: dict) -> bool:
        """
        Check if the token is expired.
        
        Args:
            token_payload: Decoded JWT payload
            
        Returns:
            bool: True if token is expired
        """
        import time
        exp = token_payload.get("exp") if token_payload else None
        if not exp:
            return True
        
        current_time = time.time()
        return current_time >= (exp - 30)
    
    async def _refresh_access_token(self, request: Request, auth_service: AuthService) -> Optional[str]:
        """
        Refresh access token using refresh token from x-refresh-token header.
        
        Args:
            request: FastAPI request object
            auth_service: AuthService instance
            
        Returns:
            Optional[str]: New access token if refresh successful, None otherwise
        """
        try:
            refresh_token = request.headers.get("x-refresh-token")
            if not refresh_token:
                return None
            
            refresh_payload = auth_service.verify_token(refresh_token)
            if not refresh_payload:
                return None
            
            if self._is_token_expired(refresh_payload):
                return None
            
            email = refresh_payload.get("sub")
            if not email:
                return None
            
            refresh_token_hash = auth_service.hash_token(refresh_token)
            user = auth_service.user_repository.get_user_by_refresh_token(refresh_token_hash)
            
            if not user:
                return None
            
            if user.deleted_at is not None:
                return None
            
            new_access_token = auth_service.create_access_token(data={"sub": user.email})
            new_refresh_token = auth_service.create_refresh_token(data={"sub": user.email})
            new_access_token_hash = auth_service.hash_token(new_access_token)
            new_refresh_token_hash = auth_service.hash_token(new_refresh_token)
            
            from datetime import datetime, timedelta
            access_expires = datetime.utcnow() + timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
            refresh_expires = datetime.utcnow() + timedelta(minutes=settings.JWT_REFRESH_EXPIRE_MINUTES)
            
            auth_service.user_repository.update_user_tokens(
                user.id, new_access_token_hash, new_refresh_token_hash, access_expires, refresh_expires
            )
            
            # Store the new refresh token for cookie setting
            request.state.new_refresh_token = new_refresh_token
            
            return new_access_token
            
        except Exception as e:
            return None