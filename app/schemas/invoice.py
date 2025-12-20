from pydantic import BaseModel
from typing import Optional, TYPE_CHECKING
from datetime import datetime
from app.schemas.base import BaseResponseSchema

if TYPE_CHECKING:
    from app.schemas.subscription import SubscriptionResponse


class InvoiceBase(BaseModel):
    """
    Base invoice model with common invoice fields.
    """
    file_name: str
    file_path: str
    storage_type: str
    type: str = "invoice"


class InvoiceCreate(InvoiceBase):
    """
    Invoice creation model.
    """
    pass


class InvoiceUpdate(BaseModel):
    """
    Invoice update model with optional fields.
    """
    file_name: Optional[str] = None
    file_path: Optional[str] = None
    storage_type: Optional[str] = None
    type: Optional[str] = None


class InvoiceResponse(InvoiceBase, BaseResponseSchema):
    """
    Invoice response model with automatic UUID encoding.
    """
    uuid: str
    file_name: str
    file_path: str
    storage_type: str
    type: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class InvoiceSubscriptionBase(BaseModel):
    """
    Base invoice subscription model with common fields.
    """
    invoice_id: int
    subscription_id: int
    user_id: int


class InvoiceSubscriptionCreate(InvoiceSubscriptionBase):
    """
    Invoice subscription creation model.
    """
    pass


class InvoiceSubscriptionResponse(BaseResponseSchema):
    """
    Invoice subscription response model with automatic UUID encoding.
    Includes full invoice and subscription objects.
    """
    uuid: str
    invoice: InvoiceResponse
    subscription: "SubscriptionResponse"
    user_id: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class InvoiceWithSubscriptionResponse(BaseResponseSchema):
    """
    Invoice response with subscription details.
    """
    uuid: str
    file_name: str
    file_path: str
    storage_type: str
    type: str
    subscription_id: int
    subscription_uuid: Optional[str] = None
    plan_name: Optional[str] = None
    billing_cycle: Optional[str] = None
    amount: Optional[float] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

