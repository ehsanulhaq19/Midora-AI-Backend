from sqlalchemy.orm import Session
from app.models.custom_plan_pricing import CustomPlanPricing
from app.schemas.custom_plan_pricing import CustomPlanPricingCreate, CustomPlanPricingUpdate
from typing import Optional, List
from app.services.uuid_service import uuid_service

class CustomPlanPricingRepository:
    """
    Repository class for custom plan pricing-related database operations.
    
    This repository handles all database interactions for custom plan pricing management,
    including CRUD operations and pricing-specific queries.
    """
    
    def __init__(self, db: Session):
        """
        Initialize CustomPlanPricingRepository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def create_custom_plan_pricing(self, pricing_data: CustomPlanPricingCreate) -> CustomPlanPricing:
        """
        Create new custom plan pricing.
        
        Args:
            pricing_data: Custom plan pricing creation data
            
        Returns:
            CustomPlanPricing: Created custom plan pricing object
        """
        pricing = CustomPlanPricing(
            price_per_sm=pricing_data.price_per_sm,
            price_per_upm=pricing_data.price_per_upm,
            price_per_image=pricing_data.price_per_image,
            price_per_audio=pricing_data.price_per_audio,
            price_per_doc=pricing_data.price_per_doc,
            min_monthly_fee=pricing_data.min_monthly_fee
        )
        self.db.add(pricing)
        self.db.commit()
        self.db.refresh(pricing)
        return pricing

    def get_pricing_by_id(self, pricing_id: int) -> Optional[CustomPlanPricing]:
        """
        Get custom plan pricing by ID.
        
        Args:
            pricing_id: Pricing ID
            
        Returns:
            Optional[CustomPlanPricing]: Custom plan pricing object if found, None otherwise
        """
        return self.db.query(CustomPlanPricing).filter(CustomPlanPricing.id == pricing_id).first()

    def get_pricing_by_uuid(self, encoded_uuid: str) -> Optional[CustomPlanPricing]:
        """
        Get custom plan pricing by encoded UUID.
        
        Args:
            encoded_uuid: Encoded UUID string
            
        Returns:
            Optional[CustomPlanPricing]: Custom plan pricing object if found, None otherwise
        """
        try:
            decoded_uuid = uuid_service.decode_uuid(encoded_uuid)
            return self.db.query(CustomPlanPricing).filter(CustomPlanPricing.uuid == decoded_uuid).first()
        except ValueError:
            return None

    def get_latest_pricing(self) -> Optional[CustomPlanPricing]:
        """
        Get the latest custom plan pricing (most recent).
        
        Returns:
            Optional[CustomPlanPricing]: Latest custom plan pricing object if found, None otherwise
        """
        return self.db.query(CustomPlanPricing).order_by(CustomPlanPricing.created_at.desc()).first()

    def get_all_pricing(self, skip: int = 0, limit: int = 100) -> List[CustomPlanPricing]:
        """
        Get all custom plan pricing with pagination.
        
        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            List[CustomPlanPricing]: List of custom plan pricing objects
        """
        return self.db.query(CustomPlanPricing).offset(skip).limit(limit).all()

    def update_custom_plan_pricing(self, pricing_id: int, pricing_data: CustomPlanPricingUpdate) -> Optional[CustomPlanPricing]:
        """
        Update existing custom plan pricing.
        
        Args:
            pricing_id: Pricing ID to update
            pricing_data: Custom plan pricing update data
            
        Returns:
            Optional[CustomPlanPricing]: Updated custom plan pricing object if found, None otherwise
        """
        pricing = self.get_pricing_by_id(pricing_id)
        if not pricing:
            return None
        
        update_data = pricing_data.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(pricing, field, value)
        
        self.db.commit()
        self.db.refresh(pricing)
        return pricing

    def delete_custom_plan_pricing(self, pricing_id: int) -> bool:
        """
        Delete custom plan pricing.
        
        Args:
            pricing_id: Pricing ID to delete
            
        Returns:
            bool: True if deleted successfully, False otherwise
        """
        pricing = self.get_pricing_by_id(pricing_id)
        if not pricing:
            return False
        
        self.db.delete(pricing)
        self.db.commit()
        return True 