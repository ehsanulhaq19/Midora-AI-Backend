import pytest
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch
from app.main import app
from app.services.auth_service import AuthService
from app.services.role_service import RoleService
from app.constants.error_types import (
    ERROR_ADMIN_ACCESS_REQUIRED,
    ERROR_ROLE_NOT_FOUND,
    ERROR_USER_NOT_FOUND,
    ERROR_ROLE_ALREADY_ASSIGNED
)

client = TestClient(app)

class TestRoleManagementAPI:
    """Test cases for Role Management API endpoints"""

    @pytest.fixture
    def mock_auth_service(self):
        """Mock AuthService"""
        return Mock(spec=AuthService)

    @pytest.fixture
    def mock_role_service(self):
        """Mock RoleService"""
        return Mock(spec=RoleService)

    @pytest.fixture
    def admin_user_info(self):
        """Admin user information"""
        return {
            "id": 1,
            "uuid": "encoded_admin_uuid",
            "email": "admin@midora.ai",
            "username": "admin",
            "first_name": "Admin",
            "last_name": "User",
            "is_active": True,
            "is_verified": True,
            "roles": ["admin"]
        }

    @pytest.fixture
    def regular_user_info(self):
        """Regular user information"""
        return {
            "id": 2,
            "uuid": "encoded_user_uuid",
            "email": "user@example.com",
            "username": "user",
            "first_name": "Regular",
            "last_name": "User",
            "is_active": True,
            "is_verified": True,
            "roles": []
        }

    @pytest.fixture
    def sample_role_data(self):
        """Sample role data"""
        return {
            "uuid": "encoded_role_uuid",
            "name": "moderator",
            "description": "Moderator role with limited access",
            "is_active": True,
            "created_at": "2024-01-01T00:00:00",
            "updated_at": "2024-01-01T00:00:00"
        }

    def test_create_role_success(self, mock_auth_service, mock_role_service, admin_user_info, sample_role_data):
        """Test successful role creation by admin"""
        with patch('app.routes.v1.role_routes.AuthService', return_value=mock_auth_service):
            with patch('app.routes.v1.role_routes.RoleService', return_value=mock_role_service):
                # Arrange
                mock_auth_service.require_admin_access.return_value = admin_user_info
                mock_role_service.create_role.return_value = {
                    "success": True,
                    "data": sample_role_data
                }
                
                role_data = {
                    "name": "moderator",
                    "description": "Moderator role with limited access"
                }
                
                # Act
                response = client.post(
                    "/api/v1/roles/",
                    json=role_data,
                    headers={"Authorization": "Bearer valid_token"}
                )
                
                # Assert
                assert response.status_code == 200
                data = response.json()
                assert data["name"] == "moderator"
                assert data["description"] == "Moderator role with limited access"
                mock_auth_service.require_admin_access.assert_called_once_with("valid_token")
                mock_role_service.create_role.assert_called_once_with(
                    name="moderator",
                    description="Moderator role with limited access"
                )

    def test_create_role_unauthorized(self, mock_auth_service):
        """Test role creation without admin access"""
        with patch('app.routes.v1.role_routes.AuthService', return_value=mock_auth_service):
            # Arrange
            mock_auth_service.require_admin_access.return_value = None
            
            role_data = {
                "name": "moderator",
                "description": "Moderator role with limited access"
            }
            
            # Act
            response = client.post(
                "/api/v1/roles/",
                json=role_data,
                headers={"Authorization": "Bearer invalid_token"}
            )
            
            # Assert
            assert response.status_code == 403
            data = response.json()
            assert data["error"]["type"] == ERROR_ADMIN_ACCESS_REQUIRED
            assert "Admin access required" in data["error"]["message"]

    def test_get_all_roles_success(self, mock_auth_service, mock_role_service, admin_user_info, sample_role_data):
        """Test successful retrieval of all roles by admin"""
        with patch('app.routes.v1.role_routes.AuthService', return_value=mock_auth_service):
            with patch('app.routes.v1.role_routes.RoleService', return_value=mock_role_service):
                # Arrange
                mock_auth_service.require_admin_access.return_value = admin_user_info
                mock_role_service.get_all_roles.return_value = {
                    "success": True,
                    "data": [sample_role_data]
                }
                
                # Act
                response = client.get(
                    "/api/v1/roles/",
                    headers={"Authorization": "Bearer valid_token"}
                )
                
                # Assert
                assert response.status_code == 200
                data = response.json()
                assert "roles" in data
                assert len(data["roles"]) == 1
                assert data["roles"][0]["name"] == "moderator"

    def test_get_all_roles_unauthorized(self, mock_auth_service):
        """Test getting all roles without admin access"""
        with patch('app.routes.v1.role_routes.AuthService', return_value=mock_auth_service):
            # Arrange
            mock_auth_service.require_admin_access.return_value = None
            
            # Act
            response = client.get(
                "/api/v1/roles/",
                headers={"Authorization": "Bearer invalid_token"}
            )
            
            # Assert
            assert response.status_code == 403
            data = response.json()
            assert data["error"]["type"] == ERROR_ADMIN_ACCESS_REQUIRED

    def test_get_role_by_uuid_success(self, mock_auth_service, mock_role_service, admin_user_info, sample_role_data):
        """Test successful retrieval of role by UUID"""
        with patch('app.routes.v1.role_routes.AuthService', return_value=mock_auth_service):
            with patch('app.routes.v1.role_routes.RoleService', return_value=mock_role_service):
                # Arrange
                mock_auth_service.require_admin_access.return_value = admin_user_info
                mock_role_service.get_role_by_encoded_uuid.return_value = {
                    "success": True,
                    "data": sample_role_data
                }
                
                # Act
                response = client.get(
                    "/api/v1/roles/encoded_role_uuid",
                    headers={"Authorization": "Bearer valid_token"}
                )
                
                # Assert
                assert response.status_code == 200
                data = response.json()
                assert data["name"] == "moderator"
                assert data["uuid"] == "encoded_role_uuid"

    def test_get_role_by_uuid_not_found(self, mock_auth_service, mock_role_service, admin_user_info):
        """Test getting role by UUID when role not found"""
        with patch('app.routes.v1.role_routes.AuthService', return_value=mock_auth_service):
            with patch('app.routes.v1.role_routes.RoleService', return_value=mock_role_service):
                # Arrange
                mock_auth_service.require_admin_access.return_value = admin_user_info
                mock_role_service.get_role_by_encoded_uuid.return_value = {
                    "success": False,
                    "error": {
                        "type": ERROR_ROLE_NOT_FOUND,
                        "message": "Role not found",
                        "status_code": 404,
                        "error_id": "ROLE_GET_002"
                    }
                }
                
                # Act
                response = client.get(
                    "/api/v1/roles/invalid_uuid",
                    headers={"Authorization": "Bearer valid_token"}
                )
                
                # Assert
                assert response.status_code == 400
                data = response.json()
                assert data["error"]["type"] == ERROR_ROLE_NOT_FOUND

    def test_assign_role_to_user_success(self, mock_auth_service, mock_role_service, admin_user_info):
        """Test successful role assignment to user"""
        with patch('app.routes.v1.role_routes.AuthService', return_value=mock_auth_service):
            with patch('app.routes.v1.role_routes.RoleService', return_value=mock_role_service):
                # Arrange
                mock_auth_service.require_admin_access.return_value = admin_user_info
                mock_role_service.assign_role_to_user.return_value = {
                    "success": True,
                    "data": {
                        "message": "Role 'admin' assigned to user successfully",
                        "user_uuid": "encoded_user_uuid",
                        "role_uuid": "encoded_role_uuid"
                    }
                }
                
                assignment_data = {
                    "user_uuid": "encoded_user_uuid",
                    "role_uuid": "encoded_role_uuid"
                }
                
                # Act
                response = client.post(
                    "/api/v1/roles/assign",
                    json=assignment_data,
                    headers={"Authorization": "Bearer valid_token"}
                )
                
                # Assert
                assert response.status_code == 200
                data = response.json()
                assert "assigned to user successfully" in data["message"]
                assert data["user_uuid"] == "encoded_user_uuid"
                assert data["role_uuid"] == "encoded_role_uuid"

    def test_assign_role_to_user_already_assigned(self, mock_auth_service, mock_role_service, admin_user_info):
        """Test role assignment when role is already assigned"""
        with patch('app.routes.v1.role_routes.AuthService', return_value=mock_auth_service):
            with patch('app.routes.v1.role_routes.RoleService', return_value=mock_role_service):
                # Arrange
                mock_auth_service.require_admin_access.return_value = admin_user_info
                mock_role_service.assign_role_to_user.return_value = {
                    "success": False,
                    "error": {
                        "type": ERROR_ROLE_ALREADY_ASSIGNED,
                        "message": "User already has role 'admin'",
                        "status_code": 400,
                        "error_id": "ROLE_ASSIGN_005"
                    }
                }
                
                assignment_data = {
                    "user_uuid": "encoded_user_uuid",
                    "role_uuid": "encoded_role_uuid"
                }
                
                # Act
                response = client.post(
                    "/api/v1/roles/assign",
                    json=assignment_data,
                    headers={"Authorization": "Bearer valid_token"}
                )
                
                # Assert
                assert response.status_code == 400
                data = response.json()
                assert data["error"]["type"] == ERROR_ROLE_ALREADY_ASSIGNED

    def test_remove_role_from_user_success(self, mock_auth_service, mock_role_service, admin_user_info):
        """Test successful role removal from user"""
        with patch('app.routes.v1.role_routes.AuthService', return_value=mock_auth_service):
            with patch('app.routes.v1.role_routes.RoleService', return_value=mock_role_service):
                # Arrange
                mock_auth_service.require_admin_access.return_value = admin_user_info
                mock_role_service.remove_role_from_user.return_value = {
                    "success": True,
                    "data": {
                        "message": "Role 'admin' removed from user successfully",
                        "user_uuid": "encoded_user_uuid",
                        "role_uuid": "encoded_role_uuid"
                    }
                }
                
                # Act
                response = client.delete(
                    "/api/v1/roles/remove?user_uuid=encoded_user_uuid&role_uuid=encoded_role_uuid",
                    headers={"Authorization": "Bearer valid_token"}
                )
                
                # Assert
                assert response.status_code == 200
                data = response.json()
                assert "removed from user successfully" in data["message"]

    def test_get_user_roles_success(self, mock_auth_service, mock_role_service, admin_user_info, sample_role_data):
        """Test successful retrieval of user roles"""
        with patch('app.routes.v1.role_routes.AuthService', return_value=mock_auth_service):
            with patch('app.routes.v1.role_routes.RoleService', return_value=mock_role_service):
                # Arrange
                mock_auth_service.require_admin_access.return_value = admin_user_info
                mock_role_service.get_user_roles.return_value = {
                    "success": True,
                    "data": {
                        "user_uuid": "encoded_user_uuid",
                        "roles": [sample_role_data]
                    }
                }
                
                # Act
                response = client.get(
                    "/api/v1/roles/user/encoded_user_uuid",
                    headers={"Authorization": "Bearer valid_token"}
                )
                
                # Assert
                assert response.status_code == 200
                data = response.json()
                assert data["user_uuid"] == "encoded_user_uuid"
                assert len(data["roles"]) == 1
                assert data["roles"][0]["name"] == "moderator"

    def test_get_user_roles_user_not_found(self, mock_auth_service, mock_role_service, admin_user_info):
        """Test getting user roles when user not found"""
        with patch('app.routes.v1.role_routes.AuthService', return_value=mock_auth_service):
            with patch('app.routes.v1.role_routes.RoleService', return_value=mock_role_service):
                # Arrange
                mock_auth_service.require_admin_access.return_value = admin_user_info
                mock_role_service.get_user_roles.return_value = {
                    "success": False,
                    "error": {
                        "type": ERROR_USER_NOT_FOUND,
                        "message": "User not found",
                        "status_code": 404,
                        "error_id": "ROLE_GET_USER_002"
                    }
                }
                
                # Act
                response = client.get(
                    "/api/v1/roles/user/invalid_user_uuid",
                    headers={"Authorization": "Bearer valid_token"}
                )
                
                # Assert
                assert response.status_code == 400
                data = response.json()
                assert data["error"]["type"] == ERROR_USER_NOT_FOUND

    def test_endpoint_without_authentication(self):
        """Test endpoints without authentication token"""
        # Test create role without token
        response = client.post("/api/v1/roles/", json={"name": "test"})
        assert response.status_code == 403
        
        # Test get all roles without token
        response = client.get("/api/v1/roles/")
        assert response.status_code == 403
        
        # Test get role by UUID without token
        response = client.get("/api/v1/roles/test_uuid")
        assert response.status_code == 403
        
        # Test assign role without token
        response = client.post("/api/v1/roles/assign", json={})
        assert response.status_code == 403
        
        # Test remove role without token
        response = client.delete("/api/v1/roles/remove?user_uuid=test&role_uuid=test")
        assert response.status_code == 403
        
        # Test get user roles without token
        response = client.get("/api/v1/roles/user/test_uuid")
        assert response.status_code == 403 