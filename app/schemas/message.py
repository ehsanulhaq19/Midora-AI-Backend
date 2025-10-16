from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from app.schemas.base import BaseResponseSchema, PaginatedResponse
from app.schemas.user import UserResponse

class MessageBase(BaseModel):
    """
    Base message model with common message fields.
    """
    content: str = Field(..., min_length=1, max_length=10000, description="Message content")

class MessageCreate(MessageBase):
    """
    Message creation model.
    """
    pass

class MessageUpdate(BaseModel):
    """
    Message update model.
    """
    content: Optional[str] = Field(None, min_length=1, max_length=10000, description="Message content")

class MessageResponse(MessageBase, BaseResponseSchema):
    """
    Message response model with automatic UUID encoding.
    """
    uuid: str  # This will automatically contain the encoded UUID
    sender: UserResponse
    model_name: Optional[str] = None  # Model name from QueryUsage if available
    created_at: Optional[datetime]
    updated_at: Optional[datetime]

class MessageListResponse(PaginatedResponse):
    """
    Message list response model with pagination.
    """
    items: List[MessageResponse] 
    
class MessageData(MessageBase):
    """
    Message data model.
    """
    sender: UserResponse
    uuid: str
    model_name: Optional[str] = None  # Model name from QueryUsage if available
    created_at: Optional[datetime]
    updated_at: Optional[datetime]