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

