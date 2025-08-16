from typing import Dict, Any, Optional
from fastapi import Request


def extract_request_context(request: Request) -> Dict[str, Any]:
    """
    Extract request context information for logging purposes.
    
    Args:
        request: FastAPI request object
        
    Returns:
        Dict containing request context information
    """
    context = {
        "request_id": getattr(request.state, "request_id", None),
        "endpoint": str(request.url.path),
        "method": request.method,
        "ip_address": _get_client_ip(request),
        "user_agent": request.headers.get("user-agent"),
        "query_params": dict(request.query_params)
    }
    
    if hasattr(request.state, "user"):
        context["user_id"] = getattr(request.state.user, "id", None)
    
    return context


def _get_client_ip(request: Request) -> str:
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


def get_request_context_for_logging(request: Request, additional_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Get complete request context for logging with optional additional data.
    
    Args:
        request: FastAPI request object
        additional_data: Optional additional data to include
        
    Returns:
        Dict containing complete request context
    """
    context = extract_request_context(request)
    
    if additional_data:
        context.update(additional_data)
    
    return context 