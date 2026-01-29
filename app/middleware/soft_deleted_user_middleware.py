from typing import Callable, Optional
from fastapi import Request, Response, HTTPException
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.auth_service import AuthService
from app.utils.response_handler import create_error_response
from app.constants.error_types import (
    ERROR_ACCOUNT_DELETED,
    ERROR_STATUS_CODES
)


class SoftDeletedUserMiddleware(BaseHTTPMiddleware):
    """
    Middleware to block API calls from soft deleted users.
    
    This middleware intercepts all API calls to check if the user
    associated with the access or refresh token is soft deleted.
    If the user is soft deleted, it returns an error response.
    """
    
    def __init__(self, app):
        """
        Initialize the soft deleted user middleware.
        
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
        Process the request and check if user is soft deleted.
        
        Args:
            request: FastAPI request object
            call_next: Next middleware or endpoint handler
            
        Returns:
            Response: HTTP response
        """
        if self._should_skip_check(request):
            return await call_next(request)
        
        db = next(get_db())
        
        try:
            auth_header = request.headers.get("Authorization")
            refresh_token_header = request.headers.get("x-refresh-token")
            
            if not auth_header and not refresh_token_header:
                return await call_next(request)
            
            auth_service = AuthService(db)
            user = None
            
            if auth_header and auth_header.startswith("Bearer "):
                access_token = auth_header.split(" ")[1]
                token_payload = auth_service.verify_token(access_token)
                
                if token_payload:
                    email = token_payload.get("sub")
                    if email:
                        user = auth_service.user_repository.get_user_by_email(email)
            
            if not user and refresh_token_header:
                refresh_token = refresh_token_header
                token_payload = auth_service.verify_token(refresh_token)
                
                if token_payload:
                    email = token_payload.get("sub")
                    if email:
                        refresh_token_hash = auth_service.hash_token(refresh_token)
                        user = auth_service.user_repository.get_user_by_refresh_token(refresh_token_hash)
            
            if user and user.deleted_at is not None:
                error_response = create_error_response(
                    error_type=ERROR_ACCOUNT_DELETED,
                    error_id="SOFT_DELETE_001"
                )
                status_code = ERROR_STATUS_CODES.get(ERROR_ACCOUNT_DELETED, 401)
                return JSONResponse(
                    status_code=status_code,
                    content=error_response
                )
            
            return await call_next(request)
                
        except HTTPException as e:
            raise
        except Exception:
            return await call_next(request)
        finally:
            db.close()
    
    def _should_skip_check(self, request: Request) -> bool:
        """
        Check if soft deleted user check should be skipped for this request.
        
        Args:
            request: FastAPI request object
            
        Returns:
            bool: True if check should be skipped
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

