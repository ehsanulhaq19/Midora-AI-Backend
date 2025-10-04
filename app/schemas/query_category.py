from pydantic import BaseModel
from typing import Optional
from app.schemas.base import BaseModelResponse


class QueryCategoryCreate(BaseModel):
    """
    Schema for creating a new query category.
    """
    name: str

    class Config:
        from_attributes = True


class QueryCategoryUpdate(BaseModel):
    """
    Schema for updating an existing query category.
    """
    name: Optional[str] = None

    class Config:
        from_attributes = True


class QueryCategoryResponse(BaseModelResponse):
    """
    Schema for query category response.
    """
    name: str

    class Config:
        from_attributes = True


class QueryCategoryListResponse(BaseModelResponse):
    """
    Schema for query category list response.
    """
    query_categories: list[QueryCategoryResponse]
    count: int

    class Config:
        from_attributes = True


class QueryCategoryDetailResponse(BaseModelResponse):
    """
    Schema for query category detail response.
    """
    query_category: QueryCategoryResponse

    class Config:
        from_attributes = True
