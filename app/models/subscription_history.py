from sqlalchemy import Column, Integer, ForeignKey, Numeric, Enum as SQLEnum
from sqlalchemy.orm import relationship
from app.models.base import BaseModel
from app.models.subscription import BillingCycle
import enum


class SubscriptionAction(str, enum.Enum):
    """
    Enum for subscription history actions.
    """
    CREATED = "created"
    UPGRADED = "upgraded"
    DOWNGRADED = "downgraded"
    CANCELED = "canceled"
    RENEWED = "renewed"


class SubscriptionHistory(BaseModel):
    """
    Subscription History model representing subscription change history.
    
    Inherits from BaseModel to get id, uuid, created_at, and updated_at fields.
    Contains history-specific fields tracking subscription changes over time.
    """
    __tablename__ = "subscription_history"

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    subscription_id = Column(Integer, ForeignKey("subscriptions.id"), nullable=False)
    plan_id = Column(Integer, ForeignKey("subscription_plans.id"), nullable=False)
    action = Column(SQLEnum(SubscriptionAction), nullable=False)
    old_plan_id = Column(Integer, ForeignKey("subscription_plans.id"), nullable=True)
    billing_cycle = Column(SQLEnum(BillingCycle), nullable=False)
    amount_paid = Column(Numeric(10, 2), nullable=True)

    user = relationship("User", back_populates="subscription_history")
    subscription = relationship("Subscription", back_populates="subscription_history")
    plan = relationship("SubscriptionPlan", foreign_keys=[plan_id], back_populates="subscription_history")
    old_plan = relationship("SubscriptionPlan", foreign_keys=[old_plan_id])

    def __repr__(self):
        """
        String representation of the SubscriptionHistory instance.
        
        Returns:
            str: String representation with class name, id, user_id, and action
        """
        return f"<SubscriptionHistory(id={self.id}, user_id={self.user_id}, action={self.action.value})>"

    def to_dict(self):
        """
        Convert SubscriptionHistory instance to dictionary representation.
        
        Returns both original and encoded UUID for internal use.
        
        Returns:
            dict: Dictionary containing history fields with both original and encoded UUID
        """
        base_dict = super().to_dict()
        
        history_dict = {
            "uuid": base_dict["uuid"],
            "encoded_uuid": base_dict["encoded_uuid"],
            "user_id": self.user_id,
            "subscription_id": self.subscription_id,
            "plan_id": self.plan_id,
            "action": self.action.value if self.action else None,
            "old_plan_id": self.old_plan_id,
            "billing_cycle": self.billing_cycle.value if self.billing_cycle else None,
            "amount_paid": float(self.amount_paid) if self.amount_paid else None,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return history_dict

