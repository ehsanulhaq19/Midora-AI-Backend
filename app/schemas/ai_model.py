from pydantic import BaseModel
from typing import Optional, List
from app.schemas.base import BaseResponseSchema


class AiModelBase(BaseModel):
    model_name: str
    input_cost_per_million: str
    output_cost_per_million: str
    provider: str
    api_model_name: str
    image_path: Optional[str] = None
    is_fallback_model: bool = False
    is_default_model: bool = False


class AiModelCreate(AiModelBase):
    service_provider_id: int


class AiModelUpdate(BaseModel):
    model_name: Optional[str] = None
    input_cost_per_million: Optional[str] = None
    output_cost_per_million: Optional[str] = None
    provider: Optional[str] = None
    api_model_name: Optional[str] = None
    image_path: Optional[str] = None
    is_fallback_model: Optional[bool] = None
    is_default_model: Optional[bool] = None
    is_active: Optional[bool] = None
    service_provider_id: Optional[int] = None


class AiModelResponse(AiModelBase, BaseResponseSchema):
    id: Optional[int] = None
    uuid: str
    model_name: str
    input_cost_per_million: str
    output_cost_per_million: str
    provider: str
    api_model_name: str
    image_path: Optional[str] = None
    is_fallback_model: bool = False
    is_default_model: bool = False
    available: Optional[bool] = True
    model_type: Optional[str] = "low"


class AiModelListResponse(BaseModel):
    success: bool = True
    data: list[AiModelResponse]


class AiModelDetailResponse(BaseModel):
    success: bool = True
    data: AiModelResponse


class AiModelByProviderResponse(BaseModel):
    success: bool = True
    data: List[AiModelResponse]


class AiModelDefaultAndFallbackResponse(BaseModel):
    success: bool = True
    data: dict[str, dict[str, Optional[AiModelResponse]]]
