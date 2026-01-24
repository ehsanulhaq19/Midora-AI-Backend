from pydantic import BaseModel, Field
from typing import Optional, List, Union, Literal
from datetime import datetime
from app.schemas.base import BaseResponseSchema, PaginatedResponse
from app.schemas.user import UserResponse

class LinkedFileResponse(BaseModel):
    """
    Linked file response model for messages.
    """
    uuid: str = Field(..., description="Encoded file UUID")
    filename: str = Field(..., description="Original filename")
    file_extension: str = Field(..., description="File extension")
    file_type: str = Field(..., description="MIME type of the file")
    file_size: int = Field(..., description="File size in bytes")
    storage_type: str = Field(..., description="Storage type (s3 or offline)")

class MessageBase(BaseModel):
    """
    Base message model with common message fields.
    
    Supports content up to 40000 characters. Messages exceeding 20000 characters
    are automatically split across content and content_2 database fields, but
    are transparently combined in API responses.
    """
    content: str = Field(..., min_length=1, max_length=40000, description="Message content (max 40000 characters)")

class MessageCreate(MessageBase):
    """
    Message creation model.
    """
    pass

class MessageUpdate(BaseModel):
    """
    Message update model.
    
    Supports content updates up to 40000 characters. Content exceeding 20000 characters
    will be automatically split and stored across content and content_2 fields.
    """
    content: Optional[str] = Field(None, min_length=1, max_length=40000, description="Message content (max 40000 characters)")

class MessageResponse(MessageBase, BaseResponseSchema):
    """
    Message response model with automatic UUID encoding.
    """
    uuid: str  # This will automatically contain the encoded UUID
    sender: UserResponse
    model_name: Optional[str] = None  # Model name from QueryUsage if available
    linked_files: List[LinkedFileResponse] = Field(default_factory=list, description="List of linked files")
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
    id: int
    sender: UserResponse
    uuid: str
    encoded_uuid: str
    model_name: Optional[str] = None  # Model name from QueryUsage if available
    linked_files: List[LinkedFileResponse] = Field(default_factory=list, description="List of linked files")
    created_at: Optional[datetime]
    updated_at: Optional[datetime]

class GroupedMessageItem(BaseModel):
    """
    Represents a single message group item.
    """
    type: Literal["single_message", "multi_message"]
    messages: List[MessageResponse]
    parent_message_uuid: Optional[str] = None  # Encoded UUID of parent message if applicable

class GroupedMessageListResponse(PaginatedResponse):
    """
    Grouped message list response model with pagination.
    """
    items: List[GroupedMessageItem]