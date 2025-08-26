from pydantic import BaseModel, Field
from typing import Optional
from decimal import Decimal
from app.schemas.base import BaseModelResponse

class CustomPlanRuleCreate(BaseModel):
    """
    Schema for creating a new custom plan rule.
    """
    min_price: Decimal = Field(..., description="Minimum price for this rule")
    max_price: Decimal = Field(..., description="Maximum price for this rule")
    suggested_plan_id: int = Field(..., description="ID of the suggested plan")

class CustomPlanRuleUpdate(BaseModel):
    """
    Schema for updating an existing custom plan rule.
    """
    min_price: Optional[Decimal] = Field(None, description="Minimum price for this rule")
    max_price: Optional[Decimal] = Field(None, description="Maximum price for this rule")
    suggested_plan_id: Optional[int] = Field(None, description="ID of the suggested plan")

class CustomPlanRuleResponse(BaseModelResponse):
    """
    Schema for custom plan rule response.
    """
    min_price: Decimal
    max_price: Decimal
    suggested_plan_id: int 