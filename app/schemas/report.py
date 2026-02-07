"""
Report schema for request and response models.

Defines Pydantic models for report generation, retrieval, and response formatting.
"""

from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime
from app.schemas.base import BaseResponseSchema


class ReportBase(BaseModel):
    """
    Base report model with common report fields.
    """
    name: str
    report_type: str
    report_sub_type: str
    format: str = "pdf"
    status: str = "pending"
    path: Optional[str] = None
    error_message: Optional[str] = None
    report_metadata: Optional[Dict[str, Any]] = None


class ReportCreate(BaseModel):
    """
    Report creation model for generating new reports.
    """
    report_type: str = Field(..., description="Type of report to generate")
    report_sub_type: str = Field(..., description="Sub-type of report to generate")
    date_range_start: str = Field(..., description="Start date (YYYY-MM-DD format)")
    date_range_end: str = Field(..., description="End date (YYYY-MM-DD format)")
    format: str = Field(default="pdf", description="Output format (pdf, csv, xlsx, docx)")


class ReportUpdate(BaseModel):
    """
    Report update model with optional fields.
    """
    status: Optional[str] = None
    path: Optional[str] = None
    error_message: Optional[str] = None
    report_metadata: Optional[Dict[str, Any]] = None


class ReportResponse(ReportBase, BaseResponseSchema):
    """
    Report response model with automatic UUID encoding.
    Used for single report retrieval and creation responses.
    """
    uuid: str
    created_by: int
    date_range_start: Optional[datetime] = None
    date_range_end: Optional[datetime] = None
    is_deleted: bool = False
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class ReportListResponse(ReportBase, BaseResponseSchema):
    """
    Report list item response model.
    Used in paginated list responses.
    Inherits directly from BaseModel to preserve both uuid  fields.
    """
    uuid: str
    name: str
    report_type: str
    report_sub_type: str
    status: str
    format: str
    path: Optional[str] = None
    created_by: int
    date_range_start: Optional[datetime] = None
    date_range_end: Optional[datetime] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class ReportTypeResponse(BaseModel):
    """
    Report type response model.
    Used to return available report types and their sub-types.
    """
    type: str = Field(..., description="Report type identifier")
    sub_types: list[str] = Field(..., description="List of available sub-types for this type")

    class Config:
        from_attributes = True


class ReportPaginatedResponse(BaseModel):
    """
    Paginated report list response model.
    """
    reports: list[ReportListResponse]
    total_count: int
    skip: int
    limit: int

    class Config:
        from_attributes = True

