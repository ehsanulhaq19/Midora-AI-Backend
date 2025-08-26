from pydantic import BaseModel, Field
from typing import Optional
from datetime import date
from app.schemas.base import BaseModelResponse

class UserUsageCreate(BaseModel):
    """
    Schema for creating a new user usage record.
    """
    user_id: int = Field(..., description="User ID")
    plan_id: int = Field(..., description="Plan ID")
    sm_used: int = Field(0, description="Standard messages used")
    upm_used: int = Field(0, description="UPM messages used")
    images_used: int = Field(0, description="Images used")
    audio_used: int = Field(0, description="Audio minutes used")
    docs_used: int = Field(0, description="Document pages used")
    period_start: date = Field(..., description="Usage period start date")
    period_end: date = Field(..., description="Usage period end date")

class UserUsageUpdate(BaseModel):
    """
    Schema for updating an existing user usage record.
    """
    sm_used: Optional[int] = Field(None, description="Standard messages used")
    upm_used: Optional[int] = Field(None, description="UPM messages used")
    images_used: Optional[int] = Field(None, description="Images used")
    audio_used: Optional[int] = Field(None, description="Audio minutes used")
    docs_used: Optional[int] = Field(None, description="Document pages used")

class UserUsageResponse(BaseModelResponse):
    """
    Schema for user usage response.
    """
    user_id: int
    plan_id: int
    sm_used: int
    upm_used: int
    images_used: int
    audio_used: int
    docs_used: int
    period_start: date
    period_end: date 