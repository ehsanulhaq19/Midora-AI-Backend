import pytest
from unittest.mock import Mock, patch
from sqlalchemy.orm import Session
from app.services.role_service import RoleService
from app.repositories.role_repository import RoleRepository
from app.repositories.user_repository import UserRepository
from app.models.role import Role
from app.models.user import User
from app.models.user_role import UserRole
from app.constants.error_types import (
    ERROR_ROLE_NOT_FOUND,
    ERROR_USER_NOT_FOUND,
    ERROR_ROLE_ALREADY_ASSIGNED,
    ERROR_INVALID_ENCODED_UUID
)

class TestRoleService:
    """Test cases for RoleService"""

    @pytest.fixture
    def mock_db(self):
        """Mock database session"""
        return Mock(spec=Session)

    @pytest.fixture
    def mock_role_repository(self):
        """Mock role repository"""
        return Mock(spec=RoleRepository)

    @pytest.fixture
    def mock_user_repository(self):
        """Mock user repository"""
        return Mock(spec=UserRepository)

    @pytest.fixture
    def role_service(self, mock_db, mock_role_repository, mock_user_repository):
        """RoleService instance with mocked dependencies"""
        with patch('app.services.role_service.RoleRepository', return_value=mock_role_repository):
            with patch('app.services.role_service.UserRepository', return_value=mock_user_repository):
                service = RoleService(mock_db)
                service.role_repository = mock_role_repository
                service.user_repository = mock_user_repository
                return service

    @pytest.fixture
    def sample_role(self):
        """Sample role instance"""
        role = Mock(spec=Role)
        role.id = 1
        role.uuid = "test-role-uuid"
        role.name = "admin"
        role.description = "Administrator role"
        role.is_active = True
        role.created_at = "2024-01-01T00:00:00"
        role.updated_at = "2024-01-01T00:00:00"
        return role

    @pytest.fixture
    def sample_user(self):
        """Sample user instance"""
        user = Mock(spec=User)
        user.id = 1
        user.uuid = "test-user-uuid"
        user.email = "test@example.com"
        return user

    def test_create_role_success(self, role_service, mock_role_repository, sample_role):
        """Test successful role creation"""
        # Arrange
        mock_role_repository.get_role_by_name.return_value = None
        mock_role_repository.create_role.return_value = sample_role
        
        # Act
        result = role_service.create_role("admin", "Administrator role")
        
        # Assert
        assert result["success"] is True
        assert result["data"]["name"] == "admin"
        assert result["data"]["description"] == "Administrator role"
        mock_role_repository.get_role_by_name.assert_called_once_with("admin")
        mock_role_repository.create_role.assert_called_once_with(name="admin", description="Administrator role")

    def test_create_role_already_exists(self, role_service, mock_role_repository, sample_role):
        """Test role creation when role already exists"""
        # Arrange
        mock_role_repository.get_role_by_name.return_value = sample_role
        
        # Act
        result = role_service.create_role("admin", "Administrator role")
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_ROLE_ALREADY_ASSIGNED
        assert "already exists" in result["error"]["message"]

    def test_get_role_by_encoded_uuid_success(self, role_service, mock_role_repository, sample_role):
        """Test successful role retrieval by encoded UUID"""
        # Arrange
        mock_role_repository.get_role_by_uuid.return_value = sample_role
        
        # Act
        result = role_service.get_role_by_encoded_uuid("encoded_uuid")
        
        # Assert
        assert result["success"] is True
        assert result["data"]["name"] == "admin"
        assert result["data"]["uuid"] == "encoded_uuid"

    def test_get_role_by_encoded_uuid_invalid_uuid(self, role_service):
        """Test role retrieval with invalid encoded UUID"""
        # Act
        result = role_service.get_role_by_encoded_uuid("invalid_uuid")
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_INVALID_ENCODED_UUID

    def test_get_role_by_encoded_uuid_not_found(self, role_service, mock_role_repository):
        """Test role retrieval when role not found"""
        # Arrange
        mock_role_repository.get_role_by_uuid.return_value = None
        
        # Act
        result = role_service.get_role_by_encoded_uuid("encoded_uuid")
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_ROLE_NOT_FOUND

    def test_get_all_roles_success(self, role_service, mock_role_repository, sample_role):
        """Test successful retrieval of all roles"""
        # Arrange
        mock_role_repository.get_all_roles.return_value = [sample_role]
        
        # Act
        result = role_service.get_all_roles()
        
        # Assert
        assert result["success"] is True
        assert len(result["data"]) == 1
        assert result["data"][0]["name"] == "admin"

    def test_assign_role_to_user_success(self, role_service, mock_role_repository, mock_user_repository, sample_role, sample_user):
        """Test successful role assignment to user"""
        # Arrange
        mock_user_repository.get_user_by_uuid.return_value = sample_user
        mock_role_repository.get_role_by_uuid.return_value = sample_role
        mock_role_repository.assign_role_to_user.return_value = Mock(spec=UserRole)
        
        # Act
        result = role_service.assign_role_to_user("encoded_user_uuid", "encoded_role_uuid")
        
        # Assert
        assert result["success"] is True
        assert "assigned to user successfully" in result["data"]["message"]

    def test_assign_role_to_user_already_assigned(self, role_service, mock_role_repository, mock_user_repository, sample_role, sample_user):
        """Test role assignment when role is already assigned"""
        # Arrange
        mock_user_repository.get_user_by_uuid.return_value = sample_user
        mock_role_repository.get_role_by_uuid.return_value = sample_role
        mock_role_repository.assign_role_to_user.return_value = None
        
        # Act
        result = role_service.assign_role_to_user("encoded_user_uuid", "encoded_role_uuid")
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_ROLE_ALREADY_ASSIGNED

    def test_assign_role_to_user_user_not_found(self, role_service, mock_user_repository):
        """Test role assignment when user not found"""
        # Arrange
        mock_user_repository.get_user_by_uuid.return_value = None
        
        # Act
        result = role_service.assign_role_to_user("encoded_user_uuid", "encoded_role_uuid")
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_USER_NOT_FOUND

    def test_assign_role_to_user_role_not_found(self, role_service, mock_role_repository, mock_user_repository, sample_user):
        """Test role assignment when role not found"""
        # Arrange
        mock_user_repository.get_user_by_uuid.return_value = sample_user
        mock_role_repository.get_role_by_uuid.return_value = None
        
        # Act
        result = role_service.assign_role_to_user("encoded_user_uuid", "encoded_role_uuid")
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_ROLE_NOT_FOUND

    def test_remove_role_from_user_success(self, role_service, mock_role_repository, mock_user_repository, sample_role, sample_user):
        """Test successful role removal from user"""
        # Arrange
        mock_user_repository.get_user_by_uuid.return_value = sample_user
        mock_role_repository.get_role_by_uuid.return_value = sample_role
        mock_role_repository.remove_role_from_user.return_value = True
        
        # Act
        result = role_service.remove_role_from_user("encoded_user_uuid", "encoded_role_uuid")
        
        # Assert
        assert result["success"] is True
        assert "removed from user successfully" in result["data"]["message"]

    def test_remove_role_from_user_not_assigned(self, role_service, mock_role_repository, mock_user_repository, sample_role, sample_user):
        """Test role removal when role is not assigned to user"""
        # Arrange
        mock_user_repository.get_user_by_uuid.return_value = sample_user
        mock_role_repository.get_role_by_uuid.return_value = sample_role
        mock_role_repository.remove_role_from_user.return_value = False
        
        # Act
        result = role_service.remove_role_from_user("encoded_user_uuid", "encoded_role_uuid")
        
        # Assert
        assert result["success"] is False
        assert "does not have role" in result["error"]["message"]

    def test_get_user_roles_success(self, role_service, mock_role_repository, mock_user_repository, sample_role, sample_user):
        """Test successful retrieval of user roles"""
        # Arrange
        mock_user_repository.get_user_by_uuid.return_value = sample_user
        mock_role_repository.get_user_roles.return_value = [sample_role]
        
        # Act
        result = role_service.get_user_roles("encoded_user_uuid")
        
        # Assert
        assert result["success"] is True
        assert len(result["data"]["roles"]) == 1
        assert result["data"]["roles"][0]["name"] == "admin"

    def test_get_user_roles_user_not_found(self, role_service, mock_user_repository):
        """Test user roles retrieval when user not found"""
        # Arrange
        mock_user_repository.get_user_by_uuid.return_value = None
        
        # Act
        result = role_service.get_user_roles("encoded_user_uuid")
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_USER_NOT_FOUND

    def test_user_has_role_true(self, role_service, mock_role_repository):
        """Test user_has_role when user has the role"""
        # Arrange
        mock_role_repository.user_has_role.return_value = True
        
        # Act
        result = role_service.user_has_role(1, "admin")
        
        # Assert
        assert result is True
        mock_role_repository.user_has_role.assert_called_once_with(1, "admin")

    def test_user_has_role_false(self, role_service, mock_role_repository):
        """Test user_has_role when user does not have the role"""
        # Arrange
        mock_role_repository.user_has_role.return_value = False
        
        # Act
        result = role_service.user_has_role(1, "admin")
        
        # Assert
        assert result is False

    def test_user_has_admin_role_true(self, role_service, mock_role_repository):
        """Test user_has_admin_role when user has admin role"""
        # Arrange
        mock_role_repository.user_has_role.return_value = True
        
        # Act
        result = role_service.user_has_admin_role(1)
        
        # Assert
        assert result is True
        mock_role_repository.user_has_role.assert_called_once_with(1, "admin")

    def test_user_has_admin_role_false(self, role_service, mock_role_repository):
        """Test user_has_admin_role when user does not have admin role"""
        # Arrange
        mock_role_repository.user_has_role.return_value = False
        
        # Act
        result = role_service.user_has_admin_role(1)
        
        # Assert
        assert result is False 