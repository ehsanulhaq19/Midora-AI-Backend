import uuid
import time
import traceback
from typing import Callable, Dict, Any
from fastapi import Request, Response, HTTPException
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from app.services.log_service import log_service
from app.utils.response_handler import handle_system_error
from app.constants.error_types import ERROR_INTERNAL_SERVER_ERROR, ERROR_STATUS_CODES


class LoggingMiddleware(BaseHTTPMiddleware):
    """
    Middleware for capturing request context and logging errors.
    
    This middleware automatically captures request information and provides
    context for error logging throughout the application.
    """
    
    def __init__(self, app, log_service_instance=None):
        """
        Initialize the logging middleware.
        
        Args:
            app: FastAPI application instance
            log_service_instance: Optional log service instance for testing
        """
        super().__init__(app)
        self.log_service = log_service_instance or log_service
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """
        Process the request and capture context for logging.
        
        Args:
            request: FastAPI request object
            call_next: Next middleware or endpoint handler
            
        Returns:
            Response: HTTP response
        """
        request_id = str(uuid.uuid4())
        start_time = time.time()
        
        request.state.request_id = request_id
        request.state.start_time = start_time
        
        try:
            response = await call_next(request)
            return response
            
        except HTTPException as http_ex:
            """
            Handle HTTP exceptions (validation errors, authentication errors, etc.)
            These are expected errors that should be logged but not treated as system errors
            """
            request_context = self._extract_request_context(request)
            request_context["error"] = str(http_ex.detail)
            request_context["error_type"] = "HTTPException"
            request_context["status_code"] = http_ex.status_code
            
            self.log_service.log_system_error(
                error_type="HTTP_EXCEPTION",
                message=f"HTTP exception in {request.url.path}: {http_ex.detail}",
                error_id=request_id,
                context=request_context
            )
            
            return JSONResponse(
                status_code=http_ex.status_code,
                content=http_ex.detail
            )
            
        except Exception as e:
            """
            Handle all other exceptions as system errors
            """
            request_context = self._extract_request_context(request)
            request_context["error"] = str(e)
            request_context["error_type"] = type(e).__name__
            request_context["traceback"] = traceback.format_exc()
            
            self.log_service.log_system_error(
                error_type="UNHANDLED_EXCEPTION",
                message=f"Unhandled exception in {request.url.path}",
                error_id=request_id,
                context=request_context
            )
            
            error_response = handle_system_error(
                error_type=ERROR_INTERNAL_SERVER_ERROR,
                error_id=request_id
            )
            
            return JSONResponse(
                status_code=ERROR_STATUS_CODES.get(ERROR_INTERNAL_SERVER_ERROR, 500),
                content=error_response
            )
    
    def _extract_request_context(self, request: Request) -> Dict[str, Any]:
        """
        Extract relevant context information from the request.
        
        Args:
            request: FastAPI request object
            
        Returns:
            Dict containing request context information
        """
        context = {
            "request_id": getattr(request.state, "request_id", None),
            "endpoint": str(request.url.path),
            "method": request.method,
            "ip_address": self._get_client_ip(request),
            "user_agent": request.headers.get("user-agent"),
            "query_params": dict(request.query_params),
            "headers": dict(request.headers)
        }
        
        if hasattr(request.state, "user"):
            context["user_id"] = getattr(request.state.user, "id", None)
        
        return context
    
    def _get_client_ip(self, request: Request) -> str:
        """
        Get the client IP address from the request.
        
        Args:
            request: FastAPI request object
            
        Returns:
            str: Client IP address
        """
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip
        
        return request.client.host if request.client else "unknown" 