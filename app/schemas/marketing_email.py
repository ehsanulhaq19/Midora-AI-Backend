from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime
from app.schemas.base import BaseResponseSchema

class MarketingEmailBase(BaseModel):
    """
    Base marketing email model with common fields.
    """
    email: EmailStr
    source: Optional[str] = None
    notes: Optional[str] = None

class MarketingEmailCreate(MarketingEmailBase):
    """
    Marketing email creation model.
    """
    pass

class MarketingEmailResponse(MarketingEmailBase, BaseResponseSchema):
    """
    Marketing email response model with automatic UUID encoding.
    """
    uuid: str  # This will automatically contain the encoded UUID
    is_active: bool

class MarketingEmailSuccessResponse(BaseModel):
    """
    Marketing email success response model for simple operations.
    """
    message: str
    email: str
