from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from app.schemas.base import BaseModelResponse

class QueryUsageCreate(BaseModel):
    """
    Schema for creating a new query usage record.
    """
    user_id: int = Field(..., description="User ID")
    input_message_id: Optional[int] = Field(None, description="Input message ID")
    output_message_id: Optional[int] = Field(None, description="Output message ID")
    input_tokens_count: int = Field(0, description="Number of input tokens")
    output_tokens_count: int = Field(0, description="Number of output tokens")
    status: int = Field(0, description="Status (0: Pending, 1: Success, 2: Failure, 3: Declined)")
    selected_model: Optional[str] = Field(None, description="Selected AI model")
    selected_provider: Optional[str] = Field(None, description="Selected AI provider")
    query_category: Optional[str] = Field(None, description="Query category")
    model_selection_type: int = Field(0, description="Model selection type (0: Auto, 1: Manual)")
    sm_count: float = Field(0.0, description="Standard message count")
    upm_count: float = Field(0.0, description="Ultra-premium message count")

class QueryUsageUpdate(BaseModel):
    """
    Schema for updating an existing query usage record.
    """
    input_message_id: Optional[int] = Field(None, description="Input message ID")
    output_message_id: Optional[int] = Field(None, description="Output message ID")
    input_tokens_count: Optional[int] = Field(None, description="Number of input tokens")
    output_tokens_count: Optional[int] = Field(None, description="Number of output tokens")
    status: Optional[int] = Field(None, description="Status (0: Pending, 1: Success, 2: Failure, 3: Declined)")
    selected_model: Optional[str] = Field(None, description="Selected AI model")
    selected_provider: Optional[str] = Field(None, description="Selected AI provider")
    query_category: Optional[str] = Field(None, description="Query category")
    model_selection_type: Optional[int] = Field(None, description="Model selection type (0: Auto, 1: Manual)")
    sm_count: Optional[float] = Field(None, description="Standard message count")
    upm_count: Optional[float] = Field(None, description="Ultra-premium message count")

class QueryUsageResponse(BaseModelResponse):
    """
    Schema for query usage response.
    """
    user_id: int
    input_message_id: Optional[int]
    output_message_id: Optional[int]
    input_tokens_count: int
    output_tokens_count: int
    status: str
    selected_model: Optional[str]
    selected_provider: Optional[str]
    query_category: Optional[str]
    model_selection_type: str
    sm_count: float
    upm_count: float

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
