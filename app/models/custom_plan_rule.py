from sqlalchemy import Column, Numeric, ForeignKey, Integer
from sqlalchemy.orm import relationship
from app.models.base import BaseModel

class CustomPlanRule(BaseModel):
    """
    CustomPlanRule model representing rules for custom plan abuse prevention.
    
    Inherits from BaseModel to get id, uuid, created_at, and updated_at fields.
    Contains rules for suggesting upgrades based on custom plan spending.
    """
    __tablename__ = "custom_plan_rules"

    min_price = Column(Numeric(6, 2), nullable=False)
    max_price = Column(Numeric(6, 2), nullable=False)
    suggested_plan_id = Column(Integer, ForeignKey("plans.id"), nullable=False)

    # Relationships
    suggested_plan = relationship("Plan")

    def __repr__(self):
        """
        String representation of the CustomPlanRule instance.
        
        Returns:
            str: String representation with class name, id, and price range
        """
        return f"<CustomPlanRule(id={self.id}, min_price={self.min_price}, max_price={self.max_price})>"

    def to_dict(self):
        """
        Convert CustomPlanRule instance to dictionary representation.
        
        Returns both original and encoded UUID for internal use.
        
        Returns:
            dict: Dictionary containing rule fields with both original and encoded UUID
        """
        base_dict = super().to_dict()
        
        rule_dict = {
            "uuid": base_dict["uuid"],
            "encoded_uuid": base_dict["encoded_uuid"],
            "min_price": float(self.min_price) if self.min_price else None,
            "max_price": float(self.max_price) if self.max_price else None,
            "suggested_plan_id": self.suggested_plan_id,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return rule_dict 