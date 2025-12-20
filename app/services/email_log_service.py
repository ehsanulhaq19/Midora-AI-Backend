from sqlalchemy.orm import Session
from typing import Dict, Any, Optional
from datetime import datetime
from app.repositories.email_log_repository import EmailLogRepository
from app.schemas.email_log import EmailLogResponse
from app.utils.response_handler import create_error_response
import logging

logger = logging.getLogger(__name__)


class EmailLogService:
    """
    Service class for email log management operations.
    
    This service handles email log retrieval with pagination, filtering, and ordering.
    """
    
    def __init__(self, db: Session):
        """
        Initialize EmailLogService with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.email_log_repo = EmailLogRepository(db)
    
    def get_email_logs_paginated(
        self,
        page: int = 1,
        limit: int = 20,
        order_by: str = "created_at",
        order_direction: str = "desc",
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Get paginated email logs with optional date filtering and ordering.
        
        Args:
            page: Page number (1-based)
            limit: Number of records per page
            order_by: Field to order by (default: created_at)
            order_direction: Order direction (asc or desc, default: desc)
            start_date: Optional start date filter (ISO format string)
            end_date: Optional end date filter (ISO format string)
            
        Returns:
            Dict containing success status and paginated email log data or error information
        """
        try:
            skip = (page - 1) * limit
            
            start_datetime = None
            if start_date:
                try:
                    start_datetime = datetime.strptime(start_date, '%Y-%m-%d')
                except ValueError:
                    return create_error_response(
                        "INVALID_INPUT",
                        "Invalid start_date format. Expected YYYY-MM-DD"
                    )
            
            end_datetime = None
            if end_date:
                try:
                    end_datetime = datetime.strptime(end_date, '%Y-%m-%d')
                    end_datetime = end_datetime.replace(hour=23, minute=59, second=59)
                except ValueError:
                    return create_error_response(
                        "INVALID_INPUT",
                        "Invalid end_date format. Expected YYYY-MM-DD"
                    )
            
            email_logs, total = self.email_log_repo.get_email_logs_paginated(
                skip=skip,
                limit=limit,
                order_by=order_by,
                order_direction=order_direction,
                start_date=start_datetime,
                end_date=end_datetime
            )
            
            email_log_responses = []
            for email_log in email_logs:
                email_log_dict = email_log.to_dict()
                email_log_response = EmailLogResponse(**email_log_dict)
                email_log_responses.append(email_log_response.model_dump())
            
            total_pages = (total + limit - 1) // limit if total > 0 else 1
            
            return {
                "success": True,
                "data": {
                    "items": email_log_responses,
                    "total": total,
                    "page": page,
                    "limit": limit,
                    "total_pages": total_pages
                },
                "message": "Email logs retrieved successfully"
            }
            
        except Exception as e:
            logger.error(f"Error getting email logs: {str(e)}")
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to get email logs: {str(e)}"
            )

