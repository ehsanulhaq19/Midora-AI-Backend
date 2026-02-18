import os
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
from pathlib import Path
from app.core.config import settings
from app.constants.error_types import (
    ERROR_LOG_WRITE_FAILED,
    ERROR_LOG_DIRECTORY_CREATION_FAILED,
    ERROR_LOG_FILE_CREATION_FAILED,
    ERROR_LOG_ROTATION_FAILED
)
from app.utils.response_handler import handle_system_error


class LogService:
    """
    Logging service for error handling and daily log file management.
    
    This service provides centralized logging functionality with daily file rotation,
    structured error logging, and automatic log directory management.
    """
    
    def __init__(self):
        """
        Initialize the LogService with log directory and file configuration.
        """
        self.logs_dir = Path("logs")
        self.error_logs_dir = self.logs_dir / "error"
        self.current_date = datetime.now().strftime("%Y-%m-%d")
        self.error_log_file = self.error_logs_dir / f"error_{self.current_date}.log"
        self._setup_logging()
    
    def _setup_logging(self) -> None:
        """
        Setup logging configuration and create necessary directories.
        """
        try:
            self.logs_dir.mkdir(exist_ok=True)
            self.error_logs_dir.mkdir(exist_ok=True)
        except Exception as e:
            print(f"Failed to create log directories: {str(e)}")
            raise
    
    def _get_current_log_file(self) -> Path:
        """
        Get the current error log file path based on today's date.
        
        Returns:
            Path: Path to the current error log file
        """
        current_date = datetime.now().strftime("%Y-%m-%d")
        return self.error_logs_dir / f"error_{current_date}.log"
    
    def _check_date_change(self) -> None:
        """
        Check if the date has changed and update log file accordingly.
        """
        current_date = datetime.now().strftime("%Y-%m-%d")
        if current_date != self.current_date:
            self.current_date = current_date
            self.error_log_file = self._get_current_log_file()
    
    def _format_error_log(self, error_data: Dict[str, Any]) -> str:
        """
        Format error data into a structured log entry.
        
        Args:
            error_data: Dictionary containing error information
            
        Returns:
            str: Formatted log entry
        """
        timestamp = datetime.now().isoformat()
        log_entry = {
            "timestamp": timestamp,
            "level": "ERROR",
            "error_id": error_data.get("error_id"),
            "error_type": error_data.get("error_type"),
            "message": error_data.get("message"),
            "status_code": error_data.get("status_code"),
            "details": error_data.get("details", {}),
            "user_id": error_data.get("user_id"),
            "request_id": error_data.get("request_id"),
            "endpoint": error_data.get("endpoint"),
            "method": error_data.get("method"),
            "ip_address": error_data.get("ip_address"),
            "user_agent": error_data.get("user_agent")
        }
        return json.dumps(log_entry, ensure_ascii=False)
    
    def log_error(self, error_data: Dict[str, Any]) -> bool:
        """
        Log an error to the daily error log file.
        
        Args:
            error_data: Dictionary containing error information
            
        Returns:
            bool: True if logging successful, False otherwise
        """
        try:
            self._check_date_change()
            
            log_entry = self._format_error_log(error_data)
            
            with open(self.error_log_file, "a", encoding="utf-8") as log_file:
                log_file.write(log_entry + "\n")
            
            return True
            
        except Exception as e:
            print(f"Failed to write error log: {str(e)}")
            return False
    
    def log_api_error(self, error_response: Dict[str, Any], request_data: Optional[Dict[str, Any]] = None) -> bool:
        """
        Log API error with request context.
        
        Args:
            error_response: Error response dictionary
            request_data: Optional request context data
            
        Returns:
            bool: True if logging successful, False otherwise
        """
        error_info = error_response.get("error", {})
        
        log_data = {
            "error_id": error_info.get("error_id"),
            "error_type": error_info.get("type"),
            "message": error_info.get("message"),
            "status_code": error_info.get("status_code"),
            "details": error_info.get("details", {})
        }
        
        if request_data:
            log_data.update({
                "user_id": request_data.get("user_id"),
                "request_id": request_data.get("request_id"),
                "endpoint": request_data.get("endpoint"),
                "method": request_data.get("method"),
                "ip_address": request_data.get("ip_address"),
                "user_agent": request_data.get("user_agent")
            })
        
        return self.log_error(log_data)
    
    def log_system_error(self, error_type: str, message: str, error_id: Optional[str] = None, context: Optional[Dict[str, Any]] = None) -> bool:
        """
        Log system-level errors.
        
        Args:
            error_type: Type of error
            message: Error message
            error_id: Optional error ID
            context: Optional context information
            
        Returns:
            bool: True if logging successful, False otherwise
        """
        log_data = {
            "error_type": error_type,
            "message": message,
            "error_id": error_id,
            "details": context or {}
        }
        
        return self.log_error(log_data)
    
    def log_authentication_error(self, error_type: str, user_id: Optional[str] = None, ip_address: Optional[str] = None, context: Optional[Dict[str, Any]] = None) -> bool:
        """
        Log authentication-related errors.
        
        Args:
            error_type: Type of authentication error
            user_id: Optional user ID
            ip_address: Optional IP address
            context: Optional context information
            
        Returns:
            bool: True if logging successful, False otherwise
        """
        log_data = {
            "error_type": error_type,
            "message": f"Authentication error: {error_type}",
            "user_id": user_id,
            "ip_address": ip_address,
            "details": context or {}
        }
        
        return self.log_error(log_data)
    
    def log_validation_error(self, error_type: str, field_errors: Optional[Dict[str, str]] = None, user_id: Optional[str] = None, context: Optional[Dict[str, Any]] = None) -> bool:
        """
        Log validation errors.
        
        Args:
            error_type: Type of validation error
            field_errors: Optional field-specific errors
            user_id: Optional user ID
            context: Optional context information
            
        Returns:
            bool: True if logging successful, False otherwise
        """
        details = {"field_errors": field_errors} if field_errors else {}
        if context:
            details.update(context)
            
        log_data = {
            "error_type": error_type,
            "message": f"Validation error: {error_type}",
            "user_id": user_id,
            "details": details
        }
        
        return self.log_error(log_data)
    
    def log_business_logic_error(self, error_type: str, business_context: Optional[Dict[str, Any]] = None, user_id: Optional[str] = None) -> bool:
        """
        Log business logic errors.
        
        Args:
            error_type: Type of business logic error
            business_context: Optional business context
            user_id: Optional user ID
            
        Returns:
            bool: True if logging successful, False otherwise
        """
        log_data = {
            "error_type": error_type,
            "message": f"Business logic error: {error_type}",
            "user_id": user_id,
            "details": {
                "business_context": business_context or {}
            }
        }
        
        return self.log_error(log_data)
    
    def log_database_error(self, error_type: str, operation: Optional[str] = None, user_id: Optional[str] = None, context: Optional[Dict[str, Any]] = None) -> bool:
        """
        Log database-related errors.
        
        Args:
            error_type: Type of database error
            operation: Optional database operation
            user_id: Optional user ID
            context: Optional context information
            
        Returns:
            bool: True if logging successful, False otherwise
        """
        details = {"operation": operation} if operation else {}
        if context:
            details.update(context)
            
        log_data = {
            "error_type": error_type,
            "message": f"Database error: {error_type}",
            "user_id": user_id,
            "details": details
        }
        
        return self.log_error(log_data)
    
    def log_ai_service_error(self, error_type: str, provider: Optional[str] = None, model: Optional[str] = None, user_id: Optional[str] = None, context: Optional[Dict[str, Any]] = None) -> bool:
        """
        Log AI service errors.
        
        Args:
            error_type: Type of AI service error
            provider: Optional AI provider name
            model: Optional AI model name
            user_id: Optional user ID
            context: Optional context information
            
        Returns:
            bool: True if logging successful, False otherwise
        """
        details = {}
        if provider:
            details["provider"] = provider
        if model:
            details["model"] = model
        if context:
            details.update(context)
            
        log_data = {
            "error_type": error_type,
            "message": f"AI service error: {error_type}",
            "user_id": user_id,
            "details": details
        }
        
        return self.log_error(log_data)
    
    def log_email_service_error(self, error_type: str, user_id: Optional[str] = None, context: Optional[Dict[str, Any]] = None) -> bool:
        """
        Log email service errors.
        
        Args:
            error_type: Type of email service error
            user_id: Optional user ID
            context: Optional context information
            
        Returns:
            bool: True if logging successful, False otherwise
        """
        log_data = {
            "error_type": error_type,
            "message": f"Email service error: {error_type}",
            "user_id": user_id,
            "details": context or {}
        }
        
        return self.log_error(log_data)
    
    def log_verification_error(self, error_type: str, user_id: Optional[str] = None, context: Optional[Dict[str, Any]] = None) -> bool:
        """
        Log verification errors.
        
        Args:
            error_type: Type of verification error
            user_id: Optional user ID
            context: Optional context information
            
        Returns:
            bool: True if logging successful, False otherwise
        """
        log_data = {
            "error_type": error_type,
            "message": f"Verification error: {error_type}",
            "user_id": user_id,
            "details": context or {}
        }
        
        return self.log_error(log_data)
    
    def get_error_logs(self, date: Optional[str] = None, limit: int = 100) -> list:
        """
        Retrieve error logs for a specific date.
        
        Args:
            date: Date in YYYY-MM-DD format (defaults to today)
            limit: Maximum number of log entries to return
            
        Returns:
            list: List of error log entries
        """
        try:
            if not date:
                date = datetime.now().strftime("%Y-%m-%d")
            
            log_file = self.error_logs_dir / f"error_{date}.log"
            
            if not log_file.exists():
                return []
            
            logs = []
            with open(log_file, "r", encoding="utf-8") as file:
                for line in file:
                    if line.strip():
                        try:
                            log_entry = json.loads(line.strip())
                            logs.append(log_entry)
                        except json.JSONDecodeError:
                            continue
            
            return logs[-limit:] if limit else logs
            
        except Exception as e:
            print(f"Failed to read error logs: {str(e)}")
            return []
    
    def cleanup_old_logs(self, days_to_keep: int = 30) -> bool:
        """
        Clean up old log files beyond the specified retention period.
        
        Args:
            days_to_keep: Number of days to keep log files
            
        Returns:
            bool: True if cleanup successful, False otherwise
        """
        try:
            cutoff_date = datetime.now() - timedelta(days=days_to_keep)
            
            for log_file in self.error_logs_dir.glob("error_*.log"):
                try:
                    file_date_str = log_file.stem.replace("error_", "")
                    file_date = datetime.strptime(file_date_str, "%Y-%m-%d")
                    
                    if file_date < cutoff_date:
                        log_file.unlink()
                        
                except (ValueError, OSError):
                    continue
            
            return True
            
        except Exception as e:
            print(f"Failed to cleanup old logs: {str(e)}")
            return False


log_service = LogService() 