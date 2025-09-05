from pydantic import BaseModel
from typing import Any, Optional, Dict, Generic, TypeVar

# Generic type for data payload
T = TypeVar('T')

class ErrorDetail(BaseModel):
    """
    Standardized error detail structure.
    """
    type: str
    message: str
    status_code: int
    error_id: Optional[str] = None
    details: Optional[Dict[str, Any]] = None

class SuccessResponse(BaseModel, Generic[T]):
    """
    Standardized success response structure.
    
    Example:
    {
        "success": True,
        "data": {
            // actual response data
        }
    }
    """
    success: bool = True
    data: T

class ErrorResponse(BaseModel):
    """
    Standardized error response structure.
    
    Example:
    {
        "success": False,
        "error_type": "RELATED_ERROR_TYPE",
        "error_message": "RELATED_SHORT_MESSAGE"
    }
    """
    success: bool = False
    error_type: str
    error_message: str
    error_id: Optional[str] = None
    details: Optional[Dict[str, Any]] = None

class PaginatedData(BaseModel, Generic[T]):
    """
    Paginated data structure for list responses.
    """
    items: list[T]
    total: int
    page: int
    per_page: int
    total_pages: int

class PaginatedSuccessResponse(BaseModel, Generic[T]):
    """
    Standardized paginated success response structure.
    
    Example:
    {
        "success": True,
        "data": {
            "items": [...],
            "total": 100,
            "page": 1,
            "per_page": 20,
            "total_pages": 5
        }
    }
    """
    success: bool = True
    data: PaginatedData[T]

class MessageResponse(BaseModel):
    """
    Simple message response for operations that don't return data.
    
    Example:
    {
        "success": True,
        "data": {
            "message": "Operation completed successfully"
        }
    }
    """
    message: str

class SimpleSuccessResponse(BaseModel):
    """
    Simple success response for operations that only return a message.
    
    Example:
    {
        "success": True,
        "data": {
            "message": "Operation completed successfully"
        }
    }
    """
    success: bool = True
    data: MessageResponse
