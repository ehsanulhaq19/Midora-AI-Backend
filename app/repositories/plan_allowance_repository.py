from sqlalchemy.orm import Session
from app.models.plan_allowance import PlanAllowance
from app.schemas.plan_allowance import PlanAllowanceCreate, PlanAllowanceUpdate
from typing import Optional, List
from app.services.uuid_service import uuid_service

class PlanAllowanceRepository:
    """
    Repository class for plan allowance-related database operations.
    
    This repository handles all database interactions for plan allowance management,
    including CRUD operations and allowance-specific queries.
    """
    
    def __init__(self, db: Session):
        """
        Initialize PlanAllowanceRepository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def create_plan_allowance(self, allowance_data: PlanAllowanceCreate) -> PlanAllowance:
        """
        Create a new plan allowance.
        
        Args:
            allowance_data: Plan allowance creation data
            
        Returns:
            PlanAllowance: Created plan allowance object
        """
        allowance = PlanAllowance(
            plan_id=allowance_data.plan_id,
            standard_messages=allowance_data.standard_messages,
            upm_messages=allowance_data.upm_messages,
            images=allowance_data.images,
            audio_minutes=allowance_data.audio_minutes,
            doc_pages=allowance_data.doc_pages
        )
        self.db.add(allowance)
        self.db.commit()
        self.db.refresh(allowance)
        return allowance

    def get_allowance_by_id(self, allowance_id: int) -> Optional[PlanAllowance]:
        """
        Get plan allowance by ID.
        
        Args:
            allowance_id: Allowance ID
            
        Returns:
            Optional[PlanAllowance]: Plan allowance object if found, None otherwise
        """
        return self.db.query(PlanAllowance).filter(PlanAllowance.id == allowance_id).first()

    def get_allowance_by_uuid(self, encoded_uuid: str) -> Optional[PlanAllowance]:
        """
        Get plan allowance by encoded UUID.
        
        Args:
            encoded_uuid: Encoded UUID string
            
        Returns:
            Optional[PlanAllowance]: Plan allowance object if found, None otherwise
        """
        try:
            decoded_uuid = uuid_service.decode_uuid(encoded_uuid)
            return self.db.query(PlanAllowance).filter(PlanAllowance.uuid == decoded_uuid).first()
        except ValueError:
            return None

    def get_allowance_by_plan_id(self, plan_id: int) -> Optional[PlanAllowance]:
        """
        Get plan allowance by plan ID.
        
        Args:
            plan_id: Plan ID
            
        Returns:
            Optional[PlanAllowance]: Plan allowance object if found, None otherwise
        """
        return self.db.query(PlanAllowance).filter(PlanAllowance.plan_id == plan_id).first()

    def get_all_allowances(self, skip: int = 0, limit: int = 100) -> List[PlanAllowance]:
        """
        Get all plan allowances with pagination.
        
        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            List[PlanAllowance]: List of plan allowance objects
        """
        return self.db.query(PlanAllowance).offset(skip).limit(limit).all()

    def update_plan_allowance(self, allowance_id: int, allowance_data: PlanAllowanceUpdate) -> Optional[PlanAllowance]:
        """
        Update an existing plan allowance.
        
        Args:
            allowance_id: Allowance ID to update
            allowance_data: Plan allowance update data
            
        Returns:
            Optional[PlanAllowance]: Updated plan allowance object if found, None otherwise
        """
        allowance = self.get_allowance_by_id(allowance_id)
        if not allowance:
            return None
        
        update_data = allowance_data.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(allowance, field, value)
        
        self.db.commit()
        self.db.refresh(allowance)
        return allowance

    def delete_plan_allowance(self, allowance_id: int) -> bool:
        """
        Delete a plan allowance.
        
        Args:
            allowance_id: Allowance ID to delete
            
        Returns:
            bool: True if deleted successfully, False otherwise
        """
        allowance = self.get_allowance_by_id(allowance_id)
        if not allowance:
            return False
        
        self.db.delete(allowance)
        self.db.commit()
        return True

    def allowance_exists_for_plan(self, plan_id: int) -> bool:
        """
        Check if an allowance exists for the given plan.
        
        Args:
            plan_id: Plan ID to check
            
        Returns:
            bool: True if allowance exists, False otherwise
        """
        return self.db.query(PlanAllowance).filter(PlanAllowance.plan_id == plan_id).first() is not None 