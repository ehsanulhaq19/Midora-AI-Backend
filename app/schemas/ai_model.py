from pydantic import BaseModel
from typing import Optional, List
from app.schemas.base import BaseResponseSchema


class AiModelBase(BaseModel):
    """
    Base AI model model with common model fields.
    """
    model_name: str
    capability: str
    input_cost_per_million: str
    output_cost_per_million: str
    provider: str
    api_model_name: str
    image_path: Optional[str] = None
    is_fallback_model: bool = False
    is_default_model: bool = False


class AiModelCreate(AiModelBase):
    """
    AI model creation model.
    """
    service_provider_id: int
    generation_category: List[str]
    pass


class AiModelUpdate(BaseModel):
    """
    AI model update model with optional fields.
    """
    model_name: Optional[str] = None
    capability: Optional[str] = None
    input_cost_per_million: Optional[str] = None
    output_cost_per_million: Optional[str] = None
    provider: Optional[str] = None
    api_model_name: Optional[str] = None
    image_path: Optional[str] = None
    is_fallback_model: Optional[bool] = None
    is_default_model: Optional[bool] = None


class AiModelResponse(AiModelBase, BaseResponseSchema):
    """
    AI model response model with automatic UUID encoding.
    """
    id: Optional[int] = None
    uuid: str  # This will automatically contain the encoded UUID
    model_name: str
    capability: str
    input_cost_per_million: str
    output_cost_per_million: str
    provider: str
    api_model_name: str
    image_path: Optional[str] = None
    is_fallback_model: bool = False
    is_default_model: bool = False


class AiModelListResponse(BaseModel):
    """
    AI model list response model.
    """
    success: bool = True
    data: list[AiModelResponse]


class AiModelDetailResponse(BaseModel):
    """
    AI model detail response model.
    """
    success: bool = True
    data: AiModelResponse


class AiModelByProviderResponse(BaseModel):
    """
    AI model by provider response model.
    """
    success: bool = True
    data: List[AiModelResponse]


class AiModelDefaultAndFallbackResponse(BaseModel):
    """
    AI model default and fallback response model.
    """
    success: bool = True
    data: dict[str, dict[str, Optional[AiModelResponse]]]
