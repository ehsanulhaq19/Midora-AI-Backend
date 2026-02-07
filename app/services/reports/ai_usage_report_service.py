"""
AI Usage Report Service

Generates reports on AI model usage, tokens, and consumption patterns.
"""

from datetime import datetime
from typing import Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models import QueryUsage, AiModel, User, STATUS_SUCCESS
from app.services.reports.base_report_service import BaseReportService


class AiUsageReportService(BaseReportService):
    """
    Service for generating AI usage reports.
    
    Tracks total tokens, requests, model usage, and user consumption patterns.
    """

    def __init__(self, db: Session):
        """
        Initialize the AI Usage Report Service.
        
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
        Generate AI usage report data.
        
        Args:
            date_range_start (datetime): Start date for report
            date_range_end (datetime): End date for report
            
        Returns:
            Dict[str, Any]: Report data with summary and tables
        """
        total_queries = self.db.query(func.count(QueryUsage.id)).filter(
            QueryUsage.created_at >= date_range_start,
            QueryUsage.created_at <= date_range_end,
            QueryUsage.status == STATUS_SUCCESS
        ).scalar() or 0

        total_input_tokens = self.db.query(func.sum(QueryUsage.input_tokens_count)).filter(
            QueryUsage.created_at >= date_range_start,
            QueryUsage.created_at <= date_range_end,
            QueryUsage.status == STATUS_SUCCESS
        ).scalar() or 0

        total_output_tokens = self.db.query(func.sum(QueryUsage.output_tokens_count)).filter(
            QueryUsage.created_at >= date_range_start,
            QueryUsage.created_at <= date_range_end,
            QueryUsage.status == STATUS_SUCCESS
        ).scalar() or 0

        total_cost = self.db.query(func.sum(QueryUsage.total_cost)).filter(
            QueryUsage.created_at >= date_range_start,
            QueryUsage.created_at <= date_range_end,
            QueryUsage.status == STATUS_SUCCESS
        ).scalar() or 0.0

        model_wise_usage = self._get_model_wise_usage(date_range_start, date_range_end)
        top_users = self._get_top_users(date_range_start, date_range_end)

        summary = {
            "total_queries": total_queries,
            "total_input_tokens": int(total_input_tokens),
            "total_output_tokens": int(total_output_tokens),
            "total_cost": f"${float(total_cost):.2f}"
        }

        tables = [
            {
                "title": "Model-wise Usage Statistics",
                "headers": ["Model", "Requests", "Input Tokens", "Output Tokens", "Cost"],
                "rows": model_wise_usage
            },
            {
                "title": "Top 10 Users by Usage",
                "headers": ["User", "Requests", "Input Tokens", "Output Tokens", "Cost"],
                "rows": top_users
            }
        ]

        return {
            "summary": summary,
            "tables": tables,
            "date_range_start": date_range_start.strftime("%B %d, %Y"),
            "date_range_end": date_range_end.strftime("%B %d, %Y")
        }

    def _get_model_wise_usage(self, start_date: datetime, end_date: datetime):
        """
        Get usage breakdown by AI model.
        
        Args:
            start_date (datetime): Start date
            end_date (datetime): End date
            
        Returns:
            list: List of usage data by model
        """
        model_data = self.db.query(
            AiModel.model_name,
            func.count(QueryUsage.id).label("request_count"),
            func.sum(QueryUsage.input_tokens_count).label("total_input"),
            func.sum(QueryUsage.output_tokens_count).label("total_output"),
            func.sum(QueryUsage.total_cost).label("total_cost")
        ).join(QueryUsage, AiModel.id == QueryUsage.ai_model_id).filter(
            QueryUsage.created_at >= start_date,
            QueryUsage.created_at <= end_date,
            QueryUsage.status == STATUS_SUCCESS
        ).group_by(AiModel.model_name).all()

        usage_data = []
        for model in model_data:
            usage_data.append([
                model.model_name,
                str(model.request_count or 0),
                str(int(model.total_input or 0)),
                str(int(model.total_output or 0)),
                f"${float(model.total_cost or 0):.2f}"
            ])

        return usage_data

    def _get_top_users(self, start_date: datetime, end_date: datetime):
        """
        Get top users by usage.
        
        Args:
            start_date (datetime): Start date
            end_date (datetime): End date
            
        Returns:
            list: List of top user usage data
        """
        user_data = self.db.query(
            User.email,
            func.count(QueryUsage.id).label("request_count"),
            func.sum(QueryUsage.input_tokens_count).label("total_input"),
            func.sum(QueryUsage.output_tokens_count).label("total_output"),
            func.sum(QueryUsage.total_cost).label("total_cost")
        ).join(QueryUsage, User.id == QueryUsage.user_id).filter(
            QueryUsage.created_at >= start_date,
            QueryUsage.created_at <= end_date,
            QueryUsage.status == STATUS_SUCCESS
        ).group_by(User.id, User.email).order_by(
            func.sum(QueryUsage.total_cost).desc()
        ).limit(10).all()

        usage_data = []
        for user in user_data:
            usage_data.append([
                user.email,
                str(user.request_count or 0),
                str(int(user.total_input or 0)),
                str(int(user.total_output or 0)),
                f"${float(user.total_cost or 0):.2f}"
            ])

        return usage_data

