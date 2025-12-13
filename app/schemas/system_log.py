from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from datetime import datetime


class SystemLogEntry(BaseModel):
    """
    Schema for a single system log entry.
    """
    timestamp: Optional[str] = None
    level: Optional[str] = None
    error_id: Optional[str] = None
    error_type: Optional[str] = None
    message: Optional[str] = None
    status_code: Optional[int] = None
    details: Optional[Dict[str, Any]] = None
    user_id: Optional[int] = None
    request_id: Optional[str] = None
    endpoint: Optional[str] = None
    method: Optional[str] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    _line_number: Optional[int] = None
    _file_name: Optional[str] = None
    
    class Config:
        from_attributes = True


class SystemLogPaginatedData(BaseModel):
    """
    Schema for paginated system log data.
    """
    items: List[SystemLogEntry]
    total: int
    page: int
    per_page: int
    total_pages: int
    has_next: bool
    has_prev: bool
    
    class Config:
        from_attributes = True


class SystemLogResponse(BaseModel):
    """
    Schema for system log API response.
    """
    success: bool = True
    data: SystemLogPaginatedData
    
    class Config:
        from_attributes = True



