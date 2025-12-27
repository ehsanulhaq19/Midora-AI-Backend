from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from app.schemas.base import BaseModelResponse

class QueryUsageCreate(BaseModel):
    """
    Schema for creating a new query usage record.
    """
    user_id: int = Field(..., description="User ID")
    subscription_id: Optional[int] = Field(None, description="Subscription ID")
    input_message_id: Optional[int] = Field(None, description="Input message ID")
    output_message_id: Optional[int] = Field(None, description="Output message ID")
    input_tokens_count: int = Field(0, description="Number of input tokens")
    output_tokens_count: int = Field(0, description="Number of output tokens")
    extra_input_tokens_count: int = Field(0, description="Number of extra input tokens")
    extra_output_tokens_count: int = Field(0, description="Number of extra output tokens")
    status: int = Field(0, description="Status (0: Pending, 1: Success, 2: Failure, 3: Declined)")
    selected_model: Optional[str] = Field(None, description="Selected AI model")
    selected_provider: Optional[str] = Field(None, description="Selected AI provider")
    query_category: Optional[str] = Field(None, description="Query category")
    model_selection_type: int = Field(0, description="Model selection type (0: Auto, 1: Manual)")
    ai_model_id: Optional[int] = Field(None, description="AI model ID")
    cost: float = Field(0.0, description="Cost for this query")
    credits: float = Field(0.0, description="Credits for this query")
    extra_cost: float = Field(0.0, description="Extra cost for this query")
    extra_credits: float = Field(0.0, description="Extra credits for this query")
    total_cost: float = Field(0.0, description="Total cost for this query")
    total_credits: float = Field(0.0, description="Total credits for this query")

class QueryUsageUpdate(BaseModel):
    """
    Schema for updating an existing query usage record.
    """
    subscription_id: Optional[int] = Field(None, description="Subscription ID")
    input_message_id: Optional[int] = Field(None, description="Input message ID")
    output_message_id: Optional[int] = Field(None, description="Output message ID")
    input_tokens_count: Optional[int] = Field(None, description="Number of input tokens")
    output_tokens_count: Optional[int] = Field(None, description="Number of output tokens")
    extra_input_tokens_count: Optional[int] = Field(None, description="Number of extra input tokens")
    extra_output_tokens_count: Optional[int] = Field(None, description="Number of extra output tokens")
    status: Optional[int] = Field(None, description="Status (0: Pending, 1: Success, 2: Failure, 3: Declined)")
    selected_model: Optional[str] = Field(None, description="Selected AI model")
    selected_provider: Optional[str] = Field(None, description="Selected AI provider")
    query_category: Optional[str] = Field(None, description="Query category")
    model_selection_type: Optional[int] = Field(None, description="Model selection type (0: Auto, 1: Manual)")
    ai_model_id: Optional[int] = Field(None, description="AI model ID")
    cost: Optional[float] = Field(None, description="Cost for this query")
    credits: Optional[float] = Field(None, description="Credits for this query")
    extra_cost: Optional[float] = Field(None, description="Extra cost for this query")
    extra_credits: Optional[float] = Field(None, description="Extra credits for this query")
    total_cost: Optional[float] = Field(None, description="Total cost for this query")
    total_credits: Optional[float] = Field(None, description="Total credits for this query")

class QueryUsageResponse(BaseModelResponse):
    """
    Schema for query usage response.
    """
    user_id: int
    subscription_id: Optional[int]
    input_message_id: Optional[int]
    output_message_id: Optional[int]
    input_tokens_count: int
    output_tokens_count: int
    extra_input_tokens_count: int
    extra_output_tokens_count: int
    status: str
    selected_model: Optional[str]
    selected_provider: Optional[str]
    query_category: Optional[str]
    model_selection_type: str
    ai_model_id: Optional[int]
    cost: float
    credits: float
    extra_cost: float
    extra_credits: float
    total_cost: float
    total_credits: float

class QueryUsageListResponse(BaseModel):
    """
    Schema for paginated query usage list response.
    """
    success: bool
    data: list[QueryUsageResponse]
    total: int
    page: int
    limit: int
    total_pages: int
    message: str

class DailyCreditsUsage(BaseModel):
    """
    Schema for daily credits usage entry.
    """
    date: str = Field(..., description="Date in ISO format (YYYY-MM-DD)")
    credits_used: float = Field(..., description="Credits used on this date")

class ModelUsage(BaseModel):
    """
    Schema for model usage entry.
    """
    model_name: str = Field(..., description="Model name")
    percentage_used: float = Field(..., description="Percentage of total credits used by this model")

class QueryUsageAnalyticsResponse(BaseModel):
    """
    Schema for query usage analytics response.
    """
    success: bool
    data: dict = Field(..., description="Analytics data containing total_credits_used, total_queries, daily_credits_usage, and model_usage")
    message: str

class QueryUsageListItemResponse(BaseModel):
    """
    Schema for query usage list item response.
    """
    created_at: datetime = Field(..., description="Query usage creation timestamp")
    model_name: str = Field(..., description="AI model name or 'Midora AI' for auto selection")
    total_credits: float = Field(..., description="Total credits used")
    total_cost: float = Field(..., description="Total cost")
    subscription_plan_name: Optional[str] = Field(None, description="Linked subscription plan name")

class QueryUsageListItemListResponse(BaseModel):
    """
    Schema for query usage list response with date range filtering.
    """
    success: bool
    data: List[QueryUsageListItemResponse] = Field(..., description="List of query usage records")
    message: str
