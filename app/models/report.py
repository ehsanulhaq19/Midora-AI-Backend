from sqlalchemy import Column, String, Integer, ForeignKey, DateTime, Boolean, Enum as SQLEnum, JSON
from sqlalchemy.orm import relationship
from app.models.base import BaseModel
import enum


class ReportStatus(str, enum.Enum):
    """
    Enum for report status.
    """
    SUCCESS = "success"
    ERROR = "error"
    PENDING = "pending"


class ReportFormat(str, enum.Enum):
    """
    Enum for report format.
    """
    CSV = "csv"
    XLSX = "xlsx"
    DOCX = "docx"
    HTML = "html"
    PDF = "pdf"


class Report(BaseModel):
    """
    Report model representing generated reports.
    
    Inherits from BaseModel to get id, uuid, created_at, and updated_at fields.
    Contains report-specific fields like name, type, sub_type, format, and storage path.
    Supports soft deletion via is_deleted field.
    """
    __tablename__ = "reports"

    name = Column(String, nullable=False, index=True)
    report_type = Column(String, nullable=False, index=True)
    report_sub_type = Column(String, nullable=False, index=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    format = Column(SQLEnum(ReportFormat), nullable=False, default=ReportFormat.PDF)
    path = Column(String, nullable=True)
    is_deleted = Column(Boolean, default=False, nullable=False)
    status = Column(SQLEnum(ReportStatus), nullable=False, default=ReportStatus.PENDING)
    date_range_start = Column(DateTime(timezone=True), nullable=True)
    date_range_end = Column(DateTime(timezone=True), nullable=True)
    error_message = Column(String, nullable=True)
    report_metadata = Column(JSON, nullable=True)

    user = relationship("User", foreign_keys=[created_by])

    def __repr__(self):
        """
        String representation of the Report instance.
        
        Returns:
            str: String representation with class name, id, and name
        """
        return f"<Report(id={self.id}, name={self.name}, type={self.report_type})>"

    def to_dict(self):
        """
        Convert Report instance to dictionary representation.
        
        Returns both original and encoded UUID for internal use.
        
        Returns:
            dict: Dictionary containing report fields with both original and encoded UUID
        """
        base_dict = super().to_dict()
        
        report_dict = {
            "uuid": base_dict["uuid"],
            "encoded_uuid": base_dict["encoded_uuid"],
            "name": self.name,
            "report_type": self.report_type,
            "report_sub_type": self.report_sub_type,
            "created_by": self.created_by,
            "created_by_user": self.user.to_dict() if self.user else None,
            "format": self.format.value if self.format else None,
            "path": self.path,
            "is_deleted": self.is_deleted,
            "status": self.status.value if self.status else None,
            "date_range_start": self.date_range_start.isoformat() if self.date_range_start else None,
            "date_range_end": self.date_range_end.isoformat() if self.date_range_end else None,
            "error_message": self.error_message,
            "metadata": self.report_metadata,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return report_dict

