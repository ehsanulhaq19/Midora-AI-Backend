"""
Subscription Revenue Report Service

Generates reports on subscription metrics and revenue aggregation.
"""

from datetime import datetime, timedelta
from typing import Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models import Subscription, Payment, SubscriptionPlan, SubscriptionStatus
from app.services.reports.base_report_service import BaseReportService


class SubscriptionRevenueReportService(BaseReportService):
    """
    Service for generating subscription revenue reports.
    
    Tracks active, new, renewed, cancelled, and expired subscriptions,
    as well as revenue metrics.
    """

    def __init__(self, db: Session):
        """
        Initialize the Subscription Revenue Report Service.
        
        Args:
            db (Session): Database session
        """
        super().__init__()
        self.db = db

    async def generate_report_data(
        self,
        date_range_start: datetime,
        date_range_end: datetime
    ) -> Dict[str, Any]:
        """
        Generate subscription revenue report data.
        
        Args:
            date_range_start (datetime): Start date for report
            date_range_end (datetime): End date for report
            
        Returns:
            Dict[str, Any]: Report data with summary and tables
        """
        active_subscriptions = self.db.query(func.count(Subscription.id)).filter(
            Subscription.status == SubscriptionStatus.ACTIVE
        ).scalar() or 0

        new_subscriptions = self.db.query(func.count(Subscription.id)).filter(
            Subscription.created_at >= date_range_start,
            Subscription.created_at <= date_range_end
        ).scalar() or 0

        cancelled_subscriptions = self.db.query(func.count(Subscription.id)).filter(
            Subscription.status == SubscriptionStatus.CANCELED,
            Subscription.canceled_at >= date_range_start,
            Subscription.canceled_at <= date_range_end
        ).scalar() or 0

        total_revenue = self.db.query(func.sum(Payment.amount)).filter(
            Payment.status == "succeeded",
            Payment.created_at >= date_range_start,
            Payment.created_at <= date_range_end
        ).scalar() or 0.0

        revenue_by_plan = self._get_revenue_by_plan(date_range_start, date_range_end)

        summary = {
            "active_subscriptions": active_subscriptions,
            "new_subscriptions": new_subscriptions,
            "cancelled_subscriptions": cancelled_subscriptions,
            "total_revenue": f"${float(total_revenue):.2f}"
        }

        tables = [
            {
                "title": "Revenue by Subscription Plan",
                "headers": ["Plan Name", "Active Count", "Revenue", "Average Value"],
                "rows": revenue_by_plan
            }
        ]

        return {
            "summary": summary,
            "tables": tables,
            "date_range_start": date_range_start.strftime("%B %d, %Y"),
            "date_range_end": date_range_end.strftime("%B %d, %Y")
        }

    def _get_revenue_by_plan(self, start_date: datetime, end_date: datetime):
        """
        Get revenue breakdown by subscription plan.
        
        Args:
            start_date (datetime): Start date
            end_date (datetime): End date
            
        Returns:
            list: List of revenue data by plan
        """
        plans = self.db.query(SubscriptionPlan).all()
        revenue_data = []

        for plan in plans:
            active_count = self.db.query(func.count(Subscription.id)).filter(
                Subscription.plan_id == plan.id,
                Subscription.status == SubscriptionStatus.ACTIVE
            ).scalar() or 0

            revenue = self.db.query(func.sum(Payment.amount)).filter(
                Payment.subscription_id.in_(
                    self.db.query(Subscription.id).filter(
                        Subscription.plan_id == plan.id
                    )
                ),
                Payment.status == "succeeded",
                Payment.created_at >= start_date,
                Payment.created_at <= end_date
            ).scalar() or 0.0

            avg_value = revenue / active_count if active_count > 0 else 0

            revenue_data.append([
                plan.name,
                str(active_count),
                f"${float(revenue):.2f}",
                f"${float(avg_value):.2f}"
            ])

        return revenue_data

