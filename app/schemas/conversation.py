from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from app.schemas.base import BaseResponseSchema, PaginatedResponse
from app.schemas.message import MessageResponse
from app.schemas.project import ProjectResponse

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
    project: Optional[ProjectResponse] = None

class ConversationListResponse(PaginatedResponse):
    """
    Conversation list response model with pagination.
    """
    conversations: List[ConversationResponse]

class ConversationEmbeddingSearchRequest(BaseModel):
    """
    Request model for searching conversation embeddings.
    """
    query: str = Field(..., min_length=1, description="Search query text")
    top_k: Optional[int] = Field(None, ge=1, le=100, description="Number of results to return (default: configured value)")

class ConversationEmbeddingSearchItem(BaseModel):
    """
    Individual search result item from conversation embedding search.
    """
    id: str = Field(..., description="Unique identifier of the search result")
    distance: float = Field(..., description="Distance/relevance score (lower is more relevant)")
    content: str = Field(..., description="Content text from the conversation")
    content_type: Optional[str] = Field(None, description="Type of content (user_message or ai_response)")
    message_id: Optional[int] = Field(None, description="ID of the message")
    conversation_id: Optional[int] = Field(None, description="ID of the conversation")
    created_at: Optional[str] = Field(None, description="ISO format timestamp when the content was created")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional metadata")
    search_type: Optional[str] = Field(None, description="Type of search (vector or keyword)")

class ConversationEmbeddingSearchResponse(BaseModel):
    """
    Response model for conversation embedding search.
    """
    results: List[ConversationEmbeddingSearchItem] = Field(default_factory=list, description="List of search results")
    total: int = Field(..., description="Total number of results found")
    conversation_uuid: str = Field(..., description="Encoded UUID of the conversation")
    query: str = Field(..., description="Original search query") 

class ConversationLinkRequest(BaseModel):
    """
    Request model to link two conversations together by encoded UUID.
    """
    linked_conversation_uuid: str = Field(..., description="Encoded UUID of the conversation to link")