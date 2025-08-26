from sqlalchemy import Column, Numeric
from app.models.base import BaseModel

class CustomPlanPricing(BaseModel):
    """
    CustomPlanPricing model representing per-unit pricing for custom plans.
    
    Inherits from BaseModel to get id, uuid, created_at, and updated_at fields.
    Contains pricing information for different types of usage in custom plans.
    """
    __tablename__ = "custom_plan_pricing"

    price_per_sm = Column(Numeric(6, 4), nullable=False, default=0.005)
    price_per_upm = Column(Numeric(6, 4), nullable=False, default=0.05)
    price_per_image = Column(Numeric(6, 4), nullable=False, default=0.02)
    price_per_audio = Column(Numeric(6, 4), nullable=False, default=0.01)
    price_per_doc = Column(Numeric(6, 4), nullable=False, default=0.002)
    min_monthly_fee = Column(Numeric(6, 2), nullable=False, default=15.00)

    def __repr__(self):
        """
        String representation of the CustomPlanPricing instance.
        
        Returns:
            str: String representation with class name and id
        """
        return f"<CustomPlanPricing(id={self.id})>"

    def to_dict(self):
        """
        Convert CustomPlanPricing instance to dictionary representation.
        
        Returns both original and encoded UUID for internal use.
        
        Returns:
            dict: Dictionary containing pricing fields with both original and encoded UUID
        """
        base_dict = super().to_dict()
        
        pricing_dict = {
            "uuid": base_dict["uuid"],
            "encoded_uuid": base_dict["encoded_uuid"],
            "price_per_sm": float(self.price_per_sm) if self.price_per_sm else None,
            "price_per_upm": float(self.price_per_upm) if self.price_per_upm else None,
            "price_per_image": float(self.price_per_image) if self.price_per_image else None,
            "price_per_audio": float(self.price_per_audio) if self.price_per_audio else None,
            "price_per_doc": float(self.price_per_doc) if self.price_per_doc else None,
            "min_monthly_fee": float(self.min_monthly_fee) if self.min_monthly_fee else None,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return pricing_dict 