from pydantic import BaseModel, Field
from typing import Optional
from app.schemas.base import BaseModelResponse

class PlanAllowanceCreate(BaseModel):
    """
    Schema for creating a new plan allowance.
    """
    plan_id: int = Field(..., description="Plan ID")
    standard_messages: int = Field(0, description="Number of standard messages")
    upm_messages: int = Field(0, description="Number of UPM messages")
    images: int = Field(0, description="Number of images")
    audio_minutes: int = Field(0, description="Number of audio minutes")
    doc_pages: int = Field(0, description="Number of document pages")

class PlanAllowanceUpdate(BaseModel):
    """
    Schema for updating an existing plan allowance.
    """
    standard_messages: Optional[int] = Field(None, description="Number of standard messages")
    upm_messages: Optional[int] = Field(None, description="Number of UPM messages")
    images: Optional[int] = Field(None, description="Number of images")
    audio_minutes: Optional[int] = Field(None, description="Number of audio minutes")
    doc_pages: Optional[int] = Field(None, description="Number of document pages")

class PlanAllowanceResponse(BaseModelResponse):
    """
    Schema for plan allowance response.
    """
    plan_id: int
    standard_messages: int
    upm_messages: int
    images: int
    audio_minutes: int
    doc_pages: int 