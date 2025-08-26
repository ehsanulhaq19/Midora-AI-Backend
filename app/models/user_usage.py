from sqlalchemy import Column, Integer, ForeignKey, Date
from sqlalchemy.orm import relationship
from app.models.base import BaseModel

class UserUsage(BaseModel):
    """
    UserUsage model representing user usage tracking.
    
    Inherits from BaseModel to get id, uuid, created_at, and updated_at fields.
    Contains usage-specific fields for tracking different types of consumption.
    """
    __tablename__ = "user_usage"

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    plan_id = Column(Integer, ForeignKey("plans.id"), nullable=False)
    sm_used = Column(Integer, nullable=False, default=0)
    upm_used = Column(Integer, nullable=False, default=0)
    images_used = Column(Integer, nullable=False, default=0)
    audio_used = Column(Integer, nullable=False, default=0)
    docs_used = Column(Integer, nullable=False, default=0)
    period_start = Column(Date, nullable=False)
    period_end = Column(Date, nullable=False)

    # Relationships
    user = relationship("User")
    plan = relationship("Plan")

    def __repr__(self):
        """
        String representation of the UserUsage instance.
        
        Returns:
            str: String representation with class name, id, user_id, and plan_id
        """
        return f"<UserUsage(id={self.id}, user_id={self.user_id}, plan_id={self.plan_id})>"

    def to_dict(self):
        """
        Convert UserUsage instance to dictionary representation.
        
        Returns both original and encoded UUID for internal use.
        
        Returns:
            dict: Dictionary containing usage fields with both original and encoded UUID
        """
        base_dict = super().to_dict()
        
        usage_dict = {
            "uuid": base_dict["uuid"],
            "encoded_uuid": base_dict["encoded_uuid"],
            "user_id": self.user_id,
            "plan_id": self.plan_id,
            "sm_used": self.sm_used,
            "upm_used": self.upm_used,
            "images_used": self.images_used,
            "audio_used": self.audio_used,
            "docs_used": self.docs_used,
            "period_start": self.period_start.isoformat() if self.period_start else None,
            "period_end": self.period_end.isoformat() if self.period_end else None,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return usage_dict 