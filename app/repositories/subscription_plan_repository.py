from sqlalchemy.orm import Session
from app.models.subscription_plan import SubscriptionPlan
from app.schemas.subscription_plan import SubscriptionPlanCreate, SubscriptionPlanUpdate
from typing import Optional, List


class SubscriptionPlanRepository:
    """
    Repository class for subscription plan-related database operations.
    
    This repository handles all database interactions for subscription plan management,
    including CRUD operations and plan-related queries.
    """
    
    def __init__(self, db: Session):
        """
        Initialize SubscriptionPlanRepository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def get_plan_by_id(self, plan_id: int) -> Optional[SubscriptionPlan]:
        """
        Get subscription plan by internal ID.
        
        Args:
            plan_id: Plan's internal ID
            
        Returns:
            Optional[SubscriptionPlan]: Plan object if found, None otherwise
        """
        return self.db.query(SubscriptionPlan).filter(SubscriptionPlan.id == plan_id).first()

    def get_plan_by_uuid(self, uuid: str) -> Optional[SubscriptionPlan]:
        """
        Get subscription plan by UUID.
        
        Args:
            uuid: Plan's UUID
            
        Returns:
            Optional[SubscriptionPlan]: Plan object if found, None otherwise
        """
        return self.db.query(SubscriptionPlan).filter(SubscriptionPlan.uuid == uuid).first()

    def get_plan_by_slug(self, slug: str) -> Optional[SubscriptionPlan]:
        """
        Get subscription plan by slug.
        
        Args:
            slug: Plan's slug
            
        Returns:
            Optional[SubscriptionPlan]: Plan object if found, None otherwise
        """
        return self.db.query(SubscriptionPlan).filter(SubscriptionPlan.slug == slug).first()

    def get_all_plans(self, active_only: bool = False) -> List[SubscriptionPlan]:
        """
        Get all subscription plans.
        
        Args:
            active_only: If True, only return active plans
            
        Returns:
            List[SubscriptionPlan]: List of all plan objects
        """
        query = self.db.query(SubscriptionPlan)
        if active_only:
            query = query.filter(SubscriptionPlan.is_active == True)
        return query.all()

    def create_plan(self, plan_data: SubscriptionPlanCreate) -> SubscriptionPlan:
        """
        Create a new subscription plan.
        
        Args:
            plan_data: Plan creation data
            
        Returns:
            SubscriptionPlan: Created plan object
        """
        db_plan = SubscriptionPlan(
            name=plan_data.name,
            slug=plan_data.slug,
            monthly_price=plan_data.monthly_price,
            annual_price=plan_data.annual_price,
            credits_per_month=plan_data.credits_per_month,
            file_storage_gb=plan_data.file_storage_gb,
            vector_storage_entries=plan_data.vector_storage_entries,
            message_history_days=plan_data.message_history_days,
            priority_support=plan_data.priority_support,
            api_access=plan_data.api_access,
            team_user_limit=plan_data.team_user_limit,
            is_active=plan_data.is_active
        )
        self.db.add(db_plan)
        self.db.commit()
        self.db.refresh(db_plan)
        return db_plan

    def update_plan(self, plan_id: int, update_data: SubscriptionPlanUpdate) -> Optional[SubscriptionPlan]:
        """
        Update subscription plan with provided data.
        
        Args:
            plan_id: Plan's internal ID
            update_data: Dictionary containing fields to update
            
        Returns:
            Optional[SubscriptionPlan]: Updated plan object if successful, None otherwise
        """
        plan = self.get_plan_by_id(plan_id)
        if plan:
            update_dict = update_data.dict(exclude_unset=True)
            for field, value in update_dict.items():
                if hasattr(plan, field):
                    setattr(plan, field, value)
            self.db.commit()
            self.db.refresh(plan)
            return plan
        return None

    def delete_plan(self, plan_id: int) -> bool:
        """
        Delete subscription plan by ID.
        
        Args:
            plan_id: Plan's internal ID
            
        Returns:
            bool: True if deletion successful, False otherwise
        """
        plan = self.get_plan_by_id(plan_id)
        if plan:
            self.db.delete(plan)
            self.db.commit()
            return True
        return False

    def check_slug_exists(self, slug: str, exclude_id: Optional[int] = None) -> bool:
        """
        Check if plan slug already exists.
        
        Args:
            slug: Plan slug to check
            exclude_id: Optional ID to exclude from check (for updates)
            
        Returns:
            bool: True if slug exists, False otherwise
        """
        query = self.db.query(SubscriptionPlan).filter(SubscriptionPlan.slug == slug)
        if exclude_id:
            query = query.filter(SubscriptionPlan.id != exclude_id)
        plan = query.first()
        return plan is not None
    
    def get_plan_by_name(self, name: str) -> Optional[SubscriptionPlan]:
        """
        Get subscription plan by name (case-insensitive).
        
        Args:
            name: Plan name
            
        Returns:
            Optional[SubscriptionPlan]: Plan object if found, None otherwise
        """
        return self.db.query(SubscriptionPlan).filter(
            SubscriptionPlan.name.ilike(name)
        ).first()

