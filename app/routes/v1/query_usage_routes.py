from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.auth_service import AuthService
from app.services.query_usage_service import QueryUsageService
from app.schemas.query_usage import QueryUsageResponse, QueryUsageListResponse
from app.constants.error_types import (
    ERROR_ADMIN_ACCESS_REQUIRED,
    ERROR_UNAUTHORIZED,
    ERROR_DATA_ACCESS_DENIED
)
from app.utils.response_handler import create_legacy_error_response as create_error_response

router = APIRouter(prefix="/query-usage", tags=["Query Usage Management"])
security = HTTPBearer()

@router.get("/user/{user_uuid}", response_model=QueryUsageListResponse, summary="Get user query usage records")
async def get_user_query_usages(
    user_uuid: str,
    page: int = Query(1, ge=1, description="Page number (1-based)"),
    limit: int = Query(20, ge=1, le=100, description="Number of records per page"),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get query usage records for a specific user with pagination.
    
    Accessible by both admin and normal users. Normal users can only access their own usage records.
    
    Args:
        user_uuid: Encoded user UUID
        page: Page number (1-based)
        limit: Number of records per page (1-100)
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Paginated query usage data
    """
    auth_service = AuthService(db)
    user_info = auth_service.require_admin_or_user_access(credentials.credentials)
    
    if not user_info:
        raise HTTPException(
            status_code=403,
            detail=create_error_response(
                ERROR_UNAUTHORIZED,
                "Authentication required to access query usage records",
                error_id="QUERY_USAGE_GET_001"
            )
        )
    
    # Check if user is accessing their own data or is admin
    if user_info.get("user_type") != "admin":
        # For normal users, they can only access their own data
        if user_info.get("uuid") != user_uuid:
            raise HTTPException(
                status_code=403,
                detail=create_error_response(
                    ERROR_DATA_ACCESS_DENIED,
                    "You can only access your own query usage records",
                    error_id="QUERY_USAGE_GET_002"
                )
            )
    
    query_usage_service = QueryUsageService(db)
    result = query_usage_service.get_query_usages_by_user(user_uuid, page, limit)
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 500),
            detail=error
        )
    
    return QueryUsageListResponse(**result)

@router.get("/user/{user_uuid}/statistics", summary="Get user query usage statistics")
async def get_user_query_usage_statistics(
    user_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get query usage statistics for a specific user.
    
    Accessible by both admin and normal users. Normal users can only access their own statistics.
    
    Args:
        user_uuid: Encoded user UUID
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Query usage statistics
    """
    auth_service = AuthService(db)
    user_info = auth_service.require_admin_or_user_access(credentials.credentials)
    
    if not user_info:
        raise HTTPException(
            status_code=403,
            detail=create_error_response(
                ERROR_UNAUTHORIZED,
                "Authentication required to access query usage statistics",
                error_id="QUERY_USAGE_STATS_001"
            )
        )
    
    # Check if user is accessing their own data or is admin
    if user_info.get("user_type") != "admin":
        # For normal users, they can only access their own data
        if user_info.get("uuid") != user_uuid:
            raise HTTPException(
                status_code=403,
                detail=create_error_response(
                    ERROR_DATA_ACCESS_DENIED,
                    "You can only access your own query usage statistics",
                    error_id="QUERY_USAGE_STATS_002"
                )
            )
    
    query_usage_service = QueryUsageService(db)
    result = query_usage_service.get_query_usage_statistics(user_uuid)
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 500),
            detail=error
        )
    
    return result
