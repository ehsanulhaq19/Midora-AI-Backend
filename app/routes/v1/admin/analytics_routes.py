from fastapi import APIRouter, Depends, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from datetime import datetime
from app.core.database import get_db
from app.services.auth_service import AuthService
from app.services.analytics_service import AnalyticsService
from app.schemas.response import SuccessResponse
from app.utils.response_handler import raise_http_exception, handle_service_response, create_success_response
from app.constants.error_types import ERROR_INVALID_TOKEN

router = APIRouter()
security = HTTPBearer()


@router.get("/analytics", response_model=SuccessResponse)
async def get_analytics(
    start_date: str = Query(None, description="Start date in ISO format (YYYY-MM-DD or ISO datetime)"),
    end_date: str = Query(None, description="End date in ISO format (YYYY-MM-DD or ISO datetime)"),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get comprehensive analytics metrics including user, query, and subscription data (admin only).
    
    Returns all analytics metrics: total users, active users, verified users, total queries,
    successful queries, success rate, and subscription status breakdown.
    Optional date range filtering is supported.
    
    Args:
        start_date: Optional start date in ISO format
        end_date: Optional end date in ISO format
        credentials: JWT access token
        db: Database session
        
    Returns:
        SuccessResponse: Complete analytics data with all metrics
    """
    auth_service = AuthService(db)
    admin_info = auth_service.require_admin_access(credentials.credentials)
    
    if not admin_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Admin access required",
            error_id="GET_ANALYTICS_002"
        )
    
    parsed_start_date = None
    parsed_end_date = None
    
    try:
        if start_date:
            parsed_start_date = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
        if end_date:
            parsed_end_date = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
    except ValueError as e:
        raise_http_exception(
            error_type="ERROR_INVALID_PARAMETER",
            custom_message=f"Invalid date format: {str(e)}",
            error_id="GET_ANALYTICS_003"
        )
    
    analytics_service = AnalyticsService(db)
    
    overall_metrics = analytics_service.get_analytics_metrics(parsed_start_date, parsed_end_date)
    user_metrics = analytics_service.get_user_metrics(parsed_start_date, parsed_end_date)
    query_metrics = analytics_service.get_query_metrics(parsed_start_date, parsed_end_date)
    subscription_metrics = analytics_service.get_subscription_metrics(parsed_start_date, parsed_end_date)
    
    if isinstance(overall_metrics, dict) and overall_metrics.get("success") is False:
        raise_http_exception(
            error_type=overall_metrics.get("error_type", ERROR_INVALID_TOKEN),
            custom_message=overall_metrics.get("error_message", "An error occurred"),
            error_id=overall_metrics.get("error_id")
        )
    
    combined_data = {
        "overall_metrics": overall_metrics.get("data", {}),
        "user_metrics": user_metrics.get("data", {}) if isinstance(user_metrics, dict) else {},
        "query_metrics": query_metrics.get("data", {}) if isinstance(query_metrics, dict) else {},
        "subscription_metrics": subscription_metrics.get("data", {}) if isinstance(subscription_metrics, dict) else {},
    }
    
    return create_success_response(combined_data)

