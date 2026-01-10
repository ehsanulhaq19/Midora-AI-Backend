from sqlalchemy.orm import Session, joinedload
from app.models.subscription import Subscription, SubscriptionStatus
from app.schemas.subscription import SubscriptionCreate, SubscriptionUpdate
from typing import Optional, List
from datetime import datetime, timedelta
from sqlalchemy import and_, or_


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
        from app.models.subscription import SubscriptionStatus
        return self.db.query(Subscription).options(
            joinedload(Subscription.plan)
        ).filter(
            Subscription.user_id == user_id,
            Subscription.status == SubscriptionStatus.ACTIVE
        ).first()

    def get_future_complete_subscription_by_user_id(self, user_id: int) -> Optional[Subscription]:
        """
        Get future-complete subscription for a specific user.
        
        FUTURE_COMPLETE subscriptions are marked for cancellation after period end.
        
        Args:
            user_id: User's internal ID
            
        Returns:
            Optional[Subscription]: Future-complete subscription object if found, None otherwise
        """
        return self.db.query(Subscription).options(
            joinedload(Subscription.plan)
        ).filter(
            Subscription.user_id == user_id,
            Subscription.status == SubscriptionStatus.FUTURE_COMPLETE
        ).first()

    def get_subscriptions_with_future_complete(self, user_id: int) -> List[Subscription]:
        """
        Get all subscriptions with FUTURE_COMPLETE status that need to be finalized.
        
        Args:
            user_id: Optional user ID to filter by specific user
            
        Returns:
            List[Subscription]: List of future-complete subscriptions
        """
        query = self.db.query(Subscription).filter(
            Subscription.status == SubscriptionStatus.FUTURE_COMPLETE
        )
        
        if user_id:
            query = query.filter(Subscription.user_id == user_id)
        
        return query.all()

    def get_future_complete_subscriptions_ready_to_cancel(self) -> List[Subscription]:
        """
        Get all FUTURE_COMPLETE subscriptions whose period has ended and need to be marked as CANCELED.
        
        Returns:
            List[Subscription]: List of subscriptions ready to be canceled
        """
        from datetime import datetime
        current_time = datetime.utcnow()
        
        return self.db.query(Subscription).filter(
            Subscription.status == SubscriptionStatus.FUTURE_COMPLETE,
            Subscription.current_period_end <= current_time
        ).all()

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
    
    def get_subscriptions_expiring_soon(self, days: List[int]) -> List[Subscription]:
        """
        Get active subscriptions expiring within specified days.
        
        Args:
            days: List of days to check (e.g., [7, 3, 1])
            
        Returns:
            List[Subscription]: List of subscriptions expiring soon
        """
        from app.models.subscription import SubscriptionStatus
        from datetime import date
        today = datetime.utcnow().date()
        conditions = []
        
        for day in days:
            target_date = today + timedelta(days=day)
            target_datetime_start = datetime.combine(target_date, datetime.min.time())
            target_datetime_end = datetime.combine(target_date, datetime.max.time())
            conditions.append(
                and_(
                    Subscription.current_period_end >= target_datetime_start,
                    Subscription.current_period_end <= target_datetime_end
                )
            )
        
        if not conditions:
            return []
        
        subscriptions = self.db.query(Subscription).filter(
            and_(
                Subscription.status == SubscriptionStatus.ACTIVE,
                or_(*conditions)
            )
        ).all()
        
        return subscriptions
    
    def get_subscriptions_expiring_in_days(self, days: int) -> List[Subscription]:
        """
        Get active subscriptions expiring in a specific number of days.
        
        Args:
            days: Number of days until expiry
            
        Returns:
            List[Subscription]: List of subscriptions expiring in specified days
        """
        from app.models.subscription import SubscriptionStatus
        target_date = datetime.utcnow().date() + timedelta(days=days)
        target_datetime_start = datetime.combine(target_date, datetime.min.time())
        target_datetime_end = datetime.combine(target_date, datetime.max.time())
        
        subscriptions = self.db.query(Subscription).filter(
            and_(
                Subscription.status == SubscriptionStatus.ACTIVE,
                Subscription.current_period_end >= target_datetime_start,
                Subscription.current_period_end <= target_datetime_end
            )
        ).all()
        
        return subscriptions
    
    def get_active_subscriptions_past_period_end(self) -> List[Subscription]:
        """
        Get active subscriptions whose current_period_end has passed.
        
        Returns:
            List[Subscription]: List of subscriptions past period end
        """
        from app.models.subscription import SubscriptionStatus
        today = datetime.utcnow()
        
        subscriptions = self.db.query(Subscription).filter(
            and_(
                Subscription.status == SubscriptionStatus.ACTIVE,
                Subscription.current_period_end < today
            )
        ).all()
        
        return subscriptions
    
    def get_past_due_subscriptions_overdue_by_days(self, days: int) -> List[Subscription]:
        """
        Get past_due subscriptions that are overdue by specified days.
        
        Args:
            days: Number of days overdue (e.g., 7 for 7 days past current_period_end)
            
        Returns:
            List[Subscription]: List of past_due subscriptions overdue by specified days
        """
        from app.models.subscription import SubscriptionStatus
        target_datetime = datetime.utcnow() - timedelta(days=days)
        
        subscriptions = self.db.query(Subscription).filter(
            and_(
                Subscription.status == SubscriptionStatus.PAST_DUE,
                Subscription.current_period_end <= target_datetime
            )
        ).all()
        
        return subscriptions
    
    def get_most_recent_subscription_by_user_id(self, user_id: int) -> Optional[Subscription]:
        """
        Get the most recent subscription for a user (by created_at).
        
        Args:
            user_id: User's internal ID
            
        Returns:
            Optional[Subscription]: Most recent subscription if found, None otherwise
        """
        return self.db.query(Subscription).filter(
            Subscription.user_id == user_id
        ).order_by(Subscription.created_at.desc()).first()
    
    def get_free_plan_subscription_by_user_id(self, user_id: int) -> Optional[Subscription]:
        """
        Get free plan subscription for a specific user.
        
        Args:
            user_id: User's internal ID
            
        Returns:
            Optional[Subscription]: Free plan subscription if found, None otherwise
        """
        from app.models.subscription_plan import SubscriptionPlan
        return self.db.query(Subscription).join(SubscriptionPlan).filter(
            Subscription.user_id == user_id,
            SubscriptionPlan.name.ilike('Free')
        ).first()
    
    def get_subscriptions_by_plan_name(self, plan_name: str) -> List[Subscription]:
        """
        Get all subscriptions for a specific plan name.
        
        Args:
            plan_name: Plan name to filter by
            
        Returns:
            List[Subscription]: List of subscriptions for the plan
        """
        from app.models.subscription_plan import SubscriptionPlan
        return self.db.query(Subscription).join(SubscriptionPlan).filter(
            SubscriptionPlan.name.ilike(plan_name)
        ).all()

