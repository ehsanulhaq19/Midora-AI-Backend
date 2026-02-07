"""
Unit tests for report services.

Tests the report generation, data fetching, and HTML generation functionality.
"""

import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, AsyncMock
from sqlalchemy.orm import Session

from app.services.reports.user_growth_report_service import UserGrowthReportService
from app.services.reports.subscription_revenue_report_service import SubscriptionRevenueReportService
from app.services.reports.ai_usage_report_service import AiUsageReportService
from app.services.reports.base_report_service import BaseReportService
from app.models import User, Subscription, Payment, QueryUsage


@pytest.fixture
def mock_db():
    """
    Create a mock database session for testing.
    """
    return Mock(spec=Session)


@pytest.fixture
def date_range():
    """
    Create a standard date range for testing.
    """
    end_date = datetime.now()
    start_date = end_date - timedelta(days=30)
    return start_date, end_date


class TestUserGrowthReportService:
    """
    Tests for UserGrowthReportService.
    """

    @pytest.mark.asyncio
    async def test_generate_report_data(self, mock_db, date_range):
        """
        Test user growth report data generation.
        """
        start_date, end_date = date_range
        
        mock_db.query.return_value.filter.return_value.scalar.return_value = 100

        service = UserGrowthReportService(mock_db)
        result = await service.generate_report_data(start_date, end_date)

        assert "summary" in result
        assert "tables" in result
        assert "date_range_start" in result
        assert "date_range_end" in result
        assert result["summary"]["new_users"] == 100

    def test_format_label(self, mock_db):
        """
        Test label formatting for report titles.
        """
        service = UserGrowthReportService(mock_db)
        
        assert service._format_label("user_growth") == "User Growth"
        assert service._format_label("active_vs_inactive_users") == "Active Vs Inactive Users"
        assert service._format_label("test") == "Test"


class TestSubscriptionRevenueReportService:
    """
    Tests for SubscriptionRevenueReportService.
    """

    @pytest.mark.asyncio
    async def test_generate_report_data(self, mock_db, date_range):
        """
        Test subscription revenue report data generation.
        """
        start_date, end_date = date_range
        
        query_mock = Mock()
        query_mock.filter.return_value.scalar.return_value = 1000.0
        mock_db.query.return_value = query_mock

        service = SubscriptionRevenueReportService(mock_db)
        result = await service.generate_report_data(start_date, end_date)

        assert "summary" in result
        assert "tables" in result
        assert "total_revenue" in result["summary"]


class TestAiUsageReportService:
    """
    Tests for AiUsageReportService.
    """

    @pytest.mark.asyncio
    async def test_generate_report_data(self, mock_db, date_range):
        """
        Test AI usage report data generation.
        """
        start_date, end_date = date_range
        
        mock_db.query.return_value.filter.return_value.scalar.return_value = 50000

        service = AiUsageReportService(mock_db)
        result = await service.generate_report_data(start_date, end_date)

        assert "summary" in result
        assert "tables" in result
        assert "total_queries" in result["summary"]


class TestBaseReportService:
    """
    Tests for BaseReportService.
    """

    def test_encode_logo_to_base64(self, tmp_path):
        """
        Test logo encoding to base64.
        """
        test_file = tmp_path / "test.svg"
        test_file.write_text("<svg></svg>")

        result = BaseReportService.encode_logo_to_base64(str(test_file))

        assert result is not None
        assert result.startswith("data:image/svg+xml;base64,")

    def test_encode_logo_nonexistent_file(self):
        """
        Test encoding a nonexistent file returns None.
        """
        result = BaseReportService.encode_logo_to_base64("/nonexistent/file.svg")

        assert result is None

    def test_generate_summary_html(self, mock_db):
        """
        Test HTML generation for summary statistics.
        """
        service = UserGrowthReportService(mock_db)
        
        summary = {
            "total_users": 1000,
            "active_users": 800,
            "verified_users": 650
        }

        html = service._generate_summary_html(summary)

        assert "total_users" in html
        assert "active_users" in html
        assert "verified_users" in html
        assert "1000" in html
        assert "800" in html
        assert "650" in html

    def test_generate_table_html(self, mock_db):
        """
        Test HTML generation for data tables.
        """
        service = UserGrowthReportService(mock_db)
        
        table_data = {
            "title": "User Statistics",
            "headers": ["Date", "New Users", "Total Users"],
            "rows": [
                ["2024-01-01", "10", "100"],
                ["2024-01-02", "15", "115"],
                ["2024-01-03", "12", "127"]
            ]
        }

        html = service._generate_table_html(table_data)

        assert "User Statistics" in html
        assert "Date" in html
        assert "New Users" in html
        assert "2024-01-01" in html

    def test_generate_html_content(self, mock_db):
        """
        Test complete HTML content generation.
        """
        service = UserGrowthReportService(mock_db)
        
        report_data = {
            "summary": {"total_users": 1000},
            "tables": [
                {
                    "title": "Test Table",
                    "headers": ["Col1", "Col2"],
                    "rows": [["A", "B"]]
                }
            ],
            "date_range_start": "2024-01-01",
            "date_range_end": "2024-01-31"
        }

        html = service.generate_html(
            report_name="Test Report",
            report_type="user_growth",
            report_sub_type="user_growth",
            report_data=report_data
        )

        assert "Test Report" in html
        assert "Midora AI" in html
        assert "Test Table" in html
        assert "1000" in html


@pytest.mark.asyncio
async def test_user_growth_report_daily_data(mock_db, date_range):
    """
    Test daily growth data collection.
    """
    start_date, end_date = date_range
    
    query_mock = Mock()
    query_mock.filter.return_value.scalar.return_value = 5
    mock_db.query.return_value = query_mock

    service = UserGrowthReportService(mock_db)
    daily_data = service._get_daily_growth(start_date, end_date)

    assert isinstance(daily_data, list)
    assert len(daily_data) > 0
    assert len(daily_data[0]) == 4

