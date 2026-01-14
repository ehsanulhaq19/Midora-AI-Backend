from pydantic import BaseModel
from typing import Optional, Dict, Any
from datetime import datetime
from app.schemas.base import BaseResponseSchema


class PaymentBase(BaseModel):
    """
    Base payment model with common payment fields.
    """
    user_id: int
    subscription_id: Optional[int] = None
    amount: float
    currency: str = "USD"
    status: str
    payment_method: str
    payment_provider_invoice_id: Optional[str] = None
    discount_applied: Optional[float] = None
    provider_type: str
    provider_subscription_id: Optional[str] = None
    provider_status: Optional[str] = None
    response_payload: Optional[Dict[str, Any]] = None
    user_payment_method_id: Optional[int] = None


class PaymentCreate(PaymentBase):
    """
    Payment creation model.
    """
    pass


class PaymentUpdate(BaseModel):
    """
    Payment update model with optional fields.
    """
    user_id: Optional[int] = None
    subscription_id: Optional[int] = None
    amount: Optional[float] = None
    currency: Optional[str] = None
    status: Optional[str] = None
    payment_method: Optional[str] = None
    payment_provider_invoice_id: Optional[str] = None
    discount_applied: Optional[float] = None
    provider_type: Optional[str] = None
    provider_subscription_id: Optional[str] = None
    provider_status: Optional[str] = None
    response_payload: Optional[Dict[str, Any]] = None
    user_payment_method_id: Optional[int] = None


class PaymentResponse(PaymentBase, BaseResponseSchema):
    """
    Payment response model with automatic UUID encoding.
    """
    uuid: str
    user_id: int
    subscription_id: Optional[int] = None
    amount: float
    currency: str
    status: str
    payment_method: str
    payment_provider_invoice_id: Optional[str] = None
    discount_applied: Optional[float] = None
    provider_type: str
    provider_subscription_id: Optional[str] = None
    provider_status: Optional[str] = None
    response_payload: Optional[Dict[str, Any]] = None
    user_payment_method_id: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class AdminPaymentResponse(BaseResponseSchema):
    """
    Admin payment response model with automatic UUID encoding.
    Excludes user_id and subscription_id for privacy.
    """
    uuid: str
    amount: float
    currency: str
    status: str
    payment_method: str
    payment_provider_invoice_id: Optional[str] = None
    discount_applied: Optional[float] = None
    provider_type: str
    provider_subscription_id: Optional[str] = None
    provider_status: Optional[str] = None
    response_payload: Optional[Dict[str, Any]] = None
    user_payment_method_id: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

