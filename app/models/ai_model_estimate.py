from sqlalchemy import Column, Integer, ForeignKey, Numeric
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class AiModelEstimate(BaseModel):
    """
    AI Model Estimate model representing model usage estimates per subscription plan.
    
    Inherits from BaseModel to get id, uuid, created_at, and updated_at fields.
    Contains estimate-specific fields linking AI models to subscription plans with credit estimates.
    """
    __tablename__ = "ai_model_estimates"

    ai_model_id = Column(Integer, ForeignKey("ai_models.id"), nullable=False)
    credits_per_million = Column(Numeric(10, 2), nullable=False)
    plan_id = Column(Integer, ForeignKey("subscription_plans.id"), nullable=False)

    ai_model = relationship("AiModel", back_populates="ai_model_estimates")
    plan = relationship("SubscriptionPlan", back_populates="ai_model_estimates")

    def __repr__(self):
        """
        String representation of the AiModelEstimate instance.
        
        Returns:
            str: String representation with class name, id, ai_model_id, and plan_id
        """
        return f"<AiModelEstimate(id={self.id}, ai_model_id={self.ai_model_id}, plan_id={self.plan_id})>"

    def to_dict(self):
        """
        Convert AiModelEstimate instance to dictionary representation.
        
        Returns both original and encoded UUID for internal use.
        
        Returns:
            dict: Dictionary containing estimate fields with both original and encoded UUID
        """
        base_dict = super().to_dict()
        
        estimate_dict = {
            "uuid": base_dict["uuid"],
            "encoded_uuid": base_dict["encoded_uuid"],
            "ai_model_id": self.ai_model_id,
            "credits_per_million": float(self.credits_per_million) if self.credits_per_million else None,
            "plan_id": self.plan_id,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return estimate_dict

