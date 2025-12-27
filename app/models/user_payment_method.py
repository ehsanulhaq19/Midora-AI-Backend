from sqlalchemy import Column, Integer, ForeignKey, String, Enum as SQLEnum, JSON, DateTime
from sqlalchemy.orm import relationship
from app.models.base import BaseModel
import enum


class PaymentMethodType(str, enum.Enum):
    """
    Enum for payment method type.
    """
    CARD = "Card"


class UserPaymentMethod(BaseModel):
    """
    UserPaymentMethod model representing saved payment methods for users.
    
    Inherits from BaseModel to get id, uuid, created_at, and updated_at fields.
    Contains payment method-specific fields like type, card name, last 4 digits, and saved card information.
    """
    __tablename__ = "user_payment_methods"

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    type = Column(SQLEnum(PaymentMethodType), nullable=False, default=PaymentMethodType.CARD)
    card_name = Column(String, nullable=True)
    last_4_digits = Column(String(4), nullable=True)
    saved_card_info = Column(JSON, nullable=True)
    payment_method_id = Column(String, nullable=False)
    provider_type = Column(String, nullable=False)
    customer_id = Column(String, nullable=True)
    deleted_at = Column(DateTime(timezone=True), nullable=True)

    user = relationship("User", back_populates="user_payment_methods")
    payments = relationship("Payment", back_populates="user_payment_method")

    def __repr__(self):
        """
        String representation of the UserPaymentMethod instance.
        
        Returns:
            str: String representation with class name, id, user_id, and type
        """
        return f"<UserPaymentMethod(id={self.id}, user_id={self.user_id}, type={self.type.value})>"

    def to_dict(self):
        """
        Convert UserPaymentMethod instance to dictionary representation.
        
        Returns both original and encoded UUID for internal use.
        
        Returns:
            dict: Dictionary containing user payment method fields with both original and encoded UUID
        """
        base_dict = super().to_dict()
        
        user_payment_method_dict = {
            "uuid": base_dict["uuid"],
            "encoded_uuid": base_dict["encoded_uuid"],
            "user_id": self.user_id,
            "type": self.type.value if self.type else None,
            "card_name": self.card_name,
            "last_4_digits": self.last_4_digits,
            "saved_card_info": self.saved_card_info,
            "payment_method_id": self.payment_method_id,
            "provider_type": self.provider_type,
            "customer_id": self.customer_id,
            "deleted_at": self.deleted_at.isoformat() if self.deleted_at else None,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return user_payment_method_dict

