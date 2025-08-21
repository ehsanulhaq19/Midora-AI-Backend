from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from app.schemas.base import BaseResponseSchema, PaginatedResponse

class ConversationBase(BaseModel):
    """
    Base conversation model with common conversation fields.
    """
    name: str = Field(..., min_length=1, max_length=255, description="Conversation name")

class ConversationCreate(ConversationBase):
    """
    Conversation creation model.
    """
    pass

class ConversationUpdate(BaseModel):
    """
    Conversation update model.
    """
    name: Optional[str] = Field(None, min_length=1, max_length=255, description="Conversation name")

class ConversationResponse(ConversationBase, BaseResponseSchema):
    """
    Conversation response model with automatic UUID encoding.
    """
    uuid: str  # This will automatically contain the encoded UUID
    created_at: Optional[datetime]
    updated_at: Optional[datetime]

class ConversationListResponse(PaginatedResponse):
    """
    Conversation list response model with pagination.
    """
    conversations: List[ConversationResponse] 