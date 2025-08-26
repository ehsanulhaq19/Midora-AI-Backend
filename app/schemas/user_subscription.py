from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import date
from app.schemas.base import BaseModelResponse

class UserSubscriptionCreate(BaseModel):
    """
    Schema for creating a new user subscription.
    """
    user_id: int = Field(..., description="User ID")
    plan_id: int = Field(..., description="Plan ID")
    custom_config: Optional[Dict[str, Any]] = Field(None, description="Custom configuration for custom plans")
    start_date: date = Field(..., description="Subscription start date")
    end_date: Optional[date] = Field(None, description="Subscription end date")
    is_active: bool = Field(True, description="Whether the subscription is active")

class UserSubscriptionUpdate(BaseModel):
    """
    Schema for updating an existing user subscription.
    """
    plan_id: Optional[int] = Field(None, description="Plan ID")
    custom_config: Optional[Dict[str, Any]] = Field(None, description="Custom configuration for custom plans")
    end_date: Optional[date] = Field(None, description="Subscription end date")
    is_active: Optional[bool] = Field(None, description="Whether the subscription is active")

class UserSubscriptionResponse(BaseModelResponse):
    """
    Schema for user subscription response.
    """
    user_id: int
    plan_id: int
    custom_config: Optional[Dict[str, Any]] = None
    start_date: date
    end_date: Optional[date] = None
    is_active: bool 