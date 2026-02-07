from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from app.schemas.base import BaseResponseSchema


class EmailLogBase(BaseModel):
    """
    Base email log model with common email log fields.
    """
    to_email: str
    from_email: str
    subject: str
    message: str
    response: Optional[str] = None
    status: str = "Pending"


class EmailLogCreate(EmailLogBase):
    """
    Email log creation model.
    """
    pass


class EmailLogResponse(EmailLogBase, BaseResponseSchema):
    """
    Email log response model with automatic UUID encoding.
    """
    uuid: str
    to_email: str
    from_email: str
    subject: str
    message: str
    response: Optional[str] = None
    status: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class EmailLogListResponse(BaseModel):
    """
    Paginated email log list response model.
    """
    items: list[EmailLogResponse]
    total: int
    page: int
    limit: int
    total_pages: int

    class Config:
        from_attributes = True












