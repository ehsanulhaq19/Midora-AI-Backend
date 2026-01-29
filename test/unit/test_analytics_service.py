"""
Unit tests for analytics service.

This module tests the analytics service functionality including metrics calculation,
date range filtering, and database operation coordination.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.services.analytics_service import AnalyticsService
from app.repositories.analytics_repository import AnalyticsRepository
from app.constants.error_types import ERROR_INTERNAL_SERVER_ERROR


class TestAnalyticsService:
    """Test cases for AnalyticsService."""

    @pytest.fixture
    def mock_db(self):
        """Create a mock database session."""
        return Mock(spec=Session)

    @pytest.fixture
    def mock_repository(self):
        """Create a mock analytics repository."""
        return Mock(spec=AnalyticsRepository)

    @pytest.fixture
    def service(self, mock_db):
        """Create an AnalyticsService instance with mock database."""
        return AnalyticsService(mock_db)

    @pytest.fixture
    def sample_dates(self):
        """Provide sample date range for testing."""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30)
        return start_date, end_date

    def test_init(self, mock_db):
        """Test AnalyticsService initialization."""
        service = AnalyticsService(mock_db)
        assert service.db == mock_db
        assert service.analytics_repo is not None

    def test_get_analytics_metrics_all_time(self, service, mock_repository):
        """Test getting all-time analytics metrics."""
        service.analytics_repo = mock_repository
        mock_repository.get_total_users.return_value = 150
        mock_repository.get_active_users.return_value = 120
        mock_repository.get_total_queries.return_value = 5000
        mock_repository.get_total_active_subscriptions.return_value = 85

        result = service.get_analytics_metrics()

        assert result["success"] is True
        assert result["data"]["total_users"] == 150
        assert result["data"]["active_users"] == 120
        assert result["data"]["total_queries"] == 5000
        assert result["data"]["active_subscriptions"] == 85
        assert result["data"]["date_range"]["start_date"] is None
        assert result["data"]["date_range"]["end_date"] is None

    def test_get_analytics_metrics_with_date_range(self, service, mock_repository, sample_dates):
        """Test getting analytics metrics with date range."""
        service.analytics_repo = mock_repository
        start_date, end_date = sample_dates
        
        mock_repository.get_total_users_by_date_range.return_value = 50
        mock_repository.get_active_users_by_date_range.return_value = 40
        mock_repository.get_total_queries_by_date_range.return_value = 1000
        mock_repository.get_active_subscriptions_by_date_range.return_value = 25

        result = service.get_analytics_metrics(start_date, end_date)

        assert result["success"] is True
        assert result["data"]["total_users"] == 50
        assert result["data"]["active_users"] == 40
        assert result["data"]["total_queries"] == 1000
        assert result["data"]["active_subscriptions"] == 25
        assert result["data"]["date_range"]["start_date"] is not None
        assert result["data"]["date_range"]["end_date"] is not None

    def test_get_analytics_metrics_exception(self, service, mock_repository):
        """Test analytics metrics with exception."""
        service.analytics_repo = mock_repository
        mock_repository.get_total_users.side_effect = Exception("Database error")

        result = service.get_analytics_metrics()

        assert result["success"] is False
        assert result["error_type"] == ERROR_INTERNAL_SERVER_ERROR
        assert "Failed to fetch analytics metrics" in result["error_message"]

    def test_get_user_metrics_all_time(self, service, mock_repository):
        """Test getting all-time user metrics."""
        service.analytics_repo = mock_repository
        mock_repository.get_total_users.return_value = 150
        mock_repository.get_active_users.return_value = 120
        mock_repository.get_verified_users.return_value = 100

        result = service.get_user_metrics()

        assert result["success"] is True
        assert result["data"]["total_users"] == 150
        assert result["data"]["active_users"] == 120
        assert result["data"]["verified_users"] == 100
        assert result["data"]["inactive_users"] == 30

    def test_get_user_metrics_with_date_range(self, service, mock_repository, sample_dates):
        """Test getting user metrics with date range."""
        service.analytics_repo = mock_repository
        start_date, end_date = sample_dates
        
        mock_repository.get_total_users_by_date_range.return_value = 50
        mock_repository.get_active_users_by_date_range.return_value = 40
        mock_repository.get_verified_users_by_date_range.return_value = 35

        result = service.get_user_metrics(start_date, end_date)

        assert result["success"] is True
        assert result["data"]["total_users"] == 50
        assert result["data"]["active_users"] == 40
        assert result["data"]["verified_users"] == 35
        assert result["data"]["inactive_users"] == 10

    def test_get_user_metrics_exception(self, service, mock_repository):
        """Test user metrics with exception."""
        service.analytics_repo = mock_repository
        mock_repository.get_total_users.side_effect = Exception("Database error")

        result = service.get_user_metrics()

        assert result["success"] is False
        assert result["error_type"] == ERROR_INTERNAL_SERVER_ERROR
        assert "Failed to fetch user metrics" in result["error_message"]

    def test_get_query_metrics_all_time(self, service, mock_repository):
        """Test getting all-time query metrics."""
        service.analytics_repo = mock_repository
        mock_repository.get_total_queries.return_value = 5000
        mock_repository.get_successful_queries.return_value = 4750

        result = service.get_query_metrics()

        assert result["success"] is True
        assert result["data"]["total_queries"] == 5000
        assert result["data"]["successful_queries"] == 4750
        assert result["data"]["failed_queries"] == 250
        assert result["data"]["success_rate"] == 95.0

    def test_get_query_metrics_zero_queries(self, service, mock_repository):
        """Test getting query metrics with zero queries."""
        service.analytics_repo = mock_repository
        mock_repository.get_total_queries.return_value = 0
        mock_repository.get_successful_queries.return_value = 0

        result = service.get_query_metrics()

        assert result["success"] is True
        assert result["data"]["total_queries"] == 0
        assert result["data"]["successful_queries"] == 0
        assert result["data"]["failed_queries"] == 0
        assert result["data"]["success_rate"] == 0

    def test_get_query_metrics_with_date_range(self, service, mock_repository, sample_dates):
        """Test getting query metrics with date range."""
        service.analytics_repo = mock_repository
        start_date, end_date = sample_dates
        
        mock_repository.get_total_queries_by_date_range.return_value = 1000
        mock_repository.get_successful_queries_by_date_range.return_value = 950

        result = service.get_query_metrics(start_date, end_date)

        assert result["success"] is True
        assert result["data"]["total_queries"] == 1000
        assert result["data"]["successful_queries"] == 950
        assert result["data"]["failed_queries"] == 50
        assert result["data"]["success_rate"] == 95.0

    def test_get_subscription_metrics_all_time(self, service, mock_repository):
        """Test getting all-time subscription metrics."""
        service.analytics_repo = mock_repository
        mock_repository.get_total_active_subscriptions.return_value = 85
        mock_repository.get_all_active_subscriptions_count.return_value = 90
        mock_repository.get_trialing_subscriptions.return_value = 20
        mock_repository.get_canceled_subscriptions.return_value = 15
        mock_repository.get_paused_subscriptions.return_value = 5

        result = service.get_subscription_metrics()

        assert result["success"] is True
        assert result["data"]["active_subscriptions"] == 85
        assert result["data"]["all_active_subscriptions"] == 90
        assert result["data"]["trialing_subscriptions"] == 20
        assert result["data"]["canceled_subscriptions"] == 15
        assert result["data"]["paused_subscriptions"] == 5

    def test_get_subscription_metrics_with_date_range(self, service, mock_repository, sample_dates):
        """Test getting subscription metrics with date range."""
        service.analytics_repo = mock_repository
        start_date, end_date = sample_dates
        
        mock_repository.get_active_subscriptions_by_date_range.return_value = 25

        result = service.get_subscription_metrics(start_date, end_date)

        assert result["success"] is True
        assert result["data"]["active_subscriptions"] == 25

    def test_get_subscription_metrics_exception(self, service, mock_repository):
        """Test subscription metrics with exception."""
        service.analytics_repo = mock_repository
        mock_repository.get_total_active_subscriptions.side_effect = Exception("Database error")

        result = service.get_subscription_metrics()

        assert result["success"] is False
        assert result["error_type"] == ERROR_INTERNAL_SERVER_ERROR
        assert "Failed to fetch subscription metrics" in result["error_message"]

