from sqlalchemy import Column, Integer, ForeignKey, Boolean, String, DateTime, Enum as SQLEnum
from sqlalchemy.orm import relationship
from app.models.base import BaseModel
import enum


class SubscriptionStatus(str, enum.Enum):
    """
    Enum for subscription status.
    Uses uppercase values to match database enum type.
    """
    ACTIVE = "ACTIVE"
    CANCELED = "CANCELED"
    PAST_DUE = "PAST_DUE"
    TRIALING = "TRIALING"
    PAUSED = "PAUSED"
    PENDING = "PENDING"
    FAILURE = "FAILURE"
    FUTURE_COMPLETE = "FUTURE_COMPLETE"


class BillingCycle(str, enum.Enum):
    """
    Enum for billing cycle.
    Uses uppercase values to match database enum type.
    """
    MONTHLY = "MONTHLY"
    ANNUAL = "ANNUAL"


class Subscription(BaseModel):
    """
    Subscription model representing user subscriptions.
    
    Inherits from BaseModel to get id, uuid, created_at, and updated_at fields.
    Contains subscription-specific fields like status, billing cycle, and payment provider info.
    """
    __tablename__ = "subscriptions"

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    plan_id = Column(Integer, ForeignKey("subscription_plans.id"), nullable=False)
    status = Column(SQLEnum(SubscriptionStatus), nullable=False, default=SubscriptionStatus.ACTIVE)
    billing_cycle = Column(SQLEnum(BillingCycle), nullable=False)
    current_period_start = Column(DateTime(timezone=True), nullable=False)
    current_period_end = Column(DateTime(timezone=True), nullable=False)
    cancel_at_period_end = Column(Boolean, default=False, nullable=False)
    canceled_at = Column(DateTime(timezone=True), nullable=True)
    stripe_subscription_id = Column(String, unique=True, index=True, nullable=True)
    stripe_customer_id = Column(String, nullable=True)

    user = relationship("User", back_populates="subscriptions")
    plan = relationship("SubscriptionPlan", back_populates="subscriptions")
    payments = relationship("Payment", back_populates="subscription")
    subscription_history = relationship("SubscriptionHistory", back_populates="subscription")
    user_credits = relationship("UserCredits", back_populates="subscription")
    query_usages = relationship("QueryUsage", back_populates="subscription")
    invoice_subscriptions = relationship("InvoiceSubscription", back_populates="subscription")

    def __repr__(self):
        """
        String representation of the Subscription instance.
        
        Returns:
            str: String representation with class name, id, user_id, and plan_id
        """
        return f"<Subscription(id={self.id}, user_id={self.user_id}, plan_id={self.plan_id}, status={self.status.value})>"

    def to_dict(self):
        """
        Convert Subscription instance to dictionary representation.
        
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
            "status": self.status.value if self.status else None,
            "billing_cycle": self.billing_cycle.value if self.billing_cycle else None,
            "current_period_start": self.current_period_start.isoformat() if self.current_period_start else None,
            "current_period_end": self.current_period_end.isoformat() if self.current_period_end else None,
            "cancel_at_period_end": self.cancel_at_period_end,
            "canceled_at": self.canceled_at.isoformat() if self.canceled_at else None,
            "stripe_subscription_id": self.stripe_subscription_id,
            "stripe_customer_id": self.stripe_customer_id,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return subscription_dict

