from sqlalchemy import Column, Integer, ForeignKey, String, Text, Enum as SQLEnum
from sqlalchemy.orm import relationship
from app.models.base import BaseModel
import enum


class InvoiceSubscriptionLogStatus(str, enum.Enum):
    """
    Enum for invoice subscription log status.
    """
    PENDING = "Pending"
    FAILED = "Failed"
    SUCCESS = "Success"


class InvoiceSubscriptionLog(BaseModel):
    """
    InvoiceSubscriptionLog model representing invoice generation logs.
    
    Inherits from BaseModel to get id, uuid, created_at, and updated_at fields.
    Contains invoice-specific fields like user_id, plan_id, subscription_id, payment_id,
    file_name, content, response, and status.
    """
    __tablename__ = "invoice_subscription_logs"

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    plan_id = Column(Integer, ForeignKey("subscription_plans.id"), nullable=True, index=True)
    subscription_id = Column(Integer, ForeignKey("subscriptions.id"), nullable=True, index=True)
    payment_id = Column(Integer, ForeignKey("payments.id"), nullable=True, index=True)
    file_name = Column(String, nullable=True)
    content = Column(Text, nullable=True)
    response = Column(Text, nullable=True)
    status = Column(SQLEnum(InvoiceSubscriptionLogStatus), nullable=False, default=InvoiceSubscriptionLogStatus.PENDING)

    user = relationship("User", foreign_keys=[user_id])
    plan = relationship("SubscriptionPlan", foreign_keys=[plan_id])
    subscription = relationship("Subscription", foreign_keys=[subscription_id])
    payment = relationship("Payment", foreign_keys=[payment_id])

    def __repr__(self):
        """
        String representation of the InvoiceSubscriptionLog instance.
        
        Returns:
            str: String representation with class name, id, user_id, subscription_id, and status
        """
        return f"<InvoiceSubscriptionLog(id={self.id}, user_id={self.user_id}, subscription_id={self.subscription_id}, status={self.status.value})>"

    def to_dict(self):
        """
        Convert InvoiceSubscriptionLog instance to dictionary representation.
        
        Returns both original and encoded UUID for internal use.
        
        Returns:
            dict: Dictionary containing invoice subscription log fields with both original and encoded UUID
        """
        base_dict = super().to_dict()
        
        invoice_subscription_log_dict = {
            "uuid": base_dict["uuid"],
            "encoded_uuid": base_dict["encoded_uuid"],
            "user_id": self.user_id,
            "plan_id": self.plan_id,
            "subscription_id": self.subscription_id,
            "payment_id": self.payment_id,
            "file_name": self.file_name,
            "content": self.content,
            "response": self.response,
            "status": self.status.value if self.status else None,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return invoice_subscription_log_dict












