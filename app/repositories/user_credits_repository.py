from sqlalchemy.orm import Session
from datetime import datetime, timezone
from app.models.user_credits import UserCredits
from app.schemas.user_credits import UserCreditsCreate, UserCreditsUpdate
from typing import Optional, List


class UserCreditsRepository:
    """
    Repository class for user credits-related database operations.
    
    This repository handles all database interactions for user credits management,
    including CRUD operations with soft delete support.
    """
    
    def __init__(self, db: Session):
        """
        Initialize UserCreditsRepository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def get_credits_by_id(self, credits_id: int) -> Optional[UserCredits]:
        """
        Get user credits by internal ID (excluding soft deleted).
        
        Args:
            credits_id: Credits record's internal ID
            
        Returns:
            Optional[UserCredits]: Credits object if found, None otherwise
        """
        return self.db.query(UserCredits).filter(
            UserCredits.id == credits_id,
            UserCredits.deleted_at.is_(None)
        ).first()

    def get_credits_by_uuid(self, uuid: str) -> Optional[UserCredits]:
        """
        Get user credits by UUID (excluding soft deleted).
        
        Args:
            uuid: Credits record's UUID
            
        Returns:
            Optional[UserCredits]: Credits object if found, None otherwise
        """
        return self.db.query(UserCredits).filter(
            UserCredits.uuid == uuid,
            UserCredits.deleted_at.is_(None)
        ).first()

    def get_credits_by_user_id(self, user_id: int) -> Optional[UserCredits]:
        """
        Get user credits by user ID (excluding soft deleted).
        
        Args:
            user_id: User ID
            
        Returns:
            Optional[UserCredits]: Credits object if found, None otherwise
        """
        return self.db.query(UserCredits).filter(
            UserCredits.user_id == user_id,
            UserCredits.deleted_at.is_(None)
        ).first()

    def get_all_active_credits_by_user_id(self, user_id: int) -> List[UserCredits]:
        """
        Get all active user credits by user ID (excluding soft deleted).
        
        Args:
            user_id: User ID
            
        Returns:
            List[UserCredits]: List of all active credits objects for the user
        """
        return self.db.query(UserCredits).filter(
            UserCredits.user_id == user_id,
            UserCredits.deleted_at.is_(None)
        ).all()

    def get_most_recent_credits_by_user_id(self, user_id: int) -> Optional[UserCredits]:
        """
        Get the most recent user credits by user ID (including soft deleted).
        
        Args:
            user_id: User ID
            
        Returns:
            Optional[UserCredits]: Most recent credits object if found, None otherwise
        """
        return self.db.query(UserCredits).filter(
            UserCredits.user_id == user_id
        ).order_by(UserCredits.created_at.desc()).first()

    def soft_delete_all_user_credits(self, user_id: int) -> int:
        """
        Soft delete all active user credits for a user.
        
        Args:
            user_id: User ID
            
        Returns:
            int: Number of credits records soft deleted
        """
        active_credits = self.get_all_active_credits_by_user_id(user_id)
        count = 0
        for credits in active_credits:
            credits.deleted_at = datetime.now(timezone.utc)
            count += 1
        if count > 0:
            self.db.commit()
        return count

    def get_credits_by_subscription_id(self, subscription_id: int) -> Optional[UserCredits]:
        """
        Get user credits by subscription ID (excluding soft deleted).
        
        Args:
            subscription_id: Subscription ID
            
        Returns:
            Optional[UserCredits]: Credits object if found, None otherwise
        """
        return self.db.query(UserCredits).filter(
            UserCredits.subscription_id == subscription_id,
            UserCredits.deleted_at.is_(None)
        ).first()

    def get_all_credits(self, skip: int = 0, limit: int = 100) -> List[UserCredits]:
        """
        Get all user credits with pagination (excluding soft deleted).
        
        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            List[UserCredits]: List of credits objects
        """
        return self.db.query(UserCredits).filter(
            UserCredits.deleted_at.is_(None)
        ).offset(skip).limit(limit).all()

    def create_credits(self, credits_data: UserCreditsCreate) -> UserCredits:
        """
        Create a new user credits record.
        
        Args:
            credits_data: Credits creation data
            
        Returns:
            UserCredits: Created credits object
        """
        db_credits = UserCredits(
            user_id=credits_data.user_id,
            subscription_id=credits_data.subscription_id,
            credits_available=credits_data.credits_available,
            credits_used=credits_data.credits_used
        )
        self.db.add(db_credits)
        self.db.commit()
        self.db.refresh(db_credits)
        return db_credits

    def update_credits(self, credits_id: int, update_data: UserCreditsUpdate) -> Optional[UserCredits]:
        """
        Update user credits with provided data.
        
        Args:
            credits_id: Credits record's internal ID
            update_data: Dictionary containing fields to update
            
        Returns:
            Optional[UserCredits]: Updated credits object if successful, None otherwise
        """
        credits = self.get_credits_by_id(credits_id)
        if credits:
            update_dict = update_data.dict(exclude_unset=True)
            for field, value in update_dict.items():
                if hasattr(credits, field):
                    setattr(credits, field, value)
            self.db.commit()
            self.db.refresh(credits)
            return credits
        return None

    def soft_delete_credits(self, credits_id: int) -> bool:
        """
        Soft delete user credits by setting deleted_at timestamp.
        
        Args:
            credits_id: ID of the credits record to delete
            
        Returns:
            bool: True if deletion successful, False otherwise
        """
        credits = self.get_credits_by_id(credits_id)
        if credits:
            credits.deleted_at = datetime.now(timezone.utc)
            self.db.commit()
            return True
        return False

