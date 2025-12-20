from sqlalchemy import Column, Integer, ForeignKey
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class InvoiceSubscription(BaseModel):
    """
    InvoiceSubscription model representing the relationship between invoices and subscriptions.
    
    Inherits from BaseModel to get id, uuid, created_at, and updated_at fields.
    Contains foreign keys to invoice, subscription, and user.
    """
    __tablename__ = "invoice_subscriptions"

    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False)
    subscription_id = Column(Integer, ForeignKey("subscriptions.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    invoice = relationship("Invoice", back_populates="invoice_subscriptions")
    subscription = relationship("Subscription", back_populates="invoice_subscriptions")
    user = relationship("User", back_populates="invoice_subscriptions")

    def __repr__(self):
        """
        String representation of the InvoiceSubscription instance.
        
        Returns:
            str: String representation with class name, id, invoice_id, subscription_id, and user_id
        """
        return f"<InvoiceSubscription(id={self.id}, invoice_id={self.invoice_id}, subscription_id={self.subscription_id}, user_id={self.user_id})>"

    def to_dict(self):
        """
        Convert InvoiceSubscription instance to dictionary representation.
        
        Returns both original and encoded UUID for internal use.
        
        Returns:
            dict: Dictionary containing invoice subscription fields with both original and encoded UUID
        """
        base_dict = super().to_dict()
        
        invoice_subscription_dict = {
            "uuid": base_dict["uuid"],
            "encoded_uuid": base_dict["encoded_uuid"],
            "invoice_id": self.invoice_id,
            "subscription_id": self.subscription_id,
            "user_id": self.user_id,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return invoice_subscription_dict

