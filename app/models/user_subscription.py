from sqlalchemy import Column, Integer, ForeignKey, Boolean, Date, JSON
from sqlalchemy.orm import relationship
from app.models.base import BaseModel

class UserSubscription(BaseModel):
    """
    UserSubscription model representing user subscription relationships.
    
    Inherits from BaseModel to get id, uuid, created_at, and updated_at fields.
    Contains subscription-specific fields like start/end dates and custom configuration.
    """
    __tablename__ = "user_subscriptions"

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    plan_id = Column(Integer, ForeignKey("plans.id"), nullable=False)
    custom_config = Column(JSON, nullable=True)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)

    # Relationships
    user = relationship("User")
    plan = relationship("Plan", back_populates="user_subscriptions")

    def __repr__(self):
        """
        String representation of the UserSubscription instance.
        
        Returns:
            str: String representation with class name, id, user_id, and plan_id
        """
        return f"<UserSubscription(id={self.id}, user_id={self.user_id}, plan_id={self.plan_id})>"

    def to_dict(self):
        """
        Convert UserSubscription instance to dictionary representation.
        
        Returns both original and encoded UUID for internal use.
        
        Returns:
            dict: Dictionary containing subscription fields with both original and encoded UUID
        """
        base_dict = super().to_dict()
        
        subscription_dict = {
            "uuid": base_dict["uuid"],
            "encoded_uuid": base_dict["encoded_uuid"],
            "user_id": self.user_id,
            "plan_id": self.plan_id,
            "custom_config": self.custom_config,
            "start_date": self.start_date.isoformat() if self.start_date else None,
            "end_date": self.end_date.isoformat() if self.end_date else None,
            "is_active": self.is_active,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return subscription_dict 