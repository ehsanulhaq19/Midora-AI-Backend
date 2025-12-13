from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timezone
from app.models.subscription_setting import SubscriptionSetting
from app.schemas.subscription_setting import SubscriptionSettingCreate, SubscriptionSettingUpdate
from typing import Optional, List


class SubscriptionSettingRepository:
    """
    Repository class for subscription setting-related database operations.
    
    This repository handles all database interactions for subscription setting management,
    including CRUD operations with soft delete support.
    """
    
    def __init__(self, db: Session):
        """
        Initialize SubscriptionSettingRepository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def get_setting_by_id(self, setting_id: int) -> Optional[SubscriptionSetting]:
        """
        Get subscription setting by internal ID (excluding soft deleted).
        
        Args:
            setting_id: Setting's internal ID
            
        Returns:
            Optional[SubscriptionSetting]: Setting object if found, None otherwise
        """
        return self.db.query(SubscriptionSetting).filter(
            SubscriptionSetting.id == setting_id,
            SubscriptionSetting.deleted_at.is_(None)
        ).first()

    def get_setting_by_uuid(self, uuid: str) -> Optional[SubscriptionSetting]:
        """
        Get subscription setting by UUID (excluding soft deleted).
        
        Args:
            uuid: Setting's UUID
            
        Returns:
            Optional[SubscriptionSetting]: Setting object if found, None otherwise
        """
        return self.db.query(SubscriptionSetting).filter(
            SubscriptionSetting.uuid == uuid,
            SubscriptionSetting.deleted_at.is_(None)
        ).first()

    def get_setting_by_plan_id(self, plan_id: int) -> Optional[SubscriptionSetting]:
        """
        Get subscription setting by plan ID (excluding soft deleted).
        
        Args:
            plan_id: Subscription plan ID
            
        Returns:
            Optional[SubscriptionSetting]: Setting object if found, None otherwise
        """
        return self.db.query(SubscriptionSetting).filter(
            SubscriptionSetting.subscription_plan_id == plan_id,
            SubscriptionSetting.deleted_at.is_(None)
        ).first()

    def get_all_settings(self, skip: int = 0, limit: int = 100) -> List[SubscriptionSetting]:
        """
        Get all subscription settings with pagination (excluding soft deleted).
        
        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            List[SubscriptionSetting]: List of setting objects
        """
        return self.db.query(SubscriptionSetting).filter(
            SubscriptionSetting.deleted_at.is_(None)
        ).offset(skip).limit(limit).all()

    def count_all_settings(self) -> int:
        """
        Count all subscription settings (excluding soft deleted).
        
        Returns:
            int: Total count of settings
        """
        return self.db.query(SubscriptionSetting).filter(
            SubscriptionSetting.deleted_at.is_(None)
        ).count()

    def create_setting(self, setting_data: SubscriptionSettingCreate) -> SubscriptionSetting:
        """
        Create a new subscription setting.
        
        Args:
            setting_data: Setting creation data
            
        Returns:
            SubscriptionSetting: Created setting object
        """
        db_setting = SubscriptionSetting(
            subscription_plan_id=setting_data.subscription_plan_id,
            credits_limit_cost=setting_data.credits_limit_cost
        )
        self.db.add(db_setting)
        self.db.commit()
        self.db.refresh(db_setting)
        return db_setting

    def update_setting(self, setting_id: int, update_data: SubscriptionSettingUpdate) -> Optional[SubscriptionSetting]:
        """
        Update subscription setting with provided data.
        
        Args:
            setting_id: Setting's internal ID
            update_data: Dictionary containing fields to update
            
        Returns:
            Optional[SubscriptionSetting]: Updated setting object if successful, None otherwise
        """
        setting = self.get_setting_by_id(setting_id)
        if setting:
            update_dict = update_data.dict(exclude_unset=True)
            for field, value in update_dict.items():
                if hasattr(setting, field):
                    setattr(setting, field, value)
            self.db.commit()
            self.db.refresh(setting)
            return setting
        return None

    def soft_delete_setting(self, setting_id: int) -> bool:
        """
        Soft delete a subscription setting by setting deleted_at timestamp.
        
        Args:
            setting_id: ID of the setting to delete
            
        Returns:
            bool: True if deletion successful, False otherwise
        """
        setting = self.get_setting_by_id(setting_id)
        if setting:
            setting.deleted_at = datetime.now(timezone.utc)
            self.db.commit()
            return True
        return False

