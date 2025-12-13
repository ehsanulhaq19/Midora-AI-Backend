from sqlalchemy import Column, String, Numeric, Integer, Boolean, Enum as SQLEnum
from sqlalchemy.orm import relationship
from app.models.base import BaseModel
import enum


class ApiAccessType(str, enum.Enum):
    """
    Enum for API access types.
    """
    NONE = "none"
    LIMITED = "limited"
    FULL = "full"
    UNLIMITED = "unlimited"


class SubscriptionPlan(BaseModel):
    """
    Subscription Plan model representing different subscription tiers.
    
    Inherits from BaseModel to get id, uuid, created_at, and updated_at fields.
    Contains plan-specific fields like pricing, credits, storage, and features.
    """
    __tablename__ = "subscription_plans"

    name = Column(String, nullable=False)
    slug = Column(String, unique=True, index=True, nullable=False)
    monthly_price = Column(Numeric(10, 2), nullable=False)
    annual_price = Column(Numeric(10, 2), nullable=False)
    credits_per_month = Column(Integer, nullable=False)
    file_storage_gb = Column(Numeric(10, 2), nullable=False)
    vector_storage_entries = Column(Integer, nullable=False)
    message_history_days = Column(Integer, nullable=True)
    priority_support = Column(Boolean, default=False, nullable=False)
    api_access = Column(SQLEnum(ApiAccessType), nullable=False, default=ApiAccessType.NONE)
    team_user_limit = Column(Integer, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)

    subscriptions = relationship("Subscription", back_populates="plan")
    ai_model_estimates = relationship("AiModelEstimate", back_populates="plan")
    subscription_history = relationship("SubscriptionHistory", foreign_keys="[SubscriptionHistory.plan_id]", back_populates="plan")
    subscription_settings = relationship("SubscriptionSetting", back_populates="plan")

    def __repr__(self):
        """
        String representation of the SubscriptionPlan instance.
        
        Returns:
            str: String representation with class name, id, and name
        """
        return f"<SubscriptionPlan(id={self.id}, name={self.name}, slug={self.slug})>"

    def to_dict(self):
        """
        Convert SubscriptionPlan instance to dictionary representation.
        
        Returns both original and encoded UUID for internal use.
        
        Returns:
            dict: Dictionary containing plan fields with both original and encoded UUID
        """
        base_dict = super().to_dict()
        
        def safe_float(value):
            """Safely convert value to float, defaulting to 0.0 if None or invalid."""
            if value is None:
                return 0.0
            try:
                return float(value)
            except (ValueError, TypeError):
                return 0.0
        
        def safe_int(value):
            """Safely convert value to int, defaulting to 0 if None or invalid."""
            if value is None:
                return 0
            try:
                return int(value)
            except (ValueError, TypeError):
                return 0
        
        plan_dict = {
            "uuid": base_dict["uuid"],
            "encoded_uuid": base_dict["encoded_uuid"],
            "name": self.name,
            "slug": self.slug,
            "monthly_price": safe_float(self.monthly_price),
            "annual_price": safe_float(self.annual_price),
            "credits_per_month": safe_int(self.credits_per_month),
            "file_storage_gb": safe_float(self.file_storage_gb),
            "vector_storage_entries": safe_int(self.vector_storage_entries),
            "message_history_days": self.message_history_days,
            "priority_support": bool(self.priority_support) if self.priority_support is not None else False,
            "api_access": self.api_access.value if self.api_access else "none",
            "team_user_limit": self.team_user_limit,
            "is_active": bool(self.is_active) if self.is_active is not None else True,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return plan_dict

