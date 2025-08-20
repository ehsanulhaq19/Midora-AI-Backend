from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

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

class MessageResponse(MessageBase):
    """
    Message response model with UUID instead of ID for security.
    """
    uuid: str
    created_at: Optional[datetime]
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True

class MessageListResponse(BaseModel):
    """
    Message list response model with pagination.
    """
    messages: List[MessageResponse]
    total: int
    page: int
    per_page: int
    total_pages: int

    class Config:
        from_attributes = True 