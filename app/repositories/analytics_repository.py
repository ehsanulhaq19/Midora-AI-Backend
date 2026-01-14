from sqlalchemy.orm import Session
from sqlalchemy import and_
from app.models.user import User
from app.models.query_usage import QueryUsage
from app.models.subscription import Subscription, SubscriptionStatus
from datetime import datetime
from typing import Optional


class AnalyticsRepository:
    """
    Repository class for analytics-related database operations.
    
    This repository handles all database interactions for analytics,
    including aggregations and metrics calculations.
    """
    
    def __init__(self, db: Session):
        """
        Initialize AnalyticsRepository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db

    def get_total_users(self) -> int:
        """
        Get total count of all users in the system.
        
        Returns:
            int: Total count of users
        """
        return self.db.query(User).count()

    def get_total_users_by_date_range(
        self, 
        start_date: datetime, 
        end_date: datetime
    ) -> int:
        """
        Get count of users created within a date range.
        
        Args:
            start_date: Start datetime (inclusive)
            end_date: End datetime (inclusive)
            
        Returns:
            int: Count of users created in the date range
        """
        return self.db.query(User).filter(
            and_(
                User.created_at >= start_date,
                User.created_at <= end_date
            )
        ).count()

    def get_active_users(self) -> int:
        """
        Get total count of active users (is_active = True and not deleted).
        
        Returns:
            int: Count of active users
        """
        return self.db.query(User).filter(
            and_(
                User.is_active == True,
                User.deleted_at == None
            )
        ).count()

    def get_active_users_by_date_range(
        self, 
        start_date: datetime, 
        end_date: datetime
    ) -> int:
        """
        Get count of active users created within a date range.
        
        Args:
            start_date: Start datetime (inclusive)
            end_date: End datetime (inclusive)
            
        Returns:
            int: Count of active users created in the date range
        """
        return self.db.query(User).filter(
            and_(
                User.is_active == True,
                User.deleted_at == None,
                User.created_at >= start_date,
                User.created_at <= end_date
            )
        ).count()

    def get_total_queries(self) -> int:
        """
        Get total count of all queries.
        
        Returns:
            int: Total count of queries
        """
        return self.db.query(QueryUsage).count()

    def get_total_queries_by_date_range(
        self, 
        start_date: datetime, 
        end_date: datetime
    ) -> int:
        """
        Get count of queries created within a date range.
        
        Args:
            start_date: Start datetime (inclusive)
            end_date: End datetime (inclusive)
            
        Returns:
            int: Count of queries created in the date range
        """
        return self.db.query(QueryUsage).filter(
            and_(
                QueryUsage.created_at >= start_date,
                QueryUsage.created_at <= end_date
            )
        ).count()

    def get_successful_queries(self) -> int:
        """
        Get total count of successful queries (status = STATUS_SUCCESS).
        
        Returns:
            int: Count of successful queries
        """
        from app.models.query_usage import STATUS_SUCCESS
        return self.db.query(QueryUsage).filter(
            QueryUsage.status == STATUS_SUCCESS
        ).count()

    def get_successful_queries_by_date_range(
        self, 
        start_date: datetime, 
        end_date: datetime
    ) -> int:
        """
        Get count of successful queries within a date range.
        
        Args:
            start_date: Start datetime (inclusive)
            end_date: End datetime (inclusive)
            
        Returns:
            int: Count of successful queries in the date range
        """
        from app.models.query_usage import STATUS_SUCCESS
        return self.db.query(QueryUsage).filter(
            and_(
                QueryUsage.status == STATUS_SUCCESS,
                QueryUsage.created_at >= start_date,
                QueryUsage.created_at <= end_date
            )
        ).count()

    def get_total_active_subscriptions(self) -> int:
        """
        Get total count of active subscriptions (status = ACTIVE).
        
        Returns:
            int: Count of active subscriptions
        """
        return self.db.query(Subscription).filter(
            Subscription.status == SubscriptionStatus.ACTIVE
        ).count()

    def get_active_subscriptions_by_date_range(
        self, 
        start_date: datetime, 
        end_date: datetime
    ) -> int:
        """
        Get count of active subscriptions created within a date range.
        
        Args:
            start_date: Start datetime (inclusive)
            end_date: End datetime (inclusive)
            
        Returns:
            int: Count of active subscriptions in the date range
        """
        return self.db.query(Subscription).filter(
            and_(
                Subscription.status == SubscriptionStatus.ACTIVE,
                Subscription.created_at >= start_date,
                Subscription.created_at <= end_date
            )
        ).count()

    def get_all_active_subscriptions_count(self) -> int:
        """
        Get total count of all active and future-complete subscriptions.
        
        Returns:
            int: Count of active and future-complete subscriptions
        """
        return self.db.query(Subscription).filter(
            Subscription.status.in_([
                SubscriptionStatus.ACTIVE,
                SubscriptionStatus.FUTURE_COMPLETE
            ])
        ).count()

    def get_trialing_subscriptions(self) -> int:
        """
        Get total count of trialing subscriptions.
        
        Returns:
            int: Count of trialing subscriptions
        """
        return self.db.query(Subscription).filter(
            Subscription.status == SubscriptionStatus.TRIALING
        ).count()

    def get_canceled_subscriptions(self) -> int:
        """
        Get total count of canceled subscriptions.
        
        Returns:
            int: Count of canceled subscriptions
        """
        return self.db.query(Subscription).filter(
            Subscription.status == SubscriptionStatus.CANCELED
        ).count()

    def get_paused_subscriptions(self) -> int:
        """
        Get total count of paused subscriptions.
        
        Returns:
            int: Count of paused subscriptions
        """
        return self.db.query(Subscription).filter(
            Subscription.status == SubscriptionStatus.PAUSED
        ).count()

    def get_verified_users(self) -> int:
        """
        Get total count of verified users.
        
        Returns:
            int: Count of verified users
        """
        return self.db.query(User).filter(
            User.is_verified == True
        ).count()

    def get_verified_users_by_date_range(
        self, 
        start_date: datetime, 
        end_date: datetime
    ) -> int:
        """
        Get count of verified users created within a date range.
        
        Args:
            start_date: Start datetime (inclusive)
            end_date: End datetime (inclusive)
            
        Returns:
            int: Count of verified users in the date range
        """
        return self.db.query(User).filter(
            and_(
                User.is_verified == True,
                User.created_at >= start_date,
                User.created_at <= end_date
            )
        ).count()

