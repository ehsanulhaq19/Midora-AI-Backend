from pydantic import BaseModel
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
    pass


class AiServiceProviderUpdate(BaseModel):
    """
    AI service provider update model with optional fields.
    """
    name: Optional[str] = None
    api_key: Optional[str] = None


class AiServiceProviderResponse(AiServiceProviderBase, BaseResponseSchema):
    """
    AI service provider response model with automatic UUID encoding.
    """
    uuid: str  # This will automatically contain the encoded UUID
    name: str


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
