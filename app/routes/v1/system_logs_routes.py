from fastapi import APIRouter, Depends, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from typing import Optional
from app.core.database import get_db
from app.services.auth_service import AuthService
from app.services.system_log_service import SystemLogService
from app.schemas.system_log import SystemLogResponse
from app.schemas.response import PaginatedSuccessResponse
from app.utils.response_handler import raise_http_exception, create_success_response
from app.constants.error_types import (
    ERROR_UNAUTHORIZED,
    ERROR_ADMIN_ACCESS_REQUIRED
)

router = APIRouter()
security = HTTPBearer()


@router.get("", response_model=PaginatedSuccessResponse[dict])
async def get_system_logs(
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(50, ge=1, le=1000, description="Items per page"),
    start_date: Optional[str] = Query(None, description="Filter by start date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="Filter by end date (YYYY-MM-DD)"),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get paginated system logs with optional date filtering.
    
    This endpoint allows admins to view system logs in a paginated manner.
    Logs can be filtered by date range. Each line in a log file represents a log entry.
    
    Args:
        page: Page number for pagination (default: 1)
        per_page: Number of items per page (default: 50, max: 1000)
        start_date: Filter logs from this date onwards (YYYY-MM-DD format)
        end_date: Filter logs up to this date (YYYY-MM-DD format)
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        PaginatedSuccessResponse: List of system logs with pagination info
    """
    auth_service = AuthService(db)
    user_info = auth_service.require_admin_access(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_ADMIN_ACCESS_REQUIRED,
            custom_message="Admin access required to view system logs",
            error_id="SYSTEM_LOG_ACCESS_001"
        )
    
    system_log_service = SystemLogService()
    result = system_log_service.get_logs(
        page=page,
        per_page=per_page,
        start_date=start_date,
        end_date=end_date
    )
    
    if not result.get("success"):
        error = result.get("error", {})
        raise_http_exception(
            error_type=error.get("error_type", ERROR_UNAUTHORIZED),
            custom_message=error.get("error_message", "Failed to retrieve system logs"),
            error_id=error.get("error_id", "SYSTEM_LOG_ACCESS_002")
        )
    
    return create_success_response(result["data"])

