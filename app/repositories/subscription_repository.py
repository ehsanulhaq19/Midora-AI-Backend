from sqlalchemy.orm import Session
from app.models.subscription import Subscription
from app.schemas.subscription import SubscriptionCreate, SubscriptionUpdate
from typing import Optional, List


class SubscriptionRepository:
    """
    Repository class for subscription-related database operations.
    
    This repository handles all database interactions for subscription management,
    including CRUD operations and subscription-related queries.
    """
    
    def __init__(self, db: Session):
        """
        Initialize SubscriptionRepository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def get_subscription_by_id(self, subscription_id: int) -> Optional[Subscription]:
        """
        Get subscription by internal ID.
        
        Args:
            subscription_id: Subscription's internal ID
            
        Returns:
            Optional[Subscription]: Subscription object if found, None otherwise
        """
        return self.db.query(Subscription).filter(Subscription.id == subscription_id).first()

    def get_subscription_by_uuid(self, uuid: str) -> Optional[Subscription]:
        """
        Get subscription by UUID.
        
        Args:
            uuid: Subscription's UUID
            
        Returns:
            Optional[Subscription]: Subscription object if found, None otherwise
        """
        return self.db.query(Subscription).filter(Subscription.uuid == uuid).first()

    def get_subscription_by_stripe_id(self, stripe_subscription_id: str) -> Optional[Subscription]:
        """
        Get subscription by Stripe subscription ID.
        
        Args:
            stripe_subscription_id: Stripe subscription ID
            
        Returns:
            Optional[Subscription]: Subscription object if found, None otherwise
        """
        return self.db.query(Subscription).filter(Subscription.stripe_subscription_id == stripe_subscription_id).first()

    def get_subscriptions_by_user_id(self, user_id: int) -> List[Subscription]:
        """
        Get all subscriptions for a specific user.
        
        Args:
            user_id: User's internal ID
            
        Returns:
            List[Subscription]: List of subscription objects for the user
        """
        return self.db.query(Subscription).filter(Subscription.user_id == user_id).all()

    def get_active_subscription_by_user_id(self, user_id: int) -> Optional[Subscription]:
        """
        Get active subscription for a specific user.
        
        Args:
            user_id: User's internal ID
            
        Returns:
            Optional[Subscription]: Active subscription object if found, None otherwise
        """
        return self.db.query(Subscription).filter(
            Subscription.user_id == user_id,
            Subscription.status == "active"
        ).first()

    def create_subscription(self, subscription_data: SubscriptionCreate) -> Subscription:
        """
        Create a new subscription.
        
        Args:
            subscription_data: Subscription creation data
            
        Returns:
            Subscription: Created subscription object
        """
        db_subscription = Subscription(
            user_id=subscription_data.user_id,
            plan_id=subscription_data.plan_id,
            status=subscription_data.status,
            billing_cycle=subscription_data.billing_cycle,
            current_period_start=subscription_data.current_period_start,
            current_period_end=subscription_data.current_period_end,
            cancel_at_period_end=subscription_data.cancel_at_period_end,
            canceled_at=subscription_data.canceled_at,
            stripe_subscription_id=subscription_data.stripe_subscription_id,
            stripe_customer_id=subscription_data.stripe_customer_id
        )
        self.db.add(db_subscription)
        self.db.commit()
        self.db.refresh(db_subscription)
        return db_subscription

    def update_subscription(self, subscription_id: int, update_data: SubscriptionUpdate) -> Optional[Subscription]:
        """
        Update subscription with provided data.
        
        Args:
            subscription_id: Subscription's internal ID
            update_data: Dictionary containing fields to update
            
        Returns:
            Optional[Subscription]: Updated subscription object if successful, None otherwise
        """
        subscription = self.get_subscription_by_id(subscription_id)
        if subscription:
            update_dict = update_data.dict(exclude_unset=True)
            for field, value in update_dict.items():
                if hasattr(subscription, field):
                    setattr(subscription, field, value)
            self.db.commit()
            self.db.refresh(subscription)
            return subscription
        return None

    def delete_subscription(self, subscription_id: int) -> bool:
        """
        Delete subscription by ID.
        
        Args:
            subscription_id: Subscription's internal ID
            
        Returns:
            bool: True if deletion successful, False otherwise
        """
        subscription = self.get_subscription_by_id(subscription_id)
        if subscription:
            self.db.delete(subscription)
            self.db.commit()
            return True
        return False

