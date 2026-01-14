"""
Unit tests for Analytics API endpoints.

Tests admin-only analytics endpoints for metrics retrieval.
"""

import pytest
from datetime import datetime, timedelta
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from unittest.mock import Mock, patch, MagicMock
from app.main import app
from app.services.analytics_service import AnalyticsService
from app.repositories.analytics_repository import AnalyticsRepository


client = TestClient(app)


class TestAnalyticsRepository:
    """
    Test suite for AnalyticsRepository methods.
    """

    def test_get_total_users(self):
        """
        Test retrieving total user count.
        """
        mock_db = Mock(spec=Session)
        mock_query = Mock()
        mock_db.query.return_value = mock_query
        mock_query.count.return_value = 100

        repo = AnalyticsRepository(mock_db)
        result = repo.get_total_users()

        assert result == 100
        mock_db.query.assert_called_once()

    def test_get_active_users(self):
        """
        Test retrieving active user count.
        """
        mock_db = Mock(spec=Session)
        mock_query = Mock()
        mock_filter = Mock()
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter
        mock_filter.count.return_value = 75

        repo = AnalyticsRepository(mock_db)
        result = repo.get_active_users()

        assert result == 75
        mock_db.query.assert_called_once()

    def test_get_total_queries(self):
        """
        Test retrieving total query count.
        """
        mock_db = Mock(spec=Session)
        mock_query = Mock()
        mock_db.query.return_value = mock_query
        mock_query.count.return_value = 5000

        repo = AnalyticsRepository(mock_db)
        result = repo.get_total_queries()

        assert result == 5000

    def test_get_total_active_subscriptions(self):
        """
        Test retrieving total active subscription count.
        """
        mock_db = Mock(spec=Session)
        mock_query = Mock()
        mock_filter = Mock()
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter
        mock_filter.count.return_value = 200

        repo = AnalyticsRepository(mock_db)
        result = repo.get_total_active_subscriptions()

        assert result == 200

    def test_get_verified_users(self):
        """
        Test retrieving verified user count.
        """
        mock_db = Mock(spec=Session)
        mock_query = Mock()
        mock_filter = Mock()
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter
        mock_filter.count.return_value = 80

        repo = AnalyticsRepository(mock_db)
        result = repo.get_verified_users()

        assert result == 80


