from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from app.schemas.base import BaseResponseSchema


class SubscriptionBase(BaseModel):
    """
    Base subscription model with common subscription fields.
    """
    user_id: int
    plan_id: int
    status: str
    billing_cycle: str
    current_period_start: datetime
    current_period_end: datetime
    cancel_at_period_end: bool = False
    canceled_at: Optional[datetime] = None
    stripe_subscription_id: Optional[str] = None
    stripe_customer_id: Optional[str] = None


class SubscriptionCreate(SubscriptionBase):
    """
    Subscription creation model.
    """
    pass


class SubscriptionUpdate(BaseModel):
    """
    Subscription update model with optional fields.
    """
    user_id: Optional[int] = None
    plan_id: Optional[int] = None
    status: Optional[str] = None
    billing_cycle: Optional[str] = None
    current_period_start: Optional[datetime] = None
    current_period_end: Optional[datetime] = None
    cancel_at_period_end: Optional[bool] = None
    canceled_at: Optional[datetime] = None
    stripe_subscription_id: Optional[str] = None
    stripe_customer_id: Optional[str] = None


class SubscriptionResponse(SubscriptionBase, BaseResponseSchema):
    """
    Subscription response model with automatic UUID encoding.
    """
    uuid: str
    user_id: int
    plan_id: int
    status: str
    billing_cycle: str
    current_period_start: datetime
    current_period_end: datetime
    cancel_at_period_end: bool
    canceled_at: Optional[datetime] = None
    stripe_subscription_id: Optional[str] = None
    stripe_customer_id: Optional[str] = None

