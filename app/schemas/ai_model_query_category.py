from pydantic import BaseModel
from typing import Optional
from app.schemas.base import BaseModelResponse


class AiModelQueryCategoryCreate(BaseModel):
    """
    Schema for creating a new AI model query category relationship.
    """
    ai_model_id: int
    query_category_id: int

    class Config:
        from_attributes = True


class AiModelQueryCategoryUpdate(BaseModel):
    """
    Schema for updating an existing AI model query category relationship.
    """
    ai_model_id: Optional[int] = None
    query_category_id: Optional[int] = None

    class Config:
        from_attributes = True


class AiModelQueryCategoryResponse(BaseModelResponse):
    """
    Schema for AI model query category relationship response.
    """
    ai_model_id: int
    query_category_id: int
    ai_model_uuid: Optional[str] = None
    ai_model_encoded_uuid: Optional[str] = None
    query_category_uuid: Optional[str] = None
    query_category_encoded_uuid: Optional[str] = None

    class Config:
        from_attributes = True


class AiModelQueryCategoryListResponse(BaseModelResponse):
    """
    Schema for AI model query category relationship list response.
    """
    relationships: list[AiModelQueryCategoryResponse]
    count: int

    class Config:
        from_attributes = True


class AiModelQueryCategoryDetailResponse(BaseModelResponse):
    """
    Schema for AI model query category relationship detail response.
    """
    relationship: AiModelQueryCategoryResponse

    class Config:
        from_attributes = True
