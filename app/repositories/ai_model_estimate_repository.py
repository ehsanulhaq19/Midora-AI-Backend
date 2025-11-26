from sqlalchemy.orm import Session, joinedload
from app.models.ai_model_estimate import AiModelEstimate
from app.schemas.ai_model_estimate import AiModelEstimateCreate, AiModelEstimateUpdate
from typing import Optional, List


class AiModelEstimateRepository:
    """
    Repository class for AI model estimate-related database operations.
    
    This repository handles all database interactions for AI model estimate management,
    including CRUD operations and estimate-related queries.
    """
    
    def __init__(self, db: Session):
        """
        Initialize AiModelEstimateRepository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def get_estimate_by_id(self, estimate_id: int) -> Optional[AiModelEstimate]:
        """
        Get AI model estimate by internal ID.
        
        Args:
            estimate_id: Estimate's internal ID
            
        Returns:
            Optional[AiModelEstimate]: Estimate object if found, None otherwise
        """
        return self.db.query(AiModelEstimate).options(
            joinedload(AiModelEstimate.ai_model)
        ).filter(AiModelEstimate.id == estimate_id).first()

    def get_estimate_by_uuid(self, uuid: str) -> Optional[AiModelEstimate]:
        """
        Get AI model estimate by UUID.
        
        Args:
            uuid: Estimate's UUID
            
        Returns:
            Optional[AiModelEstimate]: Estimate object if found, None otherwise
        """
        return self.db.query(AiModelEstimate).options(
            joinedload(AiModelEstimate.ai_model)
        ).filter(AiModelEstimate.uuid == uuid).first()

    def get_estimates_by_plan_id(self, plan_id: int) -> List[AiModelEstimate]:
        """
        Get all AI model estimates for a specific subscription plan.
        
        Args:
            plan_id: Plan's internal ID
            
        Returns:
            List[AiModelEstimate]: List of estimate objects for the plan
        """
        return self.db.query(AiModelEstimate).options(
            joinedload(AiModelEstimate.ai_model)
        ).filter(AiModelEstimate.plan_id == plan_id).all()

    def get_estimates_by_plan_uuid(self, plan_uuid: str) -> List[AiModelEstimate]:
        """
        Get all AI model estimates for a specific subscription plan by plan UUID.
        
        Args:
            plan_uuid: Plan's UUID
            
        Returns:
            List[AiModelEstimate]: List of estimate objects for the plan
        """
        from app.models.subscription_plan import SubscriptionPlan
        return self.db.query(AiModelEstimate).options(
            joinedload(AiModelEstimate.ai_model)
        ).join(SubscriptionPlan).filter(SubscriptionPlan.uuid == plan_uuid).all()

    def get_estimates_by_ai_model_id(self, ai_model_id: int) -> List[AiModelEstimate]:
        """
        Get all AI model estimates for a specific AI model.
        
        Args:
            ai_model_id: AI model's internal ID
            
        Returns:
            List[AiModelEstimate]: List of estimate objects for the AI model
        """
        return self.db.query(AiModelEstimate).options(
            joinedload(AiModelEstimate.ai_model)
        ).filter(AiModelEstimate.ai_model_id == ai_model_id).all()

    def get_estimate_by_plan_and_model(self, plan_id: int, ai_model_id: int) -> Optional[AiModelEstimate]:
        """
        Get AI model estimate for a specific plan and model combination.
        
        Args:
            plan_id: Plan's internal ID
            ai_model_id: AI model's internal ID
            
        Returns:
            Optional[AiModelEstimate]: Estimate object if found, None otherwise
        """
        return self.db.query(AiModelEstimate).options(
            joinedload(AiModelEstimate.ai_model)
        ).filter(
            AiModelEstimate.plan_id == plan_id,
            AiModelEstimate.ai_model_id == ai_model_id
        ).first()

    def create_estimate(self, estimate_data: AiModelEstimateCreate) -> AiModelEstimate:
        """
        Create a new AI model estimate.
        
        Args:
            estimate_data: Estimate creation data
            
        Returns:
            AiModelEstimate: Created estimate object
        """
        db_estimate = AiModelEstimate(
            ai_model_id=estimate_data.ai_model_id,
            credits_per_million=estimate_data.credits_per_million,
            plan_id=estimate_data.plan_id
        )
        self.db.add(db_estimate)
        self.db.commit()
        self.db.refresh(db_estimate)
        return db_estimate

    def update_estimate(self, estimate_id: int, update_data: AiModelEstimateUpdate) -> Optional[AiModelEstimate]:
        """
        Update AI model estimate with provided data.
        
        Args:
            estimate_id: Estimate's internal ID
            update_data: Dictionary containing fields to update
            
        Returns:
            Optional[AiModelEstimate]: Updated estimate object if successful, None otherwise
        """
        estimate = self.get_estimate_by_id(estimate_id)
        if estimate:
            update_dict = update_data.dict(exclude_unset=True)
            for field, value in update_dict.items():
                if hasattr(estimate, field):
                    setattr(estimate, field, value)
            self.db.commit()
            self.db.refresh(estimate)
            return estimate
        return None

    def delete_estimate(self, estimate_id: int) -> bool:
        """
        Delete AI model estimate by ID.
        
        Args:
            estimate_id: Estimate's internal ID
            
        Returns:
            bool: True if deletion successful, False otherwise
        """
        estimate = self.get_estimate_by_id(estimate_id)
        if estimate:
            self.db.delete(estimate)
            self.db.commit()
            return True
        return False

    def delete_estimates_by_plan_id(self, plan_id: int) -> int:
        """
        Delete all AI model estimates for a specific plan.
        
        Args:
            plan_id: Plan's internal ID
            
        Returns:
            int: Number of deleted estimates
        """
        deleted_count = self.db.query(AiModelEstimate).filter(
            AiModelEstimate.plan_id == plan_id
        ).delete()
        self.db.commit()
        return deleted_count