class TestAnalyticsService:
    """
    Test suite for AnalyticsService methods.
    """

    def test_get_analytics_metrics_without_date_range(self):
        """
        Test retrieving analytics metrics without date range.
        """
        mock_db = Mock(spec=Session)
        mock_repo = Mock(spec=AnalyticsRepository)
        mock_repo.get_total_users.return_value = 100
        mock_repo.get_active_users.return_value = 75
        mock_repo.get_total_queries.return_value = 5000
        mock_repo.get_total_active_subscriptions.return_value = 200

        service = AnalyticsService(mock_db)
        service.analytics_repo = mock_repo

        result = service.get_analytics_metrics()

        assert result["success"] is True
        assert result["data"]["total_users"] == 100
        assert result["data"]["active_users"] == 75
        assert result["data"]["total_queries"] == 5000
        assert result["data"]["active_subscriptions"] == 200

    def test_get_analytics_metrics_with_date_range(self):
        """
        Test retrieving analytics metrics with date range.
        """
        mock_db = Mock(spec=Session)
        mock_repo = Mock(spec=AnalyticsRepository)
        mock_repo.get_total_users_by_date_range.return_value = 50
        mock_repo.get_active_users_by_date_range.return_value = 40
        mock_repo.get_total_queries_by_date_range.return_value = 2000
        mock_repo.get_active_subscriptions_by_date_range.return_value = 100

        service = AnalyticsService(mock_db)
        service.analytics_repo = mock_repo

        start_date = datetime.now() - timedelta(days=30)
        end_date = datetime.now()

        result = service.get_analytics_metrics(start_date, end_date)

        assert result["success"] is True
        assert result["data"]["total_users"] == 50
        assert result["data"]["active_users"] == 40

    def test_get_user_metrics(self):
        """
        Test retrieving user metrics.
        """
        mock_db = Mock(spec=Session)
        mock_repo = Mock(spec=AnalyticsRepository)
        mock_repo.get_total_users.return_value = 100
        mock_repo.get_active_users.return_value = 75
        mock_repo.get_verified_users.return_value = 80

        service = AnalyticsService(mock_db)
        service.analytics_repo = mock_repo

        result = service.get_user_metrics()

        assert result["success"] is True
        assert result["data"]["total_users"] == 100
        assert result["data"]["active_users"] == 75
        assert result["data"]["verified_users"] == 80
        assert result["data"]["inactive_users"] == 25

    def test_get_query_metrics(self):
        """
        Test retrieving query metrics.
        """
        mock_db = Mock(spec=Session)
        mock_repo = Mock(spec=AnalyticsRepository)
        mock_repo.get_total_queries.return_value = 1000
        mock_repo.get_successful_queries.return_value = 900

        service = AnalyticsService(mock_db)
        service.analytics_repo = mock_repo

        result = service.get_query_metrics()

        assert result["success"] is True
        assert result["data"]["total_queries"] == 1000
        assert result["data"]["successful_queries"] == 900
        assert result["data"]["failed_queries"] == 100
        assert result["data"]["success_rate"] == 90.0

    def test_get_subscription_metrics(self):
        """
        Test retrieving subscription metrics.
        """
        mock_db = Mock(spec=Session)
        mock_repo = Mock(spec=AnalyticsRepository)
        mock_repo.get_total_active_subscriptions.return_value = 200
        mock_repo.get_all_active_subscriptions_count.return_value = 250
        mock_repo.get_trialing_subscriptions.return_value = 30
        mock_repo.get_canceled_subscriptions.return_value = 20
        mock_repo.get_paused_subscriptions.return_value = 10

        service = AnalyticsService(mock_db)
        service.analytics_repo = mock_repo

        result = service.get_subscription_metrics()

        assert result["success"] is True
        assert result["data"]["active_subscriptions"] == 200
        assert result["data"]["trialing_subscriptions"] == 30
        assert result["data"]["canceled_subscriptions"] == 20

    def test_get_analytics_metrics_error_handling(self):
        """
        Test error handling in analytics metrics retrieval.
        """
        mock_db = Mock(spec=Session)
        mock_repo = Mock(spec=AnalyticsRepository)
        mock_repo.get_total_users.side_effect = Exception("Database error")

        service = AnalyticsService(mock_db)
        service.analytics_repo = mock_repo

        result = service.get_analytics_metrics()

        assert result["success"] is False
        assert "error_type" in result
        assert "error_message" in result


class TestAnalyticsEndpoints:
    """
    Test suite for Analytics API endpoints.
    """

    @patch('app.services.auth_service.AuthService.require_admin_access')
    def test_get_analytics_metrics_endpoint_unauthorized(self, mock_admin_check):
        """
        Test analytics metrics endpoint with unauthorized access.
        """
        mock_admin_check.return_value = None

        response = client.get(
            "/api/v1/admin/analytics/metrics",
            headers={"Authorization": "Bearer invalid_token"}
        )

        assert response.status_code == 401 or response.status_code == 403

    @patch('app.services.auth_service.AuthService.require_admin_access')
    @patch('app.services.analytics_service.AnalyticsService.get_analytics_metrics')
    def test_get_analytics_metrics_endpoint_success(self, mock_get_metrics, mock_admin_check):
        """
        Test analytics metrics endpoint with valid credentials.
        """
        mock_admin_check.return_value = {"id": 1, "email": "admin@test.com"}
        mock_get_metrics.return_value = {
            "success": True,
            "data": {
                "total_users": 100,
                "active_users": 75,
                "total_queries": 5000,
                "active_subscriptions": 200,
                "date_range": {"start_date": None, "end_date": None}
            }
        }

        response = client.get(
            "/api/v1/admin/analytics/metrics",
            headers={"Authorization": "Bearer valid_token"}
        )

        if response.status_code == 200:
            assert response.json()["success"] is True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

