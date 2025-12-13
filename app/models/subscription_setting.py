from sqlalchemy import Column, Integer, ForeignKey, Numeric, DateTime
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class SubscriptionSetting(BaseModel):
    """
    Subscription Setting model for managing credit limits per subscription plan.
    
    Inherits from BaseModel to get id, uuid, created_at, and updated_at fields.
    Contains subscription plan-specific credit limit settings.
    """
    __tablename__ = "subscription_settings"

    subscription_plan_id = Column(Integer, ForeignKey("subscription_plans.id"), nullable=False)
    credits_limit_cost = Column(Numeric(10, 2), nullable=False)
    deleted_at = Column(DateTime(timezone=True), nullable=True, default=None)

    plan = relationship("SubscriptionPlan", back_populates="subscription_settings")

    def __repr__(self):
        """
        String representation of the SubscriptionSetting instance.
        
        Returns:
            str: String representation with class name, id, and plan_id
        """
        return f"<SubscriptionSetting(id={self.id}, subscription_plan_id={self.subscription_plan_id}, credits_limit_cost={self.credits_limit_cost})>"

    def to_dict(self):
        """
        Convert SubscriptionSetting instance to dictionary representation.
        
        Returns both original and encoded UUID for internal use.
        
        Returns:
            dict: Dictionary containing subscription setting fields with both original and encoded UUID
        """
        base_dict = super().to_dict()
        
        subscription_setting_dict = {
            "uuid": base_dict["uuid"],
            "encoded_uuid": base_dict["encoded_uuid"],
            "subscription_plan_id": self.subscription_plan_id,
            "credits_limit_cost": float(self.credits_limit_cost) if self.credits_limit_cost else 0.0,
            "deleted_at": self.deleted_at.isoformat() if self.deleted_at else None,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return subscription_setting_dict

