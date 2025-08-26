from sqlalchemy import Column, Integer, ForeignKey
from sqlalchemy.orm import relationship
from app.models.base import BaseModel

class PlanAllowance(BaseModel):
    """
    PlanAllowance model representing allowances for each subscription plan.
    
    Inherits from BaseModel to get id, uuid, created_at, and updated_at fields.
    Contains allowance-specific fields for different types of usage limits.
    """
    __tablename__ = "plan_allowances"

    plan_id = Column(Integer, ForeignKey("plans.id"), nullable=False)
    standard_messages = Column(Integer, nullable=False, default=0)
    upm_messages = Column(Integer, nullable=False, default=0)
    images = Column(Integer, nullable=False, default=0)
    audio_minutes = Column(Integer, nullable=False, default=0)
    doc_pages = Column(Integer, nullable=False, default=0)

    # Relationships
    plan = relationship("Plan", back_populates="allowances")

    def __repr__(self):
        """
        String representation of the PlanAllowance instance.
        
        Returns:
            str: String representation with class name, id, and plan_id
        """
        return f"<PlanAllowance(id={self.id}, plan_id={self.plan_id})>"

    def to_dict(self):
        """
        Convert PlanAllowance instance to dictionary representation.
        
        Returns both original and encoded UUID for internal use.
        
        Returns:
            dict: Dictionary containing allowance fields with both original and encoded UUID
        """
        base_dict = super().to_dict()
        
        allowance_dict = {
            "uuid": base_dict["uuid"],
            "encoded_uuid": base_dict["encoded_uuid"],
            "plan_id": self.plan_id,
            "standard_messages": self.standard_messages,
            "upm_messages": self.upm_messages,
            "images": self.images,
            "audio_minutes": self.audio_minutes,
            "doc_pages": self.doc_pages,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return allowance_dict 