from pydantic import BaseModel
from typing import Optional
from app.schemas.base import BaseResponseSchema
from app.models.subscription import BillingCycle


class SubscriptionHistoryBase(BaseModel):
    """
    Base subscription history model with common history fields.
    """
    user_id: int
    subscription_id: int
    plan_id: int
    action: str
    old_plan_id: Optional[int] = None
    billing_cycle: BillingCycle
    amount_paid: Optional[float] = None


class SubscriptionHistoryCreate(SubscriptionHistoryBase):
    """
    Subscription history creation model.
    """
    pass


class SubscriptionHistoryUpdate(BaseModel):
    """
    Subscription history update model with optional fields.
    """
    user_id: Optional[int] = None
    subscription_id: Optional[int] = None
    plan_id: Optional[int] = None
    action: Optional[str] = None
    old_plan_id: Optional[int] = None
    billing_cycle: Optional[BillingCycle] = None
    amount_paid: Optional[float] = None


class SubscriptionHistoryResponse(SubscriptionHistoryBase, BaseResponseSchema):
    """
    Subscription history response model with automatic UUID encoding.
    """
    uuid: str
    user_id: int
    subscription_id: int
    plan_id: int
    action: str
    old_plan_id: Optional[int] = None
    billing_cycle: BillingCycle
    amount_paid: Optional[float] = None

