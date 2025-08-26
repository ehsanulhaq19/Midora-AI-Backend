from sqlalchemy.orm import Session
from app.models.user_subscription import UserSubscription
from app.schemas.user_subscription import UserSubscriptionCreate, UserSubscriptionUpdate
from typing import Optional, List
from datetime import date
from app.services.uuid_service import uuid_service

class UserSubscriptionRepository:
    """
    Repository class for user subscription-related database operations.
    
    This repository handles all database interactions for user subscription management,
    including CRUD operations and subscription-specific queries.
    """
    
    def __init__(self, db: Session):
        """
        Initialize UserSubscriptionRepository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def create_user_subscription(self, subscription_data: UserSubscriptionCreate) -> UserSubscription:
        """
        Create a new user subscription.
        
        Args:
            subscription_data: User subscription creation data
            
        Returns:
            UserSubscription: Created user subscription object
        """
        subscription = UserSubscription(
            user_id=subscription_data.user_id,
            plan_id=subscription_data.plan_id,
            custom_config=subscription_data.custom_config,
            start_date=subscription_data.start_date,
            end_date=subscription_data.end_date,
            is_active=subscription_data.is_active
        )
        self.db.add(subscription)
        self.db.commit()
        self.db.refresh(subscription)
        return subscription

    def get_subscription_by_id(self, subscription_id: int) -> Optional[UserSubscription]:
        """
        Get user subscription by ID.
        
        Args:
            subscription_id: Subscription ID
            
        Returns:
            Optional[UserSubscription]: User subscription object if found, None otherwise
        """
        return self.db.query(UserSubscription).filter(UserSubscription.id == subscription_id).first()

    def get_subscription_by_uuid(self, encoded_uuid: str) -> Optional[UserSubscription]:
        """
        Get user subscription by encoded UUID.
        
        Args:
            encoded_uuid: Encoded UUID string
            
        Returns:
            Optional[UserSubscription]: User subscription object if found, None otherwise
        """
        try:
            decoded_uuid = uuid_service.decode_uuid(encoded_uuid)
            return self.db.query(UserSubscription).filter(UserSubscription.uuid == decoded_uuid).first()
        except ValueError:
            return None

    def get_active_subscription_by_user_id(self, user_id: int) -> Optional[UserSubscription]:
        """
        Get active subscription for a user.
        
        Args:
            user_id: User ID
            
        Returns:
            Optional[UserSubscription]: Active user subscription object if found, None otherwise
        """
        return self.db.query(UserSubscription).filter(
            UserSubscription.user_id == user_id,
            UserSubscription.is_active == True
        ).first()

    def get_subscriptions_by_user_id(self, user_id: int, skip: int = 0, limit: int = 100) -> List[UserSubscription]:
        """
        Get all subscriptions for a user with pagination.
        
        Args:
            user_id: User ID
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            List[UserSubscription]: List of user subscription objects
        """
        return self.db.query(UserSubscription).filter(
            UserSubscription.user_id == user_id
        ).order_by(UserSubscription.created_at.desc()).offset(skip).limit(limit).all()

    def get_subscriptions_by_plan_id(self, plan_id: int, skip: int = 0, limit: int = 100) -> List[UserSubscription]:
        """
        Get all subscriptions for a specific plan with pagination.
        
        Args:
            plan_id: Plan ID
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            List[UserSubscription]: List of user subscription objects
        """
        return self.db.query(UserSubscription).filter(
            UserSubscription.plan_id == plan_id
        ).order_by(UserSubscription.created_at.desc()).offset(skip).limit(limit).all()

    def get_expired_subscriptions(self, current_date: date = None) -> List[UserSubscription]:
        """
        Get all expired subscriptions.
        
        Args:
            current_date: Current date to check against (defaults to today)
            
        Returns:
            List[UserSubscription]: List of expired user subscription objects
        """
        if current_date is None:
            current_date = date.today()
        
        return self.db.query(UserSubscription).filter(
            UserSubscription.end_date < current_date,
            UserSubscription.is_active == True
        ).all()

    def update_user_subscription(self, subscription_id: int, subscription_data: UserSubscriptionUpdate) -> Optional[UserSubscription]:
        """
        Update an existing user subscription.
        
        Args:
            subscription_id: Subscription ID to update
            subscription_data: User subscription update data
            
        Returns:
            Optional[UserSubscription]: Updated user subscription object if found, None otherwise
        """
        subscription = self.get_subscription_by_id(subscription_id)
        if not subscription:
            return None
        
        update_data = subscription_data.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(subscription, field, value)
        
        self.db.commit()
        self.db.refresh(subscription)
        return subscription

    def deactivate_user_subscription(self, subscription_id: int) -> bool:
        """
        Deactivate a user subscription.
        
        Args:
            subscription_id: Subscription ID to deactivate
            
        Returns:
            bool: True if deactivated successfully, False otherwise
        """
        subscription = self.get_subscription_by_id(subscription_id)
        if not subscription:
            return False
        
        subscription.is_active = False
        self.db.commit()
        return True

    def delete_user_subscription(self, subscription_id: int) -> bool:
        """
        Delete a user subscription.
        
        Args:
            subscription_id: Subscription ID to delete
            
        Returns:
            bool: True if deleted successfully, False otherwise
        """
        subscription = self.get_subscription_by_id(subscription_id)
        if not subscription:
            return False
        
        self.db.delete(subscription)
        self.db.commit()
        return True

    def subscription_exists_for_user(self, user_id: int, plan_id: int) -> bool:
        """
        Check if a subscription exists for a user and plan.
        
        Args:
            user_id: User ID
            plan_id: Plan ID
            
        Returns:
            bool: True if subscription exists, False otherwise
        """
        return self.db.query(UserSubscription).filter(
            UserSubscription.user_id == user_id,
            UserSubscription.plan_id == plan_id
        ).first() is not None 