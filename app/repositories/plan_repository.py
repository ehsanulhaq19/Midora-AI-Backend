from sqlalchemy.orm import Session
from sqlalchemy import and_
from app.models.plan import Plan
from app.schemas.plan import PlanCreate, PlanUpdate
from typing import Optional, List
from app.services.uuid_service import uuid_service

class PlanRepository:
    """
    Repository class for plan-related database operations.
    
    This repository handles all database interactions for plan management,
    including CRUD operations and plan-specific queries.
    """
    
    def __init__(self, db: Session):
        """
        Initialize PlanRepository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def create_plan(self, plan_data: PlanCreate) -> Plan:
        """
        Create a new plan.
        
        Args:
            plan_data: Plan creation data
            
        Returns:
            Plan: Created plan object
        """
        plan = Plan(
            name=plan_data.name,
            price_monthly=plan_data.price_monthly,
            price_yearly=plan_data.price_yearly,
            is_custom=plan_data.is_custom
        )
        self.db.add(plan)
        self.db.commit()
        self.db.refresh(plan)
        return plan

    def get_plan_by_id(self, plan_id: int) -> Optional[Plan]:
        """
        Get plan by ID.
        
        Args:
            plan_id: Plan ID
            
        Returns:
            Optional[Plan]: Plan object if found, None otherwise
        """
        return self.db.query(Plan).filter(Plan.id == plan_id).first()

    def get_plan_by_uuid(self, encoded_uuid: str) -> Optional[Plan]:
        """
        Get plan by encoded UUID.
        
        Args:
            encoded_uuid: Encoded UUID string
            
        Returns:
            Optional[Plan]: Plan object if found, None otherwise
        """
        try:
            decoded_uuid = uuid_service.decode_uuid(encoded_uuid)
            return self.db.query(Plan).filter(Plan.uuid == decoded_uuid).first()
        except ValueError:
            return None

    def get_plan_by_name(self, name: str) -> Optional[Plan]:
        """
        Get plan by name.
        
        Args:
            name: Plan name
            
        Returns:
            Optional[Plan]: Plan object if found, None otherwise
        """
        return self.db.query(Plan).filter(Plan.name == name).first()

    def get_all_plans(self, skip: int = 0, limit: int = 100) -> List[Plan]:
        """
        Get all plans with pagination.
        
        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            List[Plan]: List of plan objects
        """
        return self.db.query(Plan).offset(skip).limit(limit).all()

    def get_custom_plans(self) -> List[Plan]:
        """
        Get all custom plans.
        
        Returns:
            List[Plan]: List of custom plan objects
        """
        return self.db.query(Plan).filter(Plan.is_custom == True).all()

    def get_standard_plans(self) -> List[Plan]:
        """
        Get all standard (non-custom) plans.
        
        Returns:
            List[Plan]: List of standard plan objects
        """
        return self.db.query(Plan).filter(Plan.is_custom == False).all()

    def update_plan(self, plan_id: int, plan_data: PlanUpdate) -> Optional[Plan]:
        """
        Update an existing plan.
        
        Args:
            plan_id: Plan ID to update
            plan_data: Plan update data
            
        Returns:
            Optional[Plan]: Updated plan object if found, None otherwise
        """
        plan = self.get_plan_by_id(plan_id)
        if not plan:
            return None
        
        update_data = plan_data.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(plan, field, value)
        
        self.db.commit()
        self.db.refresh(plan)
        return plan

    def delete_plan(self, plan_id: int) -> bool:
        """
        Delete a plan.
        
        Args:
            plan_id: Plan ID to delete
            
        Returns:
            bool: True if deleted successfully, False otherwise
        """
        plan = self.get_plan_by_id(plan_id)
        if not plan:
            return False
        
        self.db.delete(plan)
        self.db.commit()
        return True

    def plan_exists(self, name: str, exclude_id: Optional[int] = None) -> bool:
        """
        Check if a plan with the given name exists.
        
        Args:
            name: Plan name to check
            exclude_id: Plan ID to exclude from check (for updates)
            
        Returns:
            bool: True if plan exists, False otherwise
        """
        query = self.db.query(Plan).filter(Plan.name == name)
        if exclude_id:
            query = query.filter(Plan.id != exclude_id)
        return query.first() is not None 