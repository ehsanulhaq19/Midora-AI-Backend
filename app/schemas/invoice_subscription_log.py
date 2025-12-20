from pydantic import BaseModel
from typing import Optional, TYPE_CHECKING
from datetime import datetime
from app.schemas.base import BaseResponseSchema

if TYPE_CHECKING:
    from app.schemas.user import UserResponse
    from app.schemas.subscription_plan import SubscriptionPlanResponse
    from app.schemas.subscription import SubscriptionResponse
    from app.schemas.payment import PaymentResponse


class InvoiceSubscriptionLogBase(BaseModel):
    """
    Base invoice subscription log model with common fields.
    """
    user_id: int
    plan_id: Optional[int] = None
    subscription_id: Optional[int] = None
    payment_id: Optional[int] = None
    file_name: Optional[str] = None
    content: Optional[str] = None
    response: Optional[str] = None
    status: str = "Pending"


class InvoiceSubscriptionLogCreate(InvoiceSubscriptionLogBase):
    """
    Invoice subscription log creation model.
    """
    pass


class InvoiceSubscriptionLogResponse(BaseResponseSchema):
    """
    Invoice subscription log response model with automatic UUID encoding.
    Includes full user, plan, subscription, and payment objects.
    """
    uuid: str
    file_name: Optional[str] = None
    content: Optional[str] = None
    response: Optional[str] = None
    status: str
    user: Optional["UserResponse"] = None
    plan: Optional["SubscriptionPlanResponse"] = None
    subscription: Optional["SubscriptionResponse"] = None
    payment: Optional["PaymentResponse"] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class InvoiceSubscriptionLogListResponse(BaseModel):
    """
    Paginated invoice subscription log list response model.
    """
    items: list[InvoiceSubscriptionLogResponse]
    total: int
    page: int
    limit: int
    total_pages: int

    class Config:
        from_attributes = True


# Import the actual models to resolve forward references
from app.schemas.user import UserResponse
from app.schemas.subscription_plan import SubscriptionPlanResponse
from app.schemas.subscription import SubscriptionResponse
from app.schemas.payment import PaymentResponse

# Rebuild models to resolve forward references
InvoiceSubscriptionLogResponse.model_rebuild()
InvoiceSubscriptionLogListResponse.model_rebuild()
