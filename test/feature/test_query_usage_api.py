"""
Feature tests for query usage API endpoints.

This module tests the complete query usage API functionality including
authentication, authorization, and data retrieval.
"""

import pytest
from unittest.mock import Mock, patch
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app.main import app
from app.services.auth_service import AuthService
from app.services.query_usage_service import QueryUsageService
from app.models.query_usage import (
    STATUS_PENDING, STATUS_SUCCESS, STATUS_FAILURE, STATUS_DECLINED,
    MODEL_SELECTION_AUTO, MODEL_SELECTION_MANUAL
)

client = TestClient(app)


class TestQueryUsageAPI:
    """Test cases for query usage API endpoints."""

    @pytest.fixture
    def mock_auth_service(self):
        """Create a mock auth service."""
        return Mock(spec=AuthService)

    @pytest.fixture
    def mock_query_usage_service(self):
        """Create a mock query usage service."""
        return Mock(spec=QueryUsageService)

    @pytest.fixture
    def valid_user_token(self):
        """Create a valid user JWT token."""
        # This would be a real JWT token for testing
        return "valid_user_token"

    @pytest.fixture
    def valid_admin_token(self):
        """Create a valid admin JWT token."""
        # This would be a real JWT token for testing
        return "valid_admin_token"

    @pytest.fixture
    def invalid_token(self):
        """Create an invalid JWT token."""
        return "invalid_token"

    @pytest.fixture
    def sample_user_data(self):
        """Sample user data for testing."""
        return {
            "id": 1,
            "uuid": "user-uuid-123",
            "email": "test@example.com",
            "user_type": "user"
        }

    @pytest.fixture
    def sample_admin_data(self):
        """Sample admin data for testing."""
        return {
            "id": 2,
            "uuid": "admin-uuid-456",
            "email": "admin@example.com",
            "user_type": "admin"
        }

    @pytest.fixture
    def sample_query_usage_data(self):
        """Sample query usage data for testing."""
        return {
            "uuid": "usage-uuid-123",
            "encoded_uuid": "encoded-usage-uuid-123",
            "user_id": "user-uuid-123",
            "input_message_id": "input-msg-uuid",
            "output_message_id": "output-msg-uuid",
            "input_tokens_count": 150,
            "output_tokens_count": 300,
            "extra_input_tokens_count": 0,
            "extra_output_tokens_count": 0,
            "status": "success",
            "selected_model": "gpt-3.5-turbo",
            "selected_provider": "OpenAI",
            "query_category": "general",
            "model_selection_type": "auto",
            "ai_model_id": 1,
            "cost": 0.0009,
            "credits": 0.0009,
            "extra_cost": 0.0,
            "extra_credits": 0.0,
            "total_cost": 0.0009,
            "total_credits": 0.0009,
            "created_at": "2024-01-01T12:00:00Z",
            "updated_at": "2024-01-01T12:00:00Z"
        }

    def test_get_user_query_usages_success(self, mock_auth_service, mock_query_usage_service, 
                                          valid_user_token, sample_user_data, sample_query_usage_data):
        """Test successful retrieval of user query usage records."""
        with patch('app.routes.v1.query_usage_routes.AuthService') as mock_auth_class:
            mock_auth_class.return_value = mock_auth_service
            mock_auth_service.require_admin_or_user_access.return_value = sample_user_data
            
            with patch('app.routes.v1.query_usage_routes.QueryUsageService') as mock_service_class:
                mock_service_class.return_value = mock_query_usage_service
                mock_query_usage_service.get_query_usages_by_user.return_value = {
                    "success": True,
                    "data": [sample_query_usage_data],
                    "total": 1,
                    "page": 1,
                    "limit": 20,
                    "total_pages": 1,
                    "message": "Retrieved 1 query usage records for user"
                }
                
                response = client.get(
                    "/v1/query-usage/user/user-uuid-123",
                    headers={"Authorization": f"Bearer {valid_user_token}"},
                    params={"page": 1, "limit": 20}
                )
                
                assert response.status_code == 200
                data = response.json()
                assert data["success"] is True
                assert len(data["data"]) == 1
                assert data["total"] == 1
                assert data["page"] == 1
                assert data["limit"] == 20
                assert data["total_pages"] == 1

    def test_get_user_query_usages_unauthorized(self, invalid_token):
        """Test query usage retrieval without authentication."""
        response = client.get(
            "/v1/query-usage/user/user-uuid-123",
            headers={"Authorization": f"Bearer {invalid_token}"}
        )
        
        assert response.status_code == 403
        data = response.json()
        assert data["success"] is False
        assert "UNAUTHORIZED" in data["error"]["type"]

    def test_get_user_query_usages_access_denied(self, mock_auth_service, valid_user_token, sample_user_data):
        """Test query usage retrieval when user tries to access another user's data."""
        with patch('app.routes.v1.query_usage_routes.AuthService') as mock_auth_class:
            mock_auth_class.return_value = mock_auth_service
            mock_auth_service.require_admin_or_user_access.return_value = sample_user_data
            
            # User trying to access different user's data
            response = client.get(
                "/v1/query-usage/user/different-user-uuid",
                headers={"Authorization": f"Bearer {valid_user_token}"}
            )
            
            assert response.status_code == 403
            data = response.json()
            assert data["success"] is False
            assert "DATA_ACCESS_DENIED" in data["error"]["type"]

    def test_get_user_query_usages_admin_access(self, mock_auth_service, mock_query_usage_service,
                                               valid_admin_token, sample_admin_data, sample_query_usage_data):
        """Test admin accessing any user's query usage records."""
        with patch('app.routes.v1.query_usage_routes.AuthService') as mock_auth_class:
            mock_auth_class.return_value = mock_auth_service
            mock_auth_service.require_admin_or_user_access.return_value = sample_admin_data
            
            with patch('app.routes.v1.query_usage_routes.QueryUsageService') as mock_service_class:
                mock_service_class.return_value = mock_query_usage_service
                mock_query_usage_service.get_query_usages_by_user.return_value = {
                    "success": True,
                    "data": [sample_query_usage_data],
                    "total": 1,
                    "page": 1,
                    "limit": 20,
                    "total_pages": 1,
                    "message": "Retrieved 1 query usage records for user"
                }
                
                # Admin accessing any user's data
                response = client.get(
                    "/v1/query-usage/user/any-user-uuid",
                    headers={"Authorization": f"Bearer {valid_admin_token}"}
                )
                
                assert response.status_code == 200
                data = response.json()
                assert data["success"] is True

    def test_get_user_query_usages_pagination(self, mock_auth_service, mock_query_usage_service,
                                             valid_user_token, sample_user_data):
        """Test query usage retrieval with pagination."""
        with patch('app.routes.v1.query_usage_routes.AuthService') as mock_auth_class:
            mock_auth_class.return_value = mock_auth_service
            mock_auth_service.require_admin_or_user_access.return_value = sample_user_data
            
            with patch('app.routes.v1.query_usage_routes.QueryUsageService') as mock_service_class:
                mock_service_class.return_value = mock_query_usage_service
                mock_query_usage_service.get_query_usages_by_user.return_value = {
                    "success": True,
                    "data": [],
                    "total": 0,
                    "page": 2,
                    "limit": 10,
                    "total_pages": 0,
                    "message": "Retrieved 0 query usage records for user"
                }
                
                response = client.get(
                    "/v1/query-usage/user/user-uuid-123",
                    headers={"Authorization": f"Bearer {valid_user_token}"},
                    params={"page": 2, "limit": 10}
                )
                
                assert response.status_code == 200
                data = response.json()
                assert data["page"] == 2
                assert data["limit"] == 10

    def test_get_user_query_usage_statistics_success(self, mock_auth_service, mock_query_usage_service,
                                                    valid_user_token, sample_user_data):
        """Test successful retrieval of user query usage statistics."""
        with patch('app.routes.v1.query_usage_routes.AuthService') as mock_auth_class:
            mock_auth_class.return_value = mock_auth_service
            mock_auth_service.require_admin_or_user_access.return_value = sample_user_data
            
            with patch('app.routes.v1.query_usage_routes.QueryUsageService') as mock_service_class:
                mock_service_class.return_value = mock_query_usage_service
                mock_query_usage_service.get_query_usage_statistics.return_value = {
                    "success": True,
                    "data": {
                        "total_queries": 150,
                        "successful_queries": 140,
                        "failed_queries": 8,
                        "declined_queries": 2,
                        "total_input_tokens": 15000,
                        "total_output_tokens": 45000,
                        "total_cost": 0.0125,
                        "total_credits": 0.0125,
                        "average_tokens_per_query": 400.0
                    },
                    "message": "Retrieved statistics for 150 query usage records"
                }
                
                response = client.get(
                    "/v1/query-usage/user/user-uuid-123/statistics",
                    headers={"Authorization": f"Bearer {valid_user_token}"}
                )
                
                assert response.status_code == 200
                data = response.json()
                assert data["success"] is True
                assert data["data"]["total_queries"] == 150
                assert data["data"]["successful_queries"] == 140
                assert data["data"]["failed_queries"] == 8
                assert data["data"]["declined_queries"] == 2
                assert data["data"]["total_input_tokens"] == 15000
                assert data["data"]["total_output_tokens"] == 45000
                assert data["data"]["total_cost"] == 0.0125
                assert data["data"]["total_credits"] == 0.0125
                assert data["data"]["average_tokens_per_query"] == 400.0

    def test_get_user_query_usage_statistics_unauthorized(self, invalid_token):
        """Test query usage statistics retrieval without authentication."""
        response = client.get(
            "/v1/query-usage/user/user-uuid-123/statistics",
            headers={"Authorization": f"Bearer {invalid_token}"}
        )
        
        assert response.status_code == 403
        data = response.json()
        assert data["success"] is False
        assert "UNAUTHORIZED" in data["error"]["type"]

    def test_get_user_query_usage_statistics_access_denied(self, mock_auth_service, valid_user_token, sample_user_data):
        """Test query usage statistics retrieval when user tries to access another user's data."""
        with patch('app.routes.v1.query_usage_routes.AuthService') as mock_auth_class:
            mock_auth_class.return_value = mock_auth_service
            mock_auth_service.require_admin_or_user_access.return_value = sample_user_data
            
            # User trying to access different user's statistics
            response = client.get(
                "/v1/query-usage/user/different-user-uuid/statistics",
                headers={"Authorization": f"Bearer {valid_user_token}"}
            )
            
            assert response.status_code == 403
            data = response.json()
            assert data["success"] is False
            assert "DATA_ACCESS_DENIED" in data["error"]["type"]

    def test_get_user_query_usage_statistics_empty(self, mock_auth_service, mock_query_usage_service,
                                                  valid_user_token, sample_user_data):
        """Test query usage statistics when user has no records."""
        with patch('app.routes.v1.query_usage_routes.AuthService') as mock_auth_class:
            mock_auth_class.return_value = mock_auth_service
            mock_auth_service.require_admin_or_user_access.return_value = sample_user_data
            
            with patch('app.routes.v1.query_usage_routes.QueryUsageService') as mock_service_class:
                mock_service_class.return_value = mock_query_usage_service
                mock_query_usage_service.get_query_usage_statistics.return_value = {
                    "success": True,
                    "data": {
                        "total_queries": 0,
                        "successful_queries": 0,
                        "failed_queries": 0,
                        "declined_queries": 0,
                        "total_input_tokens": 0,
                        "total_output_tokens": 0,
                        "total_cost": 0.0,
                        "total_credits": 0.0,
                        "average_tokens_per_query": 0.0
                    },
                    "message": "No query usage records found for user"
                }
                
                response = client.get(
                    "/v1/query-usage/user/user-uuid-123/statistics",
                    headers={"Authorization": f"Bearer {valid_user_token}"}
                )
                
                assert response.status_code == 200
                data = response.json()
                assert data["success"] is True
                assert data["data"]["total_queries"] == 0
                assert data["data"]["total_cost"] == 0.0
                assert data["data"]["total_credits"] == 0.0

    def test_query_usage_service_error_handling(self, mock_auth_service, valid_user_token, sample_user_data):
        """Test error handling when query usage service fails."""
        with patch('app.routes.v1.query_usage_routes.AuthService') as mock_auth_class:
            mock_auth_class.return_value = mock_auth_service
            mock_auth_service.require_admin_or_user_access.return_value = sample_user_data
            
            with patch('app.routes.v1.query_usage_routes.QueryUsageService') as mock_service_class:
                mock_service = Mock()
                mock_service_class.return_value = mock_service
                mock_service.get_query_usages_by_user.return_value = {
                    "success": False,
                    "error": {
                        "type": "INTERNAL_SERVER_ERROR",
                        "message": "Database connection failed",
                        "status_code": 500,
                        "error_id": "QUERY_USAGE_001"
                    }
                }
                
                response = client.get(
                    "/v1/query-usage/user/user-uuid-123",
                    headers={"Authorization": f"Bearer {valid_user_token}"}
                )
                
                assert response.status_code == 500
                data = response.json()
                assert data["success"] is False
                assert "INTERNAL_SERVER_ERROR" in data["error"]["type"]

    def test_invalid_pagination_parameters(self, mock_auth_service, valid_user_token, sample_user_data):
        """Test query usage retrieval with invalid pagination parameters."""
        with patch('app.routes.v1.query_usage_routes.AuthService') as mock_auth_class:
            mock_auth_class.return_value = mock_auth_service
            mock_auth_service.require_admin_or_user_access.return_value = sample_user_data
            
            # Test with invalid page number
            response = client.get(
                "/v1/query-usage/user/user-uuid-123",
                headers={"Authorization": f"Bearer {valid_user_token}"},
                params={"page": 0, "limit": 20}
            )
            
            assert response.status_code == 422  # Validation error
            
            # Test with invalid limit
            response = client.get(
                "/v1/query-usage/user/user-uuid-123",
                headers={"Authorization": f"Bearer {valid_user_token}"},
                params={"page": 1, "limit": 0}
            )
            
            assert response.status_code == 422  # Validation error

    def test_missing_authorization_header(self):
        """Test query usage endpoints without authorization header."""
        response = client.get("/v1/query-usage/user/user-uuid-123")
        assert response.status_code == 403
        
        response = client.get("/v1/query-usage/user/user-uuid-123/statistics")
        assert response.status_code == 403

    def test_invalid_uuid_format(self, mock_auth_service, valid_user_token, sample_user_data):
        """Test query usage endpoints with invalid UUID format."""
        with patch('app.routes.v1.query_usage_routes.AuthService') as mock_auth_class:
            mock_auth_class.return_value = mock_auth_service
            mock_auth_service.require_admin_or_user_access.return_value = sample_user_data
            
            # Test with invalid UUID format
            response = client.get(
                "/v1/query-usage/user/invalid-uuid-format",
                headers={"Authorization": f"Bearer {valid_user_token}"}
            )
            
            # The service should handle invalid UUIDs gracefully
            assert response.status_code in [200, 400, 404]


class TestQueryUsageIntegration:
    """Integration tests for query usage functionality."""

    def test_query_usage_creation_in_ai_generation(self):
        """Test that query usage records are created during AI content generation."""
        # This test would verify the integration between AI content generation
        # and query usage tracking
        pass

    def test_query_usage_with_real_database(self):
        """Test query usage functionality with real database operations."""
        # This test would use a real test database to verify the complete flow
        pass
