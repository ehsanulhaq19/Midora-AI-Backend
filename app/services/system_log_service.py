from typing import Dict, Any, List, Optional
from datetime import date, datetime
from app.repositories.system_log_repository import SystemLogRepository
from app.utils.response_handler import create_error_response
from app.constants.error_types import (
    ERROR_INVALID_INPUT,
    ERROR_FILE_READ_FAILED,
    ERROR_INTERNAL_SERVER_ERROR
)


class SystemLogService:
    """
    Service class for system log management business logic.
    
    This service handles retrieving and paginating system logs from log files.
    """
    
    def __init__(self):
        """
        Initialize SystemLogService with repository.
        """
        self.log_repository = SystemLogRepository()
    
    def get_logs(
        self,
        page: int = 1,
        per_page: int = 50,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Get paginated system logs with optional date filtering.
        
        Args:
            page: Page number (1-indexed)
            per_page: Number of items per page
            start_date: Start date filter (YYYY-MM-DD format)
            end_date: End date filter (YYYY-MM-DD format)
            
        Returns:
            Dict containing success status and paginated log data or error information
        """
        try:
            start_date_obj = None
            end_date_obj = None
            
            if start_date:
                try:
                    start_date_obj = datetime.strptime(start_date, '%Y-%m-%d').date()
                except ValueError:
                    return create_error_response(
                        ERROR_INVALID_INPUT,
                        "Invalid start_date format. Expected YYYY-MM-DD",
                        error_id="SYSTEM_LOG_001"
                    )
            
            if end_date:
                try:
                    end_date_obj = datetime.strptime(end_date, '%Y-%m-%d').date()
                except ValueError:
                    return create_error_response(
                        ERROR_INVALID_INPUT,
                        "Invalid end_date format. Expected YYYY-MM-DD",
                        error_id="SYSTEM_LOG_002"
                    )
            
            if start_date_obj and end_date_obj and start_date_obj > end_date_obj:
                return create_error_response(
                    ERROR_INVALID_INPUT,
                    "start_date cannot be after end_date",
                    error_id="SYSTEM_LOG_003"
                )
            
            if page < 1:
                return create_error_response(
                    ERROR_INVALID_INPUT,
                    "Page number must be greater than 0",
                    error_id="SYSTEM_LOG_004"
                )
            
            if per_page < 1 or per_page > 1000:
                return create_error_response(
                    ERROR_INVALID_INPUT,
                    "per_page must be between 1 and 1000",
                    error_id="SYSTEM_LOG_005"
                )
            
            all_logs = self.log_repository.filter_logs_by_date_range(
                start_date=start_date_obj,
                end_date=end_date_obj
            )
            
            all_logs.sort(key=lambda x: x.get('timestamp', ''), reverse=True)
            
            total = len(all_logs)
            offset = (page - 1) * per_page
            paginated_logs = all_logs[offset:offset + per_page]
            
            total_pages = (total + per_page - 1) // per_page if total > 0 else 0
            
            return {
                "success": True,
                "data": {
                    "items": paginated_logs,
                    "total": total,
                    "page": page,
                    "per_page": per_page,
                    "total_pages": total_pages,
                    "has_next": page < total_pages,
                    "has_prev": page > 1
                }
            }
        
        except Exception as e:
            return create_error_response(
                ERROR_INTERNAL_SERVER_ERROR,
                f"Failed to retrieve system logs: {str(e)}",
                error_id="SYSTEM_LOG_006"
            )



