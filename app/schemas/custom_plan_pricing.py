from pydantic import BaseModel, Field
from typing import Optional
from decimal import Decimal
from app.schemas.base import BaseModelResponse

class CustomPlanPricingCreate(BaseModel):
    """
    Schema for creating custom plan pricing.
    """
    price_per_sm: Decimal = Field(0.005, description="Price per standard message")
    price_per_upm: Decimal = Field(0.05, description="Price per UPM message")
    price_per_image: Decimal = Field(0.02, description="Price per image")
    price_per_audio: Decimal = Field(0.01, description="Price per audio minute")
    price_per_doc: Decimal = Field(0.002, description="Price per document page")
    min_monthly_fee: Decimal = Field(15.00, description="Minimum monthly fee")

class CustomPlanPricingUpdate(BaseModel):
    """
    Schema for updating custom plan pricing.
    """
    price_per_sm: Optional[Decimal] = Field(None, description="Price per standard message")
    price_per_upm: Optional[Decimal] = Field(None, description="Price per UPM message")
    price_per_image: Optional[Decimal] = Field(None, description="Price per image")
    price_per_audio: Optional[Decimal] = Field(None, description="Price per audio minute")
    price_per_doc: Optional[Decimal] = Field(None, description="Price per document page")
    min_monthly_fee: Optional[Decimal] = Field(None, description="Minimum monthly fee")

class CustomPlanPricingResponse(BaseModelResponse):
    """
    Schema for custom plan pricing response.
    """
    price_per_sm: Decimal
    price_per_upm: Decimal
    price_per_image: Decimal
    price_per_audio: Decimal
    price_per_doc: Decimal
    min_monthly_fee: Decimal 