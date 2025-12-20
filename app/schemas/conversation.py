from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from app.schemas.base import BaseResponseSchema, PaginatedResponse
from app.schemas.message import MessageResponse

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
    is_archived: Optional[bool] = Field(default=False, description="Whether the conversation is archived")
    related_messages: Optional[List[Dict[str, Any]]] = Field(
        default_factory=list, 
        description="Related messages when searching by message content"
    )

class ConversationListResponse(PaginatedResponse):
    """
    Conversation list response model with pagination.
    """
    conversations: List[ConversationResponse] 