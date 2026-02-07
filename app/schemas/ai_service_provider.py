from pydantic import BaseModel, field_validator
from typing import Optional
from app.schemas.base import BaseResponseSchema


class AiServiceProviderBase(BaseModel):
    """
    Base AI service provider model with common provider fields.
    """
    name: str


class AiServiceProviderCreate(AiServiceProviderBase):
    """
    AI service provider creation model.
    """
    api_key: str
    system_prompt: Optional[str] = None
    image_path: Optional[str] = None
    is_active: Optional[bool] = True

    @field_validator('system_prompt')
    @classmethod
    def validate_system_prompt(cls, v):
        """
        Validate system prompt does not exceed 4000 characters.
        """
        if v is not None and len(v) > 4000:
            raise ValueError("System prompt must not exceed 4000 characters")
        return v


class AiServiceProviderUpdate(BaseModel):
    """
    AI service provider update model with optional fields.
    """
    api_key: Optional[str] = None
    system_prompt: Optional[str] = None
    is_active: Optional[bool] = None
    image_path: Optional[str] = None

    @field_validator('system_prompt')
    @classmethod
    def validate_system_prompt(cls, v):
        """
        Validate system prompt does not exceed 4000 characters.
        """
        if v is not None and len(v) > 4000:
            raise ValueError("System prompt must not exceed 4000 characters")
        return v


class AiServiceProviderResponse(BaseResponseSchema):
    """
    AI service provider response model with automatic UUID encoding.
    Returns masked API key with first 4 and last 6 characters visible.
    """
    uuid: str
    name: str
    api_key: Optional[str] = None
    system_prompt: Optional[str] = None
    image_path: Optional[str] = None
    is_active: bool = True

    class Config:
        from_attributes = True


class AiServiceProviderListResponse(BaseModel):
    """
    AI service provider list response model.
    """
    success: bool = True
    data: list[AiServiceProviderResponse]


class AiServiceProviderDetailResponse(BaseModel):
    """
    AI service provider detail response model.
    """
    success: bool = True
    data: AiServiceProviderResponse
