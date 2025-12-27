from pydantic import BaseModel
from typing import Optional, Dict, Any
from app.schemas.base import BaseResponseSchema
from app.models.user_payment_method import PaymentMethodType


class UserPaymentMethodBase(BaseModel):
    """
    Base user payment method model with common payment method fields.
    """
    user_id: int
    type: PaymentMethodType = PaymentMethodType.CARD
    card_name: Optional[str] = None
    last_4_digits: Optional[str] = None
    saved_card_info: Optional[Dict[str, Any]] = None
    payment_method_id: str
    provider_type: str
    customer_id: Optional[str] = None


class UserPaymentMethodCreate(UserPaymentMethodBase):
    """
    User payment method creation model.
    """
    pass


class UserPaymentMethodUpdate(BaseModel):
    """
    User payment method update model with optional fields.
    """
    card_name: Optional[str] = None
    last_4_digits: Optional[str] = None
    saved_card_info: Optional[Dict[str, Any]] = None
    customer_id: Optional[str] = None


class UserPaymentMethodResponse(UserPaymentMethodBase, BaseResponseSchema):
    """
    User payment method response model with automatic UUID encoding.
    """
    uuid: str
    type: str
    card_name: Optional[str] = None
    last_4_digits: Optional[str] = None
    saved_card_info: Optional[Dict[str, Any]] = None
    payment_method_id: str
    provider_type: str
    customer_id: Optional[str] = None
    deleted_at: Optional[str] = None

