from fastapi import APIRouter, Depends, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.auth_service import AuthService
from app.schemas.response import SuccessResponse, SimpleSuccessResponse
from app.utils.response_handler import raise_http_exception, handle_service_response, create_success_response
from app.constants.error_types import ERROR_INVALID_TOKEN

router = APIRouter()
security = HTTPBearer()

@router.get("/users", response_model=SuccessResponse)
async def get_all_users(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    email_search: str = Query(None),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get all users with pagination and optional email search (admin only).
    
    Args:
        page: Page number (1-based)
        limit: Number of records per page
        email_search: Optional email search term
        credentials: JWT access token
        db: Database session
        
    Returns:
        SuccessResponse: Paginated list of users
    """
    auth_service = AuthService(db)
    admin_info = auth_service.require_admin_access(credentials.credentials)
    
    if not admin_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Admin access required",
            error_id="GET_USERS_002"
        )
    
    result = auth_service.get_all_users_paginated(page=page, limit=limit, email_search=email_search)
    
    # Check if result is an error response
    if isinstance(result, dict) and result.get("success") is False:
        raise_http_exception(
            error_type=result.get("error_type", ERROR_INVALID_TOKEN),
            custom_message=result.get("error_message", "An error occurred"),
            error_id=result.get("error_id")
        )
    
    # The service returns structure with pagination metadata at top level
    # We need to nest it inside "data" for the API response
    if isinstance(result, dict) and result.get("success"):
        return {
            "success": True,
            "data": {
                "data": result.get("data", []),  # Array of users
                "total": result.get("total", 0),
                "page": result.get("page", page),
                "limit": result.get("limit", limit),
                "total_pages": result.get("total_pages", 1)
            }
        }
    
    # Fallback (shouldn't reach here)
    return create_success_response(result)

@router.post("/activate-user/{user_uuid}", response_model=SimpleSuccessResponse)
async def activate_user(
    user_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Activate a user account (admin only).
    
    Args:
        user_uuid: Encoded user UUID
        credentials: JWT access token
        db: Database session
        
    Returns:
        SimpleSuccessResponse: Success response indicating user activation
    """
    auth_service = AuthService(db)
    admin_info = auth_service.require_admin_access(credentials.credentials)
    
    if not admin_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Admin access required",
            error_id="ACTIVATE_006"
        )
    
    result = auth_service.activate_user(user_uuid)
    
    activate_data = handle_service_response(result)
    
    return create_success_response(activate_data)

@router.delete("/delete-user/{user_uuid}", response_model=SimpleSuccessResponse)
async def admin_delete_user(
    user_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Delete (deactivate) a user account (admin only).
    
    Args:
        user_uuid: Encoded user UUID
        credentials: JWT access token
        db: Database session
        
    Returns:
        SimpleSuccessResponse: Success response indicating user deletion
    """
    auth_service = AuthService(db)
    admin_info = auth_service.require_admin_access(credentials.credentials)
    
    if not admin_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Admin access required",
            error_id="ADMIN_DELETE_006"
        )
    
    result = auth_service.admin_delete_user(user_uuid, admin_info)
    
    delete_data = handle_service_response(result)
    
    return create_success_response(delete_data)

