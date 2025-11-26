from pydantic import BaseModel
from typing import Optional
from app.schemas.base import BaseResponseSchema


class AiModelEstimateBase(BaseModel):
    """
    Base AI model estimate model with common estimate fields.
    """
    ai_model_id: int
    credits_per_million: float
    plan_id: int


class AiModelEstimateCreate(AiModelEstimateBase):
    """
    AI model estimate creation model.
    """
    pass


class AiModelEstimateUpdate(BaseModel):
    """
    AI model estimate update model with optional fields.
    """
    ai_model_id: Optional[int] = None
    credits_per_million: Optional[float] = None
    plan_id: Optional[int] = None


class AiModelEstimateResponse(AiModelEstimateBase, BaseResponseSchema):
    """
    AI model estimate response model with automatic UUID encoding.
    """
    uuid: str
    ai_model_id: int
    credits_per_million: float
    plan_id: int


class AiModelEstimateWithModelResponse(BaseModel):
    """
    AI model estimate response with model details.
    """
    uuid: str
    ai_model: dict
    credits_per_million: float
    plan_id: int


class AiModelEstimateListResponse(BaseModel):
    """
    AI model estimate list response model.
    """
    success: bool = True
    data: list[AiModelEstimateWithModelResponse]

