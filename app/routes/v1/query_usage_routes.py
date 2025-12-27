from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from datetime import datetime
from app.core.database import get_db
from app.services.auth_service import AuthService
from app.services.query_usage_service import QueryUsageService
from app.schemas.query_usage import QueryUsageResponse, QueryUsageListResponse, QueryUsageAnalyticsResponse, QueryUsageListItemListResponse
from app.constants.error_types import (
    ERROR_ADMIN_ACCESS_REQUIRED,
    ERROR_UNAUTHORIZED,
    ERROR_DATA_ACCESS_DENIED,
    ERROR_INVALID_INPUT
)
from app.utils.response_handler import create_error_response

router = APIRouter()
security = HTTPBearer()

@router.get("/analytics", response_model=QueryUsageAnalyticsResponse, summary="Get user query usage analytics")
async def get_user_query_usage_analytics(
    start_time: datetime = Query(..., description="Start datetime (ISO format)"),
    end_time: datetime = Query(..., description="End datetime (ISO format)"),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get query usage analytics for the authenticated user within a date range.
    
    Returns:
        - Total credits used
        - Total queries made
        - Daily credits consumption list
        - Model usage distribution list
    
    Accessible by authenticated users. Users can only access their own analytics.
    
    Args:
        start_time: Start datetime (ISO format, inclusive)
        end_time: End datetime (ISO format, inclusive)
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Query usage analytics data
    """
    auth_service = AuthService(db)
    user_info = auth_service.require_admin_or_user_access(credentials.credentials)
    
    if not user_info:
        raise HTTPException(
            status_code=403,
            detail=create_error_response(
                ERROR_UNAUTHORIZED,
                "Authentication required to access query usage analytics",
                error_id="QUERY_USAGE_ANALYTICS_001"
            )
        )
    
    if start_time >= end_time:
        raise HTTPException(
            status_code=400,
            detail=create_error_response(
                ERROR_INVALID_INPUT,
                "Start time must be before end time",
                error_id="QUERY_USAGE_ANALYTICS_002"
            )
        )
    
    user_uuid = user_info.get("uuid")
    if not user_uuid:
        raise HTTPException(
            status_code=403,
            detail=create_error_response(
                ERROR_UNAUTHORIZED,
                "User UUID not found in authentication token",
                error_id="QUERY_USAGE_ANALYTICS_003"
            )
        )
    
    query_usage_service = QueryUsageService(db)
    result = query_usage_service.get_query_usage_analytics(user_uuid, start_time, end_time)
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 500),
            detail=error
        )
    
    return QueryUsageAnalyticsResponse(**result)

@router.get("/list", response_model=QueryUsageListItemListResponse, summary="Get user query usage list")
async def get_user_query_usage_list(
    start_time: datetime = Query(..., description="Start datetime (ISO format)"),
    end_time: datetime = Query(..., description="End datetime (ISO format)"),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get query usage list for the authenticated user within a date range.
    
    Returns list of query usage records with:
    - created_at
    - model_name (or 'Midora AI' for auto selection)
    - total_credits
    - total_cost
    - subscription_plan_name
    
    Records are sorted in descending order by created_at.
    
    Accessible by authenticated users. Users can only access their own query usage records.
    
    Args:
        start_time: Start datetime (ISO format, inclusive)
        end_time: End datetime (ISO format, inclusive)
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Query usage list data
    """
    auth_service = AuthService(db)
    user_info = auth_service.require_admin_or_user_access(credentials.credentials)
    
    if not user_info:
        raise HTTPException(
            status_code=403,
            detail=create_error_response(
                ERROR_UNAUTHORIZED,
                "Authentication required to access query usage list",
                error_id="QUERY_USAGE_LIST_003"
            )
        )
    
    if start_time >= end_time:
        raise HTTPException(
            status_code=400,
            detail=create_error_response(
                ERROR_INVALID_INPUT,
                "Start time must be before end time",
                error_id="QUERY_USAGE_LIST_004"
            )
        )
    
    user_uuid = user_info.get("uuid")
    if not user_uuid:
        raise HTTPException(
            status_code=403,
            detail=create_error_response(
                ERROR_UNAUTHORIZED,
                "User UUID not found in authentication token",
                error_id="QUERY_USAGE_LIST_005"
            )
        )
    
    query_usage_service = QueryUsageService(db)
    result = query_usage_service.get_query_usage_list(user_uuid, start_time, end_time)
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 500),
            detail=error
        )
    
    return QueryUsageListItemListResponse(**result)
