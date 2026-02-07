"""
User Growth Report Service

Generates reports on new, active, churned, and reactivated users grouped by time interval.
"""

from datetime import datetime, timedelta
from typing import Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models import User, Subscription
from app.services.reports.base_report_service import BaseReportService


class UserGrowthReportService(BaseReportService):
    """
    Service for generating user growth reports.
    
    Tracks new users, active users, churned users, and reactivated users
    over specified time intervals.
    """

    def __init__(self, db: Session):
        """
        Initialize the User Growth Report Service.
        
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
        Generate user growth report data.
        
        Args:
            date_range_start (datetime): Start date for report
            date_range_end (datetime): End date for report
            
        Returns:
            Dict[str, Any]: Report data with summary and tables
        """
        new_users_count = self.db.query(func.count(User.id)).filter(
            User.created_at >= date_range_start,
            User.created_at <= date_range_end
        ).scalar() or 0

        active_users_count = self.db.query(func.count(User.id)).filter(
            User.is_active == True,
            User.created_at <= date_range_end
        ).scalar() or 0

        verified_users_count = self.db.query(func.count(User.id)).filter(
            User.is_verified == True,
            User.created_at <= date_range_end
        ).scalar() or 0

        total_users = self.db.query(func.count(User.id)).scalar() or 0

        daily_growth = self._get_daily_growth(date_range_start, date_range_end)

        summary = {
            "new_users": new_users_count,
            "active_users": active_users_count,
            "verified_users": verified_users_count,
            "total_users": total_users
        }

        tables = [
            {
                "title": "Daily User Growth",
                "headers": ["Date", "New Users", "Total Active", "Verified Users"],
                "rows": daily_growth
            }
        ]

        return {
            "summary": summary,
            "tables": tables,
            "date_range_start": date_range_start.strftime("%B %d, %Y"),
            "date_range_end": date_range_end.strftime("%B %d, %Y")
        }

    def _get_daily_growth(self, start_date: datetime, end_date: datetime):
        """
        Get daily user growth statistics.
        
        Args:
            start_date (datetime): Start date
            end_date (datetime): End date
            
        Returns:
            list: List of daily statistics
        """
        daily_data = []
        current_date = start_date.date()
        end_date_obj = end_date.date()

        while current_date <= end_date_obj:
            next_date = current_date + timedelta(days=1)

            new_users = self.db.query(func.count(User.id)).filter(
                func.date(User.created_at) == current_date
            ).scalar() or 0

            active_users = self.db.query(func.count(User.id)).filter(
                User.is_active == True,
                User.created_at <= datetime.combine(current_date, datetime.max.time())
            ).scalar() or 0

            verified_users = self.db.query(func.count(User.id)).filter(
                User.is_verified == True,
                User.created_at <= datetime.combine(current_date, datetime.max.time())
            ).scalar() or 0

            daily_data.append([
                current_date.strftime("%B %d, %Y"),
                str(new_users),
                str(active_users),
                str(verified_users)
            ])

            current_date = next_date

        return daily_data

