from pydantic import BaseModel, Field
from typing import Optional
from app.schemas.base import BaseResponseSchema


class UserCreditsCreate(BaseModel):
    """
    Schema for creating a new user credits record.
    """
    user_id: int = Field(..., description="User ID")
    subscription_id: Optional[int] = Field(None, description="Subscription ID")
    credits_available: float = Field(0.0, ge=0, description="Available credits")
    credits_used: float = Field(0.0, ge=0, description="Used credits")


class UserCreditsUpdate(BaseModel):
    """
    Schema for updating an existing user credits record.
    """
    user_id: Optional[int] = Field(None, description="User ID")
    subscription_id: Optional[int] = Field(None, description="Subscription ID")
    credits_available: Optional[float] = Field(None, ge=0, description="Available credits")
    credits_used: Optional[float] = Field(None, ge=0, description="Used credits")


class UserCreditsResponse(BaseResponseSchema):
    """
    Schema for user credits response.
    """
    user_id: int
    subscription_id: Optional[int] = None
    credits_available: float
    credits_used: float
    deleted_at: Optional[str] = None

