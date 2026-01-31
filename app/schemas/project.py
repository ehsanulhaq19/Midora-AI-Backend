from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from app.schemas.base import BaseResponseSchema, PaginatedResponse
from app.schemas.file import FileResponse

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
    uuid: str
    deleted_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

class ProjectListResponse(PaginatedResponse):
    """
    Project list response model with pagination.
    """
    items: List[ProjectResponse]

class ConversationInfo(BaseResponseSchema):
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

class ProjectFileResponse(BaseResponseSchema):
    """
    Project file response model.
    
    Represents a file that belongs to a project.
    Excludes integer id field to prevent exposing internal IDs.
    """
    uuid: str
    filename: str
    file_extension: str
    file_type: str
    file_size: int
    file_path: str
    storage_type: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

class ProjectConversationLinkRequest(BaseModel):
    """
    Request model for linking conversation to project.
    """
    project_uuid: str = Field(..., description="Encoded UUID of the project")
    conversation_uuid: str = Field(..., description="Encoded UUID of the conversation")

class ProjectConversationResponse(BaseResponseSchema):
    """
    Project-Conversation relationship response model.
    
    Represents the relationship between a project and a conversation.
    """
    uuid: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

