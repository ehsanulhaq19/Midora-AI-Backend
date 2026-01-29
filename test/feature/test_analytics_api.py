"""
Feature tests for analytics API endpoints.

This module tests the complete analytics API functionality including
authentication, authorization, and data retrieval for both overall and user-specific metrics.
"""

import pytest
from unittest.mock import Mock, patch
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app.main import app
from app.services.auth_service import AuthService
from app.services.analytics_service import AnalyticsService

client = TestClient(app)


class TestAnalyticsAPI:
    """Test cases for analytics API endpoints."""

    @pytest.fixture
    def mock_auth_service(self):
        """Create a mock auth service."""
        return Mock(spec=AuthService)

    @pytest.fixture
    def mock_analytics_service(self):
        """Create a mock analytics service."""
        return Mock(spec=AnalyticsService)

    @pytest.fixture
    def valid_admin_token(self):
        """Create a valid admin JWT token."""
        return "valid_admin_token"

    @pytest.fixture
    def invalid_token(self):
        """Create an invalid JWT token."""
        return "invalid_token"

    @pytest.fixture
    def sample_admin_data(self):
        """Sample admin data for testing."""
        return {
            "id": 1,
            "uuid": "admin-uuid-123",
            "email": "admin@example.com",
            "user_type": "admin"
        }

    @pytest.fixture
    def sample_analytics_response(self):
        """Sample analytics response data."""
        return {
            "success": True,
            "data": {
                "overall_metrics": {
                    "total_users": 150,
                    "active_users": 120,
                    "total_queries": 5000,
                    "active_subscriptions": 85,
                    "date_range": {
                        "start_date": None,
                        "end_date": None
                    }
                },
                "query_metrics": {
                    "total_queries": 5000,
                    "successful_queries": 4750,
                    "failed_queries": 250,
                    "success_rate": 95.0,
                    "date_range": {
                        "start_date": None,
                        "end_date": None
                    }
                },
                "subscription_metrics": {
                    "active_subscriptions": 85,
                    "all_active_subscriptions": 90,
                    "trialing_subscriptions": 20,
                    "canceled_subscriptions": 15,
                    "paused_subscriptions": 5,
                    "date_range": {
                        "start_date": None,
                        "end_date": None
                    }
                }
            }
        }

    @pytest.fixture
    def sample_user_metrics_response(self):
        """Sample user metrics response data."""
        return {
            "success": True,
            "data": {
                "total_users": 150,
                "active_users": 120,
                "verified_users": 100,
                "inactive_users": 30,
                "date_range": {
                    "start_date": None,
                    "end_date": None
                }
            }
        }

    def test_get_analytics_without_auth_header(self):
        """Test GET /analytics without authentication header."""
        response = client.get("/api/v1/admin/analytics")
        
        assert response.status_code == 403
        assert response.json()["success"] is False

    def test_get_user_metrics_without_auth_header(self):
        """Test GET /analytics/user-metrics without authentication header."""
        response = client.get("/api/v1/admin/analytics/user-metrics")
        
        assert response.status_code == 403
        assert response.json()["success"] is False

    @patch('app.routes.v1.admin.analytics_routes.AuthService')
    @patch('app.routes.v1.admin.analytics_routes.AnalyticsService')
    def test_get_analytics_admin_success(self, mock_analytics_service_class, mock_auth_service_class, 
                                       sample_analytics_response, valid_admin_token, sample_admin_data):
        """Test successful GET /analytics with admin credentials."""
        mock_auth_service_instance = Mock()
        mock_auth_service_class.return_value = mock_auth_service_instance
        mock_auth_service_instance.require_admin_access.return_value = sample_admin_data

        mock_analytics_service_instance = Mock()
        mock_analytics_service_class.return_value = mock_analytics_service_instance
        mock_analytics_service_instance.get_analytics_metrics.return_value = {
            "success": True,
            "data": sample_analytics_response["data"]["overall_metrics"]
        }
        mock_analytics_service_instance.get_query_metrics.return_value = {
            "success": True,
            "data": sample_analytics_response["data"]["query_metrics"]
        }
        mock_analytics_service_instance.get_subscription_metrics.return_value = {
            "success": True,
            "data": sample_analytics_response["data"]["subscription_metrics"]
        }

        response = client.get(
            "/api/v1/admin/analytics",
            headers={"Authorization": f"Bearer {valid_admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "overall_metrics" in data["data"]
        assert "query_metrics" in data["data"]
        assert "subscription_metrics" in data["data"]

    @patch('app.routes.v1.admin.analytics_routes.AuthService')
    def test_get_analytics_non_admin_forbidden(self, mock_auth_service_class, valid_admin_token):
        """Test GET /analytics with non-admin user."""
        mock_auth_service_instance = Mock()
        mock_auth_service_class.return_value = mock_auth_service_instance
        mock_auth_service_instance.require_admin_access.return_value = None

        response = client.get(
            "/api/v1/admin/analytics",
            headers={"Authorization": f"Bearer {valid_admin_token}"}
        )

        assert response.status_code == 401
        data = response.json()
        assert data["success"] is False
        assert "Admin access required" in data["error_message"]

    @patch('app.routes.v1.admin.analytics_routes.AuthService')
    @patch('app.routes.v1.admin.analytics_routes.AnalyticsService')
    def test_get_user_metrics_admin_success(self, mock_analytics_service_class, mock_auth_service_class,
                                          sample_user_metrics_response, valid_admin_token, sample_admin_data):
        """Test successful GET /analytics/user-metrics with admin credentials."""
        mock_auth_service_instance = Mock()
        mock_auth_service_class.return_value = mock_auth_service_instance
        mock_auth_service_instance.require_admin_access.return_value = sample_admin_data

        mock_analytics_service_instance = Mock()
        mock_analytics_service_class.return_value = mock_analytics_service_instance
        mock_analytics_service_instance.get_user_metrics.return_value = sample_user_metrics_response

        response = client.get(
            "/api/v1/admin/analytics/user-metrics",
            headers={"Authorization": f"Bearer {valid_admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["total_users"] == 150
        assert data["data"]["active_users"] == 120
        assert data["data"]["verified_users"] == 100
        assert data["data"]["inactive_users"] == 30

    @patch('app.routes.v1.admin.analytics_routes.AuthService')
    def test_get_user_metrics_non_admin_forbidden(self, mock_auth_service_class, valid_admin_token):
        """Test GET /analytics/user-metrics with non-admin user."""
        mock_auth_service_instance = Mock()
        mock_auth_service_class.return_value = mock_auth_service_instance
        mock_auth_service_instance.require_admin_access.return_value = None

        response = client.get(
            "/api/v1/admin/analytics/user-metrics",
            headers={"Authorization": f"Bearer {valid_admin_token}"}
        )

        assert response.status_code == 401
        data = response.json()
        assert data["success"] is False
        assert "Admin access required" in data["error_message"]

    @patch('app.routes.v1.admin.analytics_routes.AuthService')
    @patch('app.routes.v1.admin.analytics_routes.AnalyticsService')
    def test_get_analytics_with_date_range(self, mock_analytics_service_class, mock_auth_service_class,
                                         valid_admin_token, sample_admin_data):
        """Test GET /analytics with date range parameters."""
        mock_auth_service_instance = Mock()
        mock_auth_service_class.return_value = mock_auth_service_instance
        mock_auth_service_instance.require_admin_access.return_value = sample_admin_data

        mock_analytics_service_instance = Mock()
        mock_analytics_service_class.return_value = mock_analytics_service_instance
        mock_analytics_service_instance.get_analytics_metrics.return_value = {
            "success": True,
            "data": {"total_users": 50}
        }
        mock_analytics_service_instance.get_query_metrics.return_value = {
            "success": True,
            "data": {"total_queries": 1000}
        }
        mock_analytics_service_instance.get_subscription_metrics.return_value = {
            "success": True,
            "data": {"active_subscriptions": 25}
        }

        response = client.get(
            "/api/v1/admin/analytics?start_date=2024-01-01&end_date=2024-01-31",
            headers={"Authorization": f"Bearer {valid_admin_token}"}
        )

        assert response.status_code == 200

    @patch('app.routes.v1.admin.analytics_routes.AuthService')
    @patch('app.routes.v1.admin.analytics_routes.AnalyticsService')
    def test_get_analytics_invalid_date_format(self, mock_analytics_service_class, mock_auth_service_class,
                                             valid_admin_token, sample_admin_data):
        """Test GET /analytics with invalid date format."""
        mock_auth_service_instance = Mock()
        mock_auth_service_class.return_value = mock_auth_service_instance
        mock_auth_service_instance.require_admin_access.return_value = sample_admin_data

        response = client.get(
            "/api/v1/admin/analytics?start_date=invalid-date",
            headers={"Authorization": f"Bearer {valid_admin_token}"}
        )

        assert response.status_code == 400
        data = response.json()
        assert data["success"] is False
        assert "Invalid date format" in data["error_message"]

    @patch('app.routes.v1.admin.analytics_routes.AuthService')
    @patch('app.routes.v1.admin.analytics_routes.AnalyticsService')
    def test_get_user_metrics_with_date_range(self, mock_analytics_service_class, mock_auth_service_class,
                                            valid_admin_token, sample_admin_data):
        """Test GET /analytics/user-metrics with date range parameters."""
        mock_auth_service_instance = Mock()
        mock_auth_service_class.return_value = mock_auth_service_instance
        mock_auth_service_instance.require_admin_access.return_value = sample_admin_data

        mock_analytics_service_instance = Mock()
        mock_analytics_service_class.return_value = mock_analytics_service_instance
        mock_analytics_service_instance.get_user_metrics.return_value = {
            "success": True,
            "data": {
                "total_users": 50,
                "active_users": 40,
                "verified_users": 35,
                "inactive_users": 10,
                "date_range": {
                    "start_date": "2024-01-01T00:00:00",
                    "end_date": "2024-01-31T23:59:59"
                }
            }
        }

        response = client.get(
            "/api/v1/admin/analytics/user-metrics?start_date=2024-01-01&end_date=2024-01-31",
            headers={"Authorization": f"Bearer {valid_admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["total_users"] == 50

    @patch('app.routes.v1.admin.analytics_routes.AuthService')
    @patch('app.routes.v1.admin.analytics_routes.AnalyticsService')
    def test_get_user_metrics_invalid_date_format(self, mock_analytics_service_class, mock_auth_service_class,
                                                 valid_admin_token, sample_admin_data):
        """Test GET /analytics/user-metrics with invalid date format."""
        mock_auth_service_instance = Mock()
        mock_auth_service_class.return_value = mock_auth_service_instance
        mock_auth_service_instance.require_admin_access.return_value = sample_admin_data

        response = client.get(
            "/api/v1/admin/analytics/user-metrics?start_date=not-a-date",
            headers={"Authorization": f"Bearer {valid_admin_token}"}
        )

        assert response.status_code == 400
        data = response.json()
        assert data["success"] is False
        assert "Invalid date format" in data["error_message"]

