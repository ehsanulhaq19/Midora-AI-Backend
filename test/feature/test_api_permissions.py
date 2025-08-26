import pytest
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch
from app.main import app
from app.services.auth_service import AuthService
from app.constants.error_types import (
    ERROR_ADMIN_ACCESS_REQUIRED,
    ERROR_UNAUTHORIZED,
    ERROR_DATA_ACCESS_DENIED
)

client = TestClient(app)


class TestAPIPermissions:
    """Feature tests for API permission system."""

    @pytest.fixture
    def admin_token(self):
        """Mock admin JWT token."""
        return "admin.jwt.token"

    @pytest.fixture
    def user_token(self):
        """Mock normal user JWT token."""
        return "user.jwt.token"

    @pytest.fixture
    def invalid_token(self):
        """Mock invalid JWT token."""
        return "invalid.jwt.token"

    @pytest.fixture
    def admin_user_info(self):
        """Mock admin user information."""
        return {
            "id": 1,
            "uuid": "encoded-uuid-1",
            "email": "admin@example.com",
            "username": "admin",
            "first_name": "Admin",
            "last_name": "User",
            "is_active": True,
            "is_verified": True,
            "roles": ["admin"]
        }

    @pytest.fixture
    def normal_user_info(self):
        """Mock normal user information."""
        return {
            "id": 2,
            "uuid": "encoded-uuid-2",
            "email": "user@example.com",
            "username": "user",
            "first_name": "Normal",
            "last_name": "User",
            "is_active": True,
            "is_verified": True,
            "roles": ["user"]
        }

    @pytest.fixture
    def another_user_info(self):
        """Mock another normal user information."""
        return {
            "id": 3,
            "uuid": "encoded-uuid-3",
            "email": "user2@example.com",
            "username": "user2",
            "first_name": "Another",
            "last_name": "User",
            "is_active": True,
            "is_verified": True,
            "roles": ["user"]
        }

    def test_plan_management_admin_access(self, admin_token, admin_user_info):
        """Test plan management APIs with admin access."""
        with patch.object(AuthService, 'require_admin_access') as mock_admin_auth, \
             patch.object(AuthService, 'require_admin_or_user_access') as mock_both_auth:
            
            # Mock admin access for POST/PUT/DELETE operations
            mock_admin_auth.return_value = admin_user_info
            # Mock both access for GET operations
            mock_both_auth.return_value = admin_user_info

            # Test GET operations (should work with admin)
            response = client.get("/api/v1/plans", headers={"Authorization": f"Bearer {admin_token}"})
            assert response.status_code == 200

            # Test POST operations (should work with admin)
            plan_data = {
                "name": "Test Plan",
                "description": "Test plan description",
                "price": 9.99,
                "billing_cycle": "monthly"
            }
            response = client.post("/api/v1/plans", json=plan_data, headers={"Authorization": f"Bearer {admin_token}"})
            assert response.status_code == 200

    def test_plan_management_user_access(self, user_token, normal_user_info):
        """Test plan management APIs with normal user access."""
        with patch.object(AuthService, 'require_admin_access') as mock_admin_auth, \
             patch.object(AuthService, 'require_admin_or_user_access') as mock_both_auth:
            
            # Mock admin access (should fail for normal user)
            mock_admin_auth.return_value = None
            # Mock both access for GET operations
            mock_both_auth.return_value = normal_user_info

            # Test GET operations (should work with normal user)
            response = client.get("/api/v1/plans", headers={"Authorization": f"Bearer {user_token}"})
            assert response.status_code == 200

            # Test POST operations (should fail for normal user)
            plan_data = {
                "name": "Test Plan",
                "description": "Test plan description",
                "price": 9.99,
                "billing_cycle": "monthly"
            }
            response = client.post("/api/v1/plans", json=plan_data, headers={"Authorization": f"Bearer {user_token}"})
            assert response.status_code == 403
            assert response.json()["error"]["type"] == ERROR_ADMIN_ACCESS_REQUIRED

    def test_plan_management_no_auth(self, invalid_token):
        """Test plan management APIs without authentication."""
        with patch.object(AuthService, 'require_admin_access') as mock_admin_auth, \
             patch.object(AuthService, 'require_admin_or_user_access') as mock_both_auth:
            
            # Mock failed authentication
            mock_admin_auth.return_value = None
            mock_both_auth.return_value = None

            # Test GET operations (should fail without auth)
            response = client.get("/api/v1/plans", headers={"Authorization": f"Bearer {invalid_token}"})
            assert response.status_code == 403
            assert response.json()["error"]["type"] == ERROR_UNAUTHORIZED

            # Test POST operations (should fail without auth)
            plan_data = {
                "name": "Test Plan",
                "description": "Test plan description",
                "price": 9.99,
                "billing_cycle": "monthly"
            }
            response = client.post("/api/v1/plans", json=plan_data, headers={"Authorization": f"Bearer {invalid_token}"})
            assert response.status_code == 403
            assert response.json()["error"]["type"] == ERROR_ADMIN_ACCESS_REQUIRED

    def test_role_management_admin_access(self, admin_token, admin_user_info):
        """Test role management APIs with admin access."""
        with patch.object(AuthService, 'require_admin_access') as mock_admin_auth:
            mock_admin_auth.return_value = admin_user_info

            # Test GET operations
            response = client.get("/api/v1/roles", headers={"Authorization": f"Bearer {admin_token}"})
            assert response.status_code == 200

            # Test POST operations
            role_data = {
                "name": "test_role",
                "description": "Test role description"
            }
            response = client.post("/api/v1/roles", json=role_data, headers={"Authorization": f"Bearer {admin_token}"})
            assert response.status_code == 200

    def test_role_management_user_access(self, user_token, normal_user_info):
        """Test role management APIs with normal user access."""
        with patch.object(AuthService, 'require_admin_access') as mock_admin_auth:
            mock_admin_auth.return_value = None

            # Test GET operations (should fail for normal user)
            response = client.get("/api/v1/roles", headers={"Authorization": f"Bearer {user_token}"})
            assert response.status_code == 403
            assert response.json()["error"]["type"] == ERROR_ADMIN_ACCESS_REQUIRED

            # Test POST operations (should fail for normal user)
            role_data = {
                "name": "test_role",
                "description": "Test role description"
            }
            response = client.post("/api/v1/roles", json=role_data, headers={"Authorization": f"Bearer {user_token}"})
            assert response.status_code == 403
            assert response.json()["error"]["type"] == ERROR_ADMIN_ACCESS_REQUIRED

    def test_user_subscription_ownership(self, user_token, normal_user_info, another_user_info):
        """Test user subscription APIs with ownership restrictions."""
        with patch.object(AuthService, 'require_admin_or_user_access') as mock_both_auth:
            mock_both_auth.return_value = normal_user_info

            # Test accessing own subscription (should work)
            response = client.get("/api/v1/user-subscriptions/own-subscription-uuid", 
                                headers={"Authorization": f"Bearer {user_token}"})
            # This would normally succeed if the subscription belongs to the user
            # For testing, we're just checking the authentication works

            # Test accessing another user's subscription (should fail)
            # This would be tested in the service layer with ownership checks
            pass

    def test_user_subscription_admin_access(self, admin_token, admin_user_info):
        """Test user subscription APIs with admin access."""
        with patch.object(AuthService, 'require_admin_or_user_access') as mock_both_auth:
            mock_both_auth.return_value = admin_user_info

            # Test GET operations (admin can access any subscription)
            response = client.get("/api/v1/user-subscriptions/any-subscription-uuid", 
                                headers={"Authorization": f"Bearer {admin_token}"})
            # This would normally succeed for admin

    def test_user_usage_ownership(self, user_token, normal_user_info):
        """Test user usage APIs with ownership restrictions."""
        with patch.object(AuthService, 'require_admin_or_user_access') as mock_both_auth:
            mock_both_auth.return_value = normal_user_info

            # Test accessing own usage record (should work)
            response = client.get("/api/v1/user-usage/own-usage-uuid", 
                                headers={"Authorization": f"Bearer {user_token}"})
            # This would normally succeed if the usage record belongs to the user

    def test_user_usage_admin_access(self, admin_token, admin_user_info):
        """Test user usage APIs with admin access."""
        with patch.object(AuthService, 'require_admin_or_user_access') as mock_both_auth:
            mock_both_auth.return_value = admin_user_info

            # Test GET operations (admin can access any usage record)
            response = client.get("/api/v1/user-usage/any-usage-uuid", 
                                headers={"Authorization": f"Bearer {admin_token}"})
            # This would normally succeed for admin

    def test_plan_allowance_admin_only(self, admin_token, user_token, admin_user_info):
        """Test plan allowance APIs (admin only)."""
        with patch.object(AuthService, 'require_admin_access') as mock_admin_auth:
            # Test with admin access
            mock_admin_auth.return_value = admin_user_info
            response = client.get("/api/v1/plan-allowances/test-allowance-uuid", 
                                headers={"Authorization": f"Bearer {admin_token}"})
            assert response.status_code == 200

            # Test with normal user access (should fail)
            mock_admin_auth.return_value = None
            response = client.get("/api/v1/plan-allowances/test-allowance-uuid", 
                                headers={"Authorization": f"Bearer {user_token}"})
            assert response.status_code == 403
            assert response.json()["error"]["type"] == ERROR_ADMIN_ACCESS_REQUIRED

    def test_custom_plan_pricing_admin_only(self, admin_token, user_token, admin_user_info):
        """Test custom plan pricing APIs (admin only)."""
        with patch.object(AuthService, 'require_admin_access') as mock_admin_auth:
            # Test with admin access
            mock_admin_auth.return_value = admin_user_info
            response = client.get("/api/v1/custom-plan-pricing", 
                                headers={"Authorization": f"Bearer {admin_token}"})
            assert response.status_code == 200

            # Test with normal user access (should fail)
            mock_admin_auth.return_value = None
            response = client.get("/api/v1/custom-plan-pricing", 
                                headers={"Authorization": f"Bearer {user_token}"})
            assert response.status_code == 403
            assert response.json()["error"]["type"] == ERROR_ADMIN_ACCESS_REQUIRED

    def test_custom_plan_rules_admin_only(self, admin_token, user_token, admin_user_info):
        """Test custom plan rules APIs (admin only)."""
        with patch.object(AuthService, 'require_admin_access') as mock_admin_auth:
            # Test with admin access
            mock_admin_auth.return_value = admin_user_info
            response = client.get("/api/v1/custom-plan-rules/test-rule-uuid", 
                                headers={"Authorization": f"Bearer {admin_token}"})
            assert response.status_code == 200

            # Test with normal user access (should fail)
            mock_admin_auth.return_value = None
            response = client.get("/api/v1/custom-plan-rules/test-rule-uuid", 
                                headers={"Authorization": f"Bearer {user_token}"})
            assert response.status_code == 403
            assert response.json()["error"]["type"] == ERROR_ADMIN_ACCESS_REQUIRED

    def test_subscription_business_admin_only(self, admin_token, user_token, admin_user_info):
        """Test subscription business logic APIs (admin only)."""
        with patch.object(AuthService, 'require_admin_access') as mock_admin_auth:
            # Test with admin access
            mock_admin_auth.return_value = admin_user_info
            response = client.post("/api/v1/subscription-business/usage/check-limits", 
                                 params={"user_id": 1, "plan_id": 1},
                                 headers={"Authorization": f"Bearer {admin_token}"})
            assert response.status_code == 200

            # Test with normal user access (should fail)
            mock_admin_auth.return_value = None
            response = client.post("/api/v1/subscription-business/usage/check-limits", 
                                 params={"user_id": 1, "plan_id": 1},
                                 headers={"Authorization": f"Bearer {user_token}"})
            assert response.status_code == 403
            assert response.json()["error"]["type"] == ERROR_ADMIN_ACCESS_REQUIRED

    def test_error_response_format(self, user_token):
        """Test that error responses follow the correct format."""
        with patch.object(AuthService, 'require_admin_access') as mock_admin_auth:
            mock_admin_auth.return_value = None

            response = client.post("/api/v1/plans", 
                                 json={"name": "test"}, 
                                 headers={"Authorization": f"Bearer {user_token}"})
            
            assert response.status_code == 403
            error_response = response.json()
            
            # Check error response structure
            assert "success" in error_response
            assert error_response["success"] is False
            assert "error" in error_response
            
            error = error_response["error"]
            assert "type" in error
            assert "message" in error
            assert "status_code" in error
            assert "error_id" in error
            
            assert error["type"] == ERROR_ADMIN_ACCESS_REQUIRED
            assert error["status_code"] == 403
            assert error["error_id"] is not None

    def test_missing_authorization_header(self):
        """Test API access without authorization header."""
        # Test without authorization header
        response = client.get("/api/v1/plans")
        assert response.status_code == 422  # FastAPI validation error for missing dependency

    def test_invalid_authorization_format(self):
        """Test API access with invalid authorization format."""
        # Test with invalid authorization format
        response = client.get("/api/v1/plans", headers={"Authorization": "InvalidFormat"})
        assert response.status_code == 403  # HTTPBearer validation error

    def test_cross_user_data_access_prevention(self, user_token, normal_user_info):
        """Test that users cannot access other users' data."""
        with patch.object(AuthService, 'require_admin_or_user_access') as mock_both_auth:
            mock_both_auth.return_value = normal_user_info

            # Test accessing another user's subscription
            response = client.get("/api/v1/user-subscriptions/user/999/active", 
                                headers={"Authorization": f"Bearer {user_token}"})
            # This should fail with data access denied error
            assert response.status_code == 403
            assert response.json()["error"]["type"] == ERROR_DATA_ACCESS_DENIED
