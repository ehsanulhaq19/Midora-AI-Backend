from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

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

class ConversationResponse(ConversationBase):
    """
    Conversation response model with UUID instead of ID for security.
    """
    uuid: str
    created_at: Optional[datetime]
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True

class ConversationListResponse(BaseModel):
    """
    Conversation list response model with pagination.
    """
    conversations: List[ConversationResponse]
    total: int
    page: int
    per_page: int
    total_pages: int

    class Config:
        from_attributes = True 