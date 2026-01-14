from datetime import datetime
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from app.repositories.analytics_repository import AnalyticsRepository
from app.utils.response_handler import create_error_response
from app.constants.error_types import ERROR_INTERNAL_SERVER_ERROR


class AnalyticsService:
    """
    Service class for analytics operations.
    
    This service handles all business logic for analytics and metrics,
    delegating database operations to the analytics repository.
    """
    
    def __init__(self, db: Session):
        """
        Initialize AnalyticsService with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.analytics_repo = AnalyticsRepository(db)

    def get_analytics_metrics(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Get comprehensive analytics metrics for the specified date range.
        
        If no date range is provided, returns all-time metrics.
        
        Args:
            start_date: Optional start datetime for date range filtering
            end_date: Optional end datetime for date range filtering
            
        Returns:
            Dict containing analytics metrics with success flag
        """
        try:
            if start_date and end_date:
                total_users = self.analytics_repo.get_total_users_by_date_range(start_date, end_date)
                active_users = self.analytics_repo.get_active_users_by_date_range(start_date, end_date)
                total_queries = self.analytics_repo.get_total_queries_by_date_range(start_date, end_date)
                active_subscriptions = self.analytics_repo.get_active_subscriptions_by_date_range(start_date, end_date)
            else:
                total_users = self.analytics_repo.get_total_users()
                active_users = self.analytics_repo.get_active_users()
                total_queries = self.analytics_repo.get_total_queries()
                active_subscriptions = self.analytics_repo.get_total_active_subscriptions()

            return {
                "success": True,
                "data": {
                    "total_users": total_users,
                    "active_users": active_users,
                    "total_queries": total_queries,
                    "active_subscriptions": active_subscriptions,
                    "date_range": {
                        "start_date": start_date.isoformat() if start_date else None,
                        "end_date": end_date.isoformat() if end_date else None
                    }
                }
            }
        except Exception as e:
            return create_error_response(
                error_type=ERROR_INTERNAL_SERVER_ERROR,
                custom_message=f"Failed to fetch analytics metrics: {str(e)}",
                error_id="GET_ANALYTICS_001"
            )

    def get_user_metrics(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Get detailed user metrics for the specified date range.
        
        Args:
            start_date: Optional start datetime for date range filtering
            end_date: Optional end datetime for date range filtering
            
        Returns:
            Dict containing user metrics
        """
        try:
            if start_date and end_date:
                total_users = self.analytics_repo.get_total_users_by_date_range(start_date, end_date)
                active_users = self.analytics_repo.get_active_users_by_date_range(start_date, end_date)
                verified_users = self.analytics_repo.get_verified_users_by_date_range(start_date, end_date)
            else:
                total_users = self.analytics_repo.get_total_users()
                active_users = self.analytics_repo.get_active_users()
                verified_users = self.analytics_repo.get_verified_users()

            return {
                "success": True,
                "data": {
                    "total_users": total_users,
                    "active_users": active_users,
                    "verified_users": verified_users,
                    "inactive_users": total_users - active_users,
                    "date_range": {
                        "start_date": start_date.isoformat() if start_date else None,
                        "end_date": end_date.isoformat() if end_date else None
                    }
                }
            }
        except Exception as e:
            return create_error_response(
                error_type=ERROR_INTERNAL_SERVER_ERROR,
                custom_message=f"Failed to fetch user metrics: {str(e)}",
                error_id="GET_USER_METRICS_001"
            )

    def get_query_metrics(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Get detailed query usage metrics for the specified date range.
        
        Args:
            start_date: Optional start datetime for date range filtering
            end_date: Optional end datetime for date range filtering
            
        Returns:
            Dict containing query metrics
        """
        try:
            if start_date and end_date:
                total_queries = self.analytics_repo.get_total_queries_by_date_range(start_date, end_date)
                successful_queries = self.analytics_repo.get_successful_queries_by_date_range(start_date, end_date)
            else:
                total_queries = self.analytics_repo.get_total_queries()
                successful_queries = self.analytics_repo.get_successful_queries()

            failed_queries = total_queries - successful_queries
            success_rate = (successful_queries / total_queries * 100) if total_queries > 0 else 0

            return {
                "success": True,
                "data": {
                    "total_queries": total_queries,
                    "successful_queries": successful_queries,
                    "failed_queries": failed_queries,
                    "success_rate": round(success_rate, 2),
                    "date_range": {
                        "start_date": start_date.isoformat() if start_date else None,
                        "end_date": end_date.isoformat() if end_date else None
                    }
                }
            }
        except Exception as e:
            return create_error_response(
                error_type=ERROR_INTERNAL_SERVER_ERROR,
                custom_message=f"Failed to fetch query metrics: {str(e)}",
                error_id="GET_QUERY_METRICS_001"
            )

    def get_subscription_metrics(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Get detailed subscription metrics for the specified date range.
        
        Args:
            start_date: Optional start datetime for date range filtering
            end_date: Optional end datetime for date range filtering
            
        Returns:
            Dict containing subscription metrics
        """
        try:
            if start_date and end_date:
                active_subscriptions = self.analytics_repo.get_active_subscriptions_by_date_range(start_date, end_date)
            else:
                active_subscriptions = self.analytics_repo.get_total_active_subscriptions()

            all_active_subscriptions = self.analytics_repo.get_all_active_subscriptions_count()
            trialing_subscriptions = self.analytics_repo.get_trialing_subscriptions()
            canceled_subscriptions = self.analytics_repo.get_canceled_subscriptions()
            paused_subscriptions = self.analytics_repo.get_paused_subscriptions()

            return {
                "success": True,
                "data": {
                    "active_subscriptions": active_subscriptions,
                    "all_active_subscriptions": all_active_subscriptions,
                    "trialing_subscriptions": trialing_subscriptions,
                    "canceled_subscriptions": canceled_subscriptions,
                    "paused_subscriptions": paused_subscriptions,
                    "date_range": {
                        "start_date": start_date.isoformat() if start_date else None,
                        "end_date": end_date.isoformat() if end_date else None
                    }
                }
            }
        except Exception as e:
            return create_error_response(
                error_type=ERROR_INTERNAL_SERVER_ERROR,
                custom_message=f"Failed to fetch subscription metrics: {str(e)}",
                error_id="GET_SUBSCRIPTION_METRICS_001"
            )

