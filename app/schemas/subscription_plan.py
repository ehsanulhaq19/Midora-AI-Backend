from pydantic import BaseModel
from typing import Optional
from app.schemas.base import BaseResponseSchema


class SubscriptionPlanBase(BaseModel):
    """
    Base subscription plan model with common plan fields.
    """
    name: str
    slug: str
    monthly_price: float
    annual_price: float
    credits_per_month: int
    file_storage_gb: float
    vector_storage_entries: int
    message_history_days: Optional[int] = None
    priority_support: bool = False
    api_access: str
    team_user_limit: Optional[int] = None
    is_active: bool = True


class SubscriptionPlanCreate(SubscriptionPlanBase):
    """
    Subscription plan creation model.
    """
    pass


class SubscriptionPlanUpdate(BaseModel):
    """
    Subscription plan update model with optional fields.
    """
    name: Optional[str] = None
    slug: Optional[str] = None
    monthly_price: Optional[float] = None
    annual_price: Optional[float] = None
    credits_per_month: Optional[int] = None
    file_storage_gb: Optional[float] = None
    vector_storage_entries: Optional[int] = None
    message_history_days: Optional[int] = None
    priority_support: Optional[bool] = None
    api_access: Optional[str] = None
    team_user_limit: Optional[int] = None
    is_active: Optional[bool] = None


class SubscriptionPlanResponse(SubscriptionPlanBase, BaseResponseSchema):
    """
    Subscription plan response model with automatic UUID encoding.
    """
    uuid: str
    name: str
    slug: str
    monthly_price: float
    annual_price: float
    credits_per_month: int
    file_storage_gb: float
    vector_storage_entries: int
    message_history_days: Optional[int] = None
    priority_support: bool
    api_access: str
    team_user_limit: Optional[int] = None
    is_active: bool


class SubscriptionPlanListResponse(BaseModel):
    """
    Subscription plan list response model.
    """
    success: bool = True
    data: list[SubscriptionPlanResponse]

