from sqlalchemy.orm import Session
from app.models.user_usage import UserUsage
from app.schemas.user_usage import UserUsageCreate, UserUsageUpdate
from typing import Optional, List
from datetime import date
from app.services.uuid_service import uuid_service

class UserUsageRepository:
    """
    Repository class for user usage-related database operations.
    
    This repository handles all database interactions for user usage tracking,
    including CRUD operations and usage-specific queries.
    """
    
    def __init__(self, db: Session):
        """
        Initialize UserUsageRepository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def create_user_usage(self, usage_data: UserUsageCreate) -> UserUsage:
        """
        Create a new user usage record.
        
        Args:
            usage_data: User usage creation data
            
        Returns:
            UserUsage: Created user usage object
        """
        usage = UserUsage(
            user_id=usage_data.user_id,
            plan_id=usage_data.plan_id,
            sm_used=usage_data.sm_used,
            upm_used=usage_data.upm_used,
            images_used=usage_data.images_used,
            audio_used=usage_data.audio_used,
            docs_used=usage_data.docs_used,
            period_start=usage_data.period_start,
            period_end=usage_data.period_end
        )
        self.db.add(usage)
        self.db.commit()
        self.db.refresh(usage)
        return usage

    def get_usage_by_id(self, usage_id: int) -> Optional[UserUsage]:
        """
        Get user usage by ID.
        
        Args:
            usage_id: Usage ID
            
        Returns:
            Optional[UserUsage]: User usage object if found, None otherwise
        """
        return self.db.query(UserUsage).filter(UserUsage.id == usage_id).first()

    def get_usage_by_uuid(self, encoded_uuid: str) -> Optional[UserUsage]:
        """
        Get user usage by encoded UUID.
        
        Args:
            encoded_uuid: Encoded UUID string
            
        Returns:
            Optional[UserUsage]: User usage object if found, None otherwise
        """
        try:
            decoded_uuid = uuid_service.decode_uuid(encoded_uuid)
            return self.db.query(UserUsage).filter(UserUsage.uuid == decoded_uuid).first()
        except ValueError:
            return None

    def get_current_usage_by_user_id(self, user_id: int, plan_id: int) -> Optional[UserUsage]:
        """
        Get current usage for a user and plan.
        
        Args:
            user_id: User ID
            plan_id: Plan ID
            
        Returns:
            Optional[UserUsage]: Current user usage object if found, None otherwise
        """
        today = date.today()
        return self.db.query(UserUsage).filter(
            UserUsage.user_id == user_id,
            UserUsage.plan_id == plan_id,
            UserUsage.period_start <= today,
            UserUsage.period_end >= today
        ).first()

    def get_usage_by_user_id(self, user_id: int, skip: int = 0, limit: int = 100) -> List[UserUsage]:
        """
        Get all usage records for a user with pagination.
        
        Args:
            user_id: User ID
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            List[UserUsage]: List of user usage objects
        """
        return self.db.query(UserUsage).filter(
            UserUsage.user_id == user_id
        ).order_by(UserUsage.created_at.desc()).offset(skip).limit(limit).all()

    def get_usage_by_plan_id(self, plan_id: int, skip: int = 0, limit: int = 100) -> List[UserUsage]:
        """
        Get all usage records for a specific plan with pagination.
        
        Args:
            plan_id: Plan ID
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            List[UserUsage]: List of user usage objects
        """
        return self.db.query(UserUsage).filter(
            UserUsage.plan_id == plan_id
        ).order_by(UserUsage.created_at.desc()).offset(skip).limit(limit).all()

    def get_usage_by_period(self, user_id: int, plan_id: int, period_start: date, period_end: date) -> Optional[UserUsage]:
        """
        Get usage for a specific period.
        
        Args:
            user_id: User ID
            plan_id: Plan ID
            period_start: Period start date
            period_end: Period end date
            
        Returns:
            Optional[UserUsage]: User usage object if found, None otherwise
        """
        return self.db.query(UserUsage).filter(
            UserUsage.user_id == user_id,
            UserUsage.plan_id == plan_id,
            UserUsage.period_start == period_start,
            UserUsage.period_end == period_end
        ).first()

    def update_user_usage(self, usage_id: int, usage_data: UserUsageUpdate) -> Optional[UserUsage]:
        """
        Update an existing user usage record.
        
        Args:
            usage_id: Usage ID to update
            usage_data: User usage update data
            
        Returns:
            Optional[UserUsage]: Updated user usage object if found, None otherwise
        """
        usage = self.get_usage_by_id(usage_id)
        if not usage:
            return None
        
        update_data = usage_data.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(usage, field, value)
        
        self.db.commit()
        self.db.refresh(usage)
        return usage

    def increment_usage(self, usage_id: int, sm_increment: int = 0, upm_increment: int = 0, 
                       images_increment: int = 0, audio_increment: int = 0, docs_increment: int = 0) -> Optional[UserUsage]:
        """
        Increment usage counters for a user usage record.
        
        Args:
            usage_id: Usage ID to update
            sm_increment: Standard messages increment
            upm_increment: UPM messages increment
            images_increment: Images increment
            audio_increment: Audio minutes increment
            docs_increment: Document pages increment
            
        Returns:
            Optional[UserUsage]: Updated user usage object if found, None otherwise
        """
        usage = self.get_usage_by_id(usage_id)
        if not usage:
            return None
        
        usage.sm_used += sm_increment
        usage.upm_used += upm_increment
        usage.images_used += images_increment
        usage.audio_used += audio_increment
        usage.docs_used += docs_increment
        
        self.db.commit()
        self.db.refresh(usage)
        return usage

    def delete_user_usage(self, usage_id: int) -> bool:
        """
        Delete a user usage record.
        
        Args:
            usage_id: Usage ID to delete
            
        Returns:
            bool: True if deleted successfully, False otherwise
        """
        usage = self.get_usage_by_id(usage_id)
        if not usage:
            return False
        
        self.db.delete(usage)
        self.db.commit()
        return True

    def usage_exists_for_period(self, user_id: int, plan_id: int, period_start: date, period_end: date) -> bool:
        """
        Check if usage exists for a specific period.
        
        Args:
            user_id: User ID
            plan_id: Plan ID
            period_start: Period start date
            period_end: Period end date
            
        Returns:
            bool: True if usage exists, False otherwise
        """
        return self.db.query(UserUsage).filter(
            UserUsage.user_id == user_id,
            UserUsage.plan_id == plan_id,
            UserUsage.period_start == period_start,
            UserUsage.period_end == period_end
        ).first() is not None 