from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime
from app.schemas.base import BaseModelResponse

class RoleCreate(BaseModel):
    """
    Schema for creating a new role.
    """
    name: str = Field(..., description="Role name", min_length=1, max_length=50)
    description: Optional[str] = Field(None, description="Role description", max_length=200)

class RoleUpdate(BaseModel):
    """
    Schema for updating a role.
    """
    name: Optional[str] = Field(None, description="Role name", min_length=1, max_length=50)
    description: Optional[str] = Field(None, description="Role description", max_length=200)
    is_active: Optional[bool] = Field(None, description="Role active status")

class RoleResponse(BaseModelResponse):
    """
    Schema for role response.
    """
    name: str
    description: Optional[str] = None
    is_active: bool

class RoleListResponse(BaseModel):
    """
    Schema for list of roles response.
    """
    roles: List[RoleResponse]

class UserRoleAssign(BaseModel):
    """
    Schema for assigning a role to a user.
    """
    user_uuid: str = Field(..., description="Encoded UUID of the user")
    role_uuid: str = Field(..., description="Encoded UUID of the role")

class UserRoleResponse(BaseModel):
    """
    Schema for user role response.
    """
    user_uuid: str
    roles: List[RoleResponse]
    message: Optional[str] = None 