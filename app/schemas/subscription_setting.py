from pydantic import BaseModel, Field
from typing import Optional
from app.schemas.base import BaseResponseSchema


class SubscriptionSettingCreate(BaseModel):
    """
    Schema for creating a new subscription setting.
    """
    subscription_plan_id: int = Field(..., description="Subscription plan ID")
    credits_limit_cost: float = Field(..., gt=0, description="Credit limit for the subscription plan")


class SubscriptionSettingUpdate(BaseModel):
    """
    Schema for updating an existing subscription setting.
    """
    subscription_plan_id: Optional[int] = Field(None, description="Subscription plan ID")
    credits_limit_cost: Optional[float] = Field(None, gt=0, description="Credit limit for the subscription plan")


class SubscriptionSettingResponse(BaseResponseSchema):
    """
    Schema for subscription setting response.
    """
    uuid: str
    subscription_plan_id: int
    subscription_plan_name: Optional[str] = None
    credits_limit_cost: float
    deleted_at: Optional[str] = None


class SubscriptionSettingListResponse(BaseModel):
    """
    Schema for paginated subscription setting list response.
    """
    success: bool = True
    data: list[SubscriptionSettingResponse]
    total: int
    page: int
    limit: int
    total_pages: int
    message: str

