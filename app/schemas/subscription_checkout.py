from pydantic import BaseModel
from typing import Optional
from app.schemas.subscription import SubscriptionResponse


class SubscriptionCheckoutRequest(BaseModel):
    """
    Subscription checkout request schema.
    """
    plan_uuid: str
    billing_cycle: str
    full_name: str
    email: str
    country: str
    address_line_1: str
    address_line_2: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    postal_code: Optional[str] = None
    payment_method_id: Optional[str] = None
    user_payment_method_uuid: Optional[str] = None
    stripe_customer_id: Optional[str] = None


class SubscriptionCheckoutResponse(BaseModel):
    """
    Subscription checkout response schema.
    """
    success: bool
    message: str
    subscription: SubscriptionResponse



