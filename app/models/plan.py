from sqlalchemy import Column, String, Numeric, Boolean, DateTime
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.models.base import BaseModel

class Plan(BaseModel):
    """
    Plan model representing subscription plans.
    
    Inherits from BaseModel to get id, uuid, created_at, and updated_at fields.
    Contains plan-specific fields like name, pricing, and custom plan flag.
    """
    __tablename__ = "plans"

    name = Column(String, unique=True, index=True, nullable=False)
    price_monthly = Column(Numeric(10, 2), nullable=False)
    price_yearly = Column(Numeric(10, 2), nullable=True)
    is_custom = Column(Boolean, default=False, nullable=False)

    # Relationships
    allowances = relationship("PlanAllowance", back_populates="plan", cascade="all, delete-orphan")
    user_subscriptions = relationship("UserSubscription", back_populates="plan")

    def __repr__(self):
        """
        String representation of the Plan instance.
        
        Returns:
            str: String representation with class name, id, and name
        """
        return f"<Plan(id={self.id}, name={self.name}, price_monthly={self.price_monthly})>"

    def to_dict(self):
        """
        Convert Plan instance to dictionary representation.
        
        Returns both original and encoded UUID for internal use.
        
        Returns:
            dict: Dictionary containing plan fields with both original and encoded UUID
        """
        base_dict = super().to_dict()
        
        plan_dict = {
            "uuid": base_dict["uuid"],
            "encoded_uuid": base_dict["encoded_uuid"],
            "name": self.name,
            "price_monthly": float(self.price_monthly) if self.price_monthly else None,
            "price_yearly": float(self.price_yearly) if self.price_yearly else None,
            "is_custom": self.is_custom,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return plan_dict 