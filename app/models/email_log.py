from sqlalchemy import Column, String, Text, Enum as SQLEnum
from app.models.base import BaseModel
import enum


class EmailLogStatus(str, enum.Enum):
    """
    Enum for email log status.
    """
    PENDING = "Pending"
    FAILED = "Failed"
    SUCCESS = "Success"


class EmailLog(BaseModel):
    """
    EmailLog model representing email sending logs.
    
    Inherits from BaseModel to get id, uuid, created_at, and updated_at fields.
    Contains email-specific fields like to, from, subject, message, response, and status.
    """
    __tablename__ = "email_logs"

    to_email = Column(String, nullable=False, index=True)
    from_email = Column(String, nullable=False)
    subject = Column(String, nullable=False)
    message = Column(Text, nullable=False)
    response = Column(Text, nullable=True)
    status = Column(SQLEnum(EmailLogStatus), nullable=False, default=EmailLogStatus.PENDING)

    def __repr__(self):
        """
        String representation of the EmailLog instance.
        
        Returns:
            str: String representation with class name, id, to_email, and status
        """
        return f"<EmailLog(id={self.id}, to_email={self.to_email}, status={self.status.value})>"

    def to_dict(self):
        """
        Convert EmailLog instance to dictionary representation.
        
        Returns both original and encoded UUID for internal use.
        
        Returns:
            dict: Dictionary containing email log fields with both original and encoded UUID
        """
        base_dict = super().to_dict()
        
        email_log_dict = {
            "uuid": base_dict["uuid"],
            "encoded_uuid": base_dict["encoded_uuid"],
            "to_email": self.to_email,
            "from_email": self.from_email,
            "subject": self.subject,
            "message": self.message,
            "response": self.response,
            "status": self.status.value if self.status else None,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return email_log_dict












