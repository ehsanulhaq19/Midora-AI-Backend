from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
from starlette.requests import Request
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

class PublicAPIDomainMiddleware(BaseHTTPMiddleware):
    """
    Middleware to validate X-Calling-Domain header for public APIs.
    Public APIs are expected under the path /api/v1/public/
    """
    async def dispatch(self, request: Request, call_next):
        try:
            path = request.url.path or ""
            if path.startswith("/api/v1/public/"):
                calling_domain = request.headers.get("X-Calling-Domain")
                if not calling_domain:
                    return JSONResponse(status_code=401, content={
                        "success": False,
                        "error_type": "ERROR_PUBLIC_API_UNAUTHORIZED",
                        "error_message": "Missing X-Calling-Domain header"
                    })

                # Normalize origins configured in settings
                try:
                    allowed_origins = settings.CORS_ORIGINS_LIST
                except Exception:
                    allowed_origins = []

                # Normalize domain for comparison (strip trailing slash)
                normalized = calling_domain.rstrip("/")
                matched = any(normalized == o.rstrip("/") or normalized == o for o in allowed_origins)
                
                if not matched:
                    logger.warning(f"Unauthorized public API access attempt from domain: {calling_domain}")
                    return JSONResponse(status_code=403, content={
                        "success": False,
                        "error_type": "ERROR_PUBLIC_API_FORBIDDEN",
                        "error_message": "Calling domain is not authorized to access public API"
                    })

            response = await call_next(request)
            return response
        except Exception as e:
            logger.exception("Error in PublicAPIDomainMiddleware")
            return JSONResponse(status_code=500, content={
                "success": False,
                "error_type": "ERROR_INTERNAL",
                "error_message": "Internal middleware error"
            })


