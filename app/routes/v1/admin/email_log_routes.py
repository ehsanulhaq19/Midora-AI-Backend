from fastapi import APIRouter, Depends, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.auth_service import AuthService
from app.services.email_log_service import EmailLogService
from app.schemas.response import SuccessResponse
from app.utils.response_handler import raise_http_exception, handle_service_response, create_success_response
from app.constants.error_types import ERROR_INVALID_TOKEN
from typing import Optional

router = APIRouter()
security = HTTPBearer()

@router.get("/email-logs", response_model=SuccessResponse)
async def get_email_logs(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    order_by: str = Query("created_at", description="Field to order by"),
    order_direction: str = Query("desc", description="Order direction: asc or desc"),
    start_date: Optional[str] = Query(None, description="Start date filter (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date filter (YYYY-MM-DD)"),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get all email logs with pagination, ordering, and date range filtering (admin only).
    
    Args:
        page: Page number (1-based)
        limit: Number of records per page
        order_by: Field to order by (default: created_at)
        order_direction: Order direction (asc or desc, default: desc)
        start_date: Optional start date filter (ISO format)
        end_date: Optional end date filter (ISO format)
        credentials: JWT access token
        db: Database session
        
    Returns:
        SuccessResponse: Paginated list of email logs
    """
    auth_service = AuthService(db)
    admin_info = auth_service.require_admin_access(credentials.credentials)
    
    if not admin_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Admin access required",
            error_id="GET_EMAIL_LOGS_001"
        )
    
    email_log_service = EmailLogService(db)
    result = email_log_service.get_email_logs_paginated(
        page=page,
        limit=limit,
        order_by=order_by,
        order_direction=order_direction,
        start_date=start_date,
        end_date=end_date
    )
    
    if isinstance(result, dict) and result.get("success") is False:
        raise_http_exception(
            error_type=result.get("error_type", ERROR_INVALID_TOKEN),
            custom_message=result.get("error_message", "An error occurred"),
            error_id=result.get("error_id")
        )
    
    if isinstance(result, dict) and result.get("success"):
        return {
            "success": True,
            "data": result.get("data", {})
        }
    
    return create_success_response(result)

