from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from decimal import Decimal
from app.schemas.base import BaseModelResponse

class PlanCreate(BaseModel):
    """
    Schema for creating a new plan.
    """
    name: str = Field(..., description="Plan name")
    price_monthly: Decimal = Field(..., description="Monthly price")
    price_yearly: Optional[Decimal] = Field(None, description="Yearly price")
    is_custom: bool = Field(False, description="Whether this is a custom plan")

class PlanUpdate(BaseModel):
    """
    Schema for updating an existing plan.
    """
    name: Optional[str] = Field(None, description="Plan name")
    price_monthly: Optional[Decimal] = Field(None, description="Monthly price")
    price_yearly: Optional[Decimal] = Field(None, description="Yearly price")
    is_custom: Optional[bool] = Field(None, description="Whether this is a custom plan")

class PlanResponse(BaseModelResponse):
    """
    Schema for plan response.
    """
    name: str
    price_monthly: Optional[Decimal] = None
    price_yearly: Optional[Decimal] = None
    is_custom: bool

class PlanListResponse(BaseModel):
    """
    Schema for list of plans response.
    """
    plans: list[PlanResponse]
    total: int 