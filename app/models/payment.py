from sqlalchemy import Column, Integer, ForeignKey, Numeric, String, Enum as SQLEnum, JSON
from sqlalchemy.orm import relationship
from app.models.base import BaseModel
import enum


class PaymentStatus(str, enum.Enum):
    """
    Enum for payment status.
    """
    PENDING = "pending"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    REFUNDED = "refunded"


class PaymentMethod(str, enum.Enum):
    """
    Enum for payment method.
    """
    CARD = "card"
    PAYPAL = "paypal"
    OTHER = "other"


class PaymentProvider(str, enum.Enum):
    """
    Enum for payment provider.
    """
    STRIPE = "Stripe"
    PAYPAL = "Paypal"


class Payment(BaseModel):
    """
    Payment model representing payment transactions.
    
    Inherits from BaseModel to get id, uuid, created_at, and updated_at fields.
    Contains payment-specific fields like amount, status, and provider information.
    """
    __tablename__ = "payments"

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    subscription_id = Column(Integer, ForeignKey("subscriptions.id"), nullable=True)
    user_payment_method_id = Column(Integer, ForeignKey("user_payment_methods.id"), nullable=True)
    amount = Column(Numeric(10, 2), nullable=False)
    currency = Column(String, default="USD", nullable=False)
    status = Column(SQLEnum(PaymentStatus), nullable=False, default=PaymentStatus.PENDING)
    payment_method = Column(SQLEnum(PaymentMethod), nullable=False)
    payment_provider_invoice_id = Column(String, nullable=True)
    discount_applied = Column(Numeric(10, 2), nullable=True)
    provider_type = Column(SQLEnum(PaymentProvider), nullable=False)
    provider_subscription_id = Column(String, nullable=True)
    provider_status = Column(String, nullable=True)
    response_payload = Column(JSON, nullable=True)

    user = relationship("User", back_populates="payments")
    subscription = relationship("Subscription", back_populates="payments")
    user_payment_method = relationship("UserPaymentMethod", back_populates="payments")

    def __repr__(self):
        """
        String representation of the Payment instance.
        
        Returns:
            str: String representation with class name, id, user_id, and amount
        """
        return f"<Payment(id={self.id}, user_id={self.user_id}, amount={self.amount}, status={self.status.value})>"

    def to_dict(self):
        """
        Convert Payment instance to dictionary representation.
        
        Returns both original and encoded UUID for internal use.
        
        Returns:
            dict: Dictionary containing payment fields with both original and encoded UUID
        """
        base_dict = super().to_dict()
        
        payment_dict = {
            "uuid": base_dict["uuid"],
            "encoded_uuid": base_dict["encoded_uuid"],
            "user_id": self.user_id,
            "subscription_id": self.subscription_id,
            "amount": float(self.amount) if self.amount else None,
            "currency": self.currency,
            "status": self.status.value if self.status else None,
            "payment_method": self.payment_method.value if self.payment_method else None,
            "payment_provider_invoice_id": self.payment_provider_invoice_id,
            "discount_applied": float(self.discount_applied) if self.discount_applied else None,
            "provider_type": self.provider_type.value if self.provider_type else None,
            "provider_subscription_id": self.provider_subscription_id,
            "provider_status": self.provider_status,
            "response_payload": self.response_payload,
            "user_payment_method_id": self.user_payment_method_id,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return payment_dict

