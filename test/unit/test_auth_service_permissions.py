import pytest
from unittest.mock import Mock, patch
from app.services.auth_service import AuthService
from app.constants.error_types import (
    ERROR_ADMIN_ACCESS_REQUIRED,
    ERROR_UNAUTHORIZED,
    ERROR_INVALID_TOKEN
)


class TestAuthServicePermissions:
    """Test cases for AuthService permission functions."""

    @pytest.fixture
    def mock_db(self):
        """Mock database session."""
        return Mock()

    @pytest.fixture
    def auth_service(self, mock_db):
        """AuthService instance with mocked dependencies."""
        return AuthService(mock_db)

    @pytest.fixture
    def valid_token(self):
        """Valid JWT token for testing."""
        return "valid.jwt.token"

    @pytest.fixture
    def invalid_token(self):
        """Invalid JWT token for testing."""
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

    def test_require_admin_access_with_admin_user(self, auth_service, valid_token, admin_user_info):
        """Test require_admin_access with admin user."""
        with patch.object(auth_service, 'authenticate_and_authorize') as mock_auth:
            mock_auth.return_value = admin_user_info
            
            result = auth_service.require_admin_access(valid_token)
            
            assert result == admin_user_info
            mock_auth.assert_called_once_with(valid_token, required_roles=["admin"])

    def test_require_admin_access_with_normal_user(self, auth_service, valid_token, normal_user_info):
        """Test require_admin_access with normal user."""
        with patch.object(auth_service, 'authenticate_and_authorize') as mock_auth:
            mock_auth.return_value = normal_user_info
            
            result = auth_service.require_admin_access(valid_token)
            
            assert result is None
            mock_auth.assert_called_once_with(valid_token, required_roles=["admin"])

    def test_require_admin_access_with_invalid_token(self, auth_service, invalid_token):
        """Test require_admin_access with invalid token."""
        with patch.object(auth_service, 'authenticate_and_authorize') as mock_auth:
            mock_auth.return_value = None
            
            result = auth_service.require_admin_access(invalid_token)
            
            assert result is None
            mock_auth.assert_called_once_with(invalid_token, required_roles=["admin"])

    def test_require_user_access_with_normal_user(self, auth_service, valid_token, normal_user_info):
        """Test require_user_access with normal user."""
        with patch.object(auth_service, 'authenticate_and_authorize') as mock_auth:
            mock_auth.return_value = normal_user_info
            
            result = auth_service.require_user_access(valid_token)
            
            assert result == normal_user_info
            mock_auth.assert_called_once_with(valid_token, required_roles=["user"])

    def test_require_user_access_with_admin_user(self, auth_service, valid_token, admin_user_info):
        """Test require_user_access with admin user."""
        with patch.object(auth_service, 'authenticate_and_authorize') as mock_auth:
            mock_auth.return_value = admin_user_info
            
            result = auth_service.require_user_access(valid_token)
            
            assert result is None
            mock_auth.assert_called_once_with(valid_token, required_roles=["user"])

    def test_require_user_access_with_invalid_token(self, auth_service, invalid_token):
        """Test require_user_access with invalid token."""
        with patch.object(auth_service, 'authenticate_and_authorize') as mock_auth:
            mock_auth.return_value = None
            
            result = auth_service.require_user_access(invalid_token)
            
            assert result is None
            mock_auth.assert_called_once_with(invalid_token, required_roles=["user"])

    def test_require_admin_or_user_access_with_admin_user(self, auth_service, valid_token, admin_user_info):
        """Test require_admin_or_user_access with admin user."""
        with patch.object(auth_service, 'authenticate_and_authorize') as mock_auth:
            mock_auth.return_value = admin_user_info
            
            result = auth_service.require_admin_or_user_access(valid_token)
            
            assert result == admin_user_info
            mock_auth.assert_called_once_with(valid_token, required_roles=["admin", "user"])

    def test_require_admin_or_user_access_with_normal_user(self, auth_service, valid_token, normal_user_info):
        """Test require_admin_or_user_access with normal user."""
        with patch.object(auth_service, 'authenticate_and_authorize') as mock_auth:
            mock_auth.return_value = normal_user_info
            
            result = auth_service.require_admin_or_user_access(valid_token)
            
            assert result == normal_user_info
            mock_auth.assert_called_once_with(valid_token, required_roles=["admin", "user"])

    def test_require_admin_or_user_access_with_invalid_token(self, auth_service, invalid_token):
        """Test require_admin_or_user_access with invalid token."""
        with patch.object(auth_service, 'authenticate_and_authorize') as mock_auth:
            mock_auth.return_value = None
            
            result = auth_service.require_admin_or_user_access(invalid_token)
            
            assert result is None
            mock_auth.assert_called_once_with(invalid_token, required_roles=["admin", "user"])

    def test_require_authenticated_user_with_valid_token(self, auth_service, valid_token, normal_user_info):
        """Test require_authenticated_user with valid token."""
        with patch.object(auth_service, 'get_current_user_with_roles') as mock_get_user:
            mock_get_user.return_value = normal_user_info
            
            result = auth_service.require_authenticated_user(valid_token)
            
            assert result == normal_user_info
            mock_get_user.assert_called_once_with(valid_token)

    def test_require_authenticated_user_with_invalid_token(self, auth_service, invalid_token):
        """Test require_authenticated_user with invalid token."""
        with patch.object(auth_service, 'get_current_user_with_roles') as mock_get_user:
            mock_get_user.return_value = None
            
            result = auth_service.require_authenticated_user(invalid_token)
            
            assert result is None
            mock_get_user.assert_called_once_with(invalid_token)

    def test_require_admin_or_user_access_with_user_without_roles(self, auth_service, valid_token):
        """Test require_admin_or_user_access with user without roles."""
        user_info_without_roles = {
            "id": 3,
            "uuid": "encoded-uuid-3",
            "email": "user3@example.com",
            "username": "user3",
            "first_name": "User",
            "last_name": "Three",
            "is_active": True,
            "is_verified": True,
            "roles": []
        }
        
        with patch.object(auth_service, 'authenticate_and_authorize') as mock_auth:
            mock_auth.return_value = user_info_without_roles
            
            result = auth_service.require_admin_or_user_access(valid_token)
            
            assert result is None
            mock_auth.assert_called_once_with(valid_token, required_roles=["admin", "user"])

    def test_require_admin_or_user_access_with_user_with_multiple_roles(self, auth_service, valid_token):
        """Test require_admin_or_user_access with user having multiple roles."""
        user_info_multiple_roles = {
            "id": 4,
            "uuid": "encoded-uuid-4",
            "email": "user4@example.com",
            "username": "user4",
            "first_name": "User",
            "last_name": "Four",
            "is_active": True,
            "is_verified": True,
            "roles": ["user", "moderator"]
        }
        
        with patch.object(auth_service, 'authenticate_and_authorize') as mock_auth:
            mock_auth.return_value = user_info_multiple_roles
            
            result = auth_service.require_admin_or_user_access(valid_token)
            
            assert result == user_info_multiple_roles
            mock_auth.assert_called_once_with(valid_token, required_roles=["admin", "user"])

    def test_permission_functions_with_empty_token(self, auth_service):
        """Test permission functions with empty token."""
        empty_token = ""
        
        with patch.object(auth_service, 'authenticate_and_authorize') as mock_auth:
            mock_auth.return_value = None
            
            # Test all permission functions with empty token
            assert auth_service.require_admin_access(empty_token) is None
            assert auth_service.require_user_access(empty_token) is None
            assert auth_service.require_admin_or_user_access(empty_token) is None
            
            # Verify calls
            assert mock_auth.call_count == 3

    def test_permission_functions_with_none_token(self, auth_service):
        """Test permission functions with None token."""
        none_token = None
        
        with patch.object(auth_service, 'authenticate_and_authorize') as mock_auth:
            mock_auth.return_value = None
            
            # Test all permission functions with None token
            assert auth_service.require_admin_access(none_token) is None
            assert auth_service.require_user_access(none_token) is None
            assert auth_service.require_admin_or_user_access(none_token) is None
            
            # Verify calls
            assert mock_auth.call_count == 3

    def test_require_authenticated_user_with_user_without_roles(self, auth_service, valid_token):
        """Test require_authenticated_user with user without roles."""
        user_info_without_roles = {
            "id": 5,
            "uuid": "encoded-uuid-5",
            "email": "user5@example.com",
            "username": "user5",
            "first_name": "User",
            "last_name": "Five",
            "is_active": True,
            "is_verified": True,
            "roles": []
        }
        
        with patch.object(auth_service, 'get_current_user_with_roles') as mock_get_user:
            mock_get_user.return_value = user_info_without_roles
            
            result = auth_service.require_authenticated_user(valid_token)
            
            assert result == user_info_without_roles
            mock_get_user.assert_called_once_with(valid_token)
