from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from app.schemas.base import BaseResponseSchema, PaginatedResponse

class ProjectBase(BaseModel):
    """
    Base project model with common project fields.
    """
    name: str = Field(..., min_length=1, max_length=255, description="Project name")

class ProjectCreate(ProjectBase):
    """
    Project creation model.
    """
    pass

class ProjectUpdate(BaseModel):
    """
    Project update model.
    """
    name: Optional[str] = Field(None, min_length=1, max_length=255, description="Project name")

class ProjectResponse(ProjectBase, BaseResponseSchema):
    """
    Project response model with automatic UUID encoding.
    """
    uuid: str  # This will automatically contain the encoded UUID
    created_by: int
    deleted_at: Optional[datetime] = None
    created_at: Optional[datetime]
    updated_at: Optional[datetime]

class ProjectListResponse(PaginatedResponse):
    """
    Project list response model with pagination.
    """
    items: List[ProjectResponse]

class ConversationInfo(BaseModel):
    """
    Conversation information for project conversations list.
    """
    name: str
    uuid: str
    created_at: Optional[datetime]

class ProjectConversationsResponse(PaginatedResponse):
    """
    Project conversations response model with pagination.
    """
    items: List[ConversationInfo]

