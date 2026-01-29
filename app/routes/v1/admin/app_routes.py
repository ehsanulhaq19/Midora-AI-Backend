"""
Admin App Routes
Provides administrative endpoints for application-level operations such as triggering cron jobs.
"""

from fastapi import APIRouter, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.auth_service import AuthService
from app.commands.cron.run_cron_jobs import run_all_cron_jobs
from app.utils.response_handler import (
    create_success_response,
    create_message_response,
    raise_http_exception
)
from app.constants.error_types import (
    ERROR_UNAUTHENTICATED,
    ERROR_ADMIN_ACCESS_REQUIRED,
    ERROR_INTERNAL_SERVER_ERROR
)
import logging

router = APIRouter()
security = HTTPBearer()
logger = logging.getLogger(__name__)


@router.post("/trigger-cron-jobs")
def trigger_cron_jobs(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Trigger all scheduled cron jobs manually.
    
    This endpoint is restricted to admin users only. It allows administrators
    to manually execute all cron jobs without waiting for the scheduled intervals.
    
    Args:
        credentials: HTTP Bearer token for authentication
        db: Database session
        
    Returns:
        Success response with execution status
        
    Raises:
        HTTPException: If authentication fails or user lacks admin privileges
    """
    try:
        auth_service = AuthService(db)
        access_token = credentials.credentials
        
        user_info = auth_service.require_admin_access(access_token)
        if not user_info:
            raise_http_exception(
                error_type=ERROR_ADMIN_ACCESS_REQUIRED,
                custom_message="Admin access is required to trigger cron jobs."
            )
        
        logger.info(f"Admin user {user_info.get('email')} triggered cron jobs execution")
        
        run_all_cron_jobs()
        
        logger.info("All cron jobs executed successfully")
        
        return create_message_response(
            message="All cron jobs have been triggered successfully."
        )
        
    except Exception as e:
        logger.error(f"Error triggering cron jobs: {str(e)}", exc_info=True)
        raise_http_exception(
            error_type=ERROR_INTERNAL_SERVER_ERROR,
            custom_message="Failed to trigger cron jobs. Please try again later."
        )

