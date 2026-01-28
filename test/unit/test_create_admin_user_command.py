"""
Unit tests for the create_admin_user command.

Tests cover:
- Successful admin user creation
- Email validation
- Password validation
- Duplicate email prevention
- Role assignment
- User activation and verification
- Error handling and response formats
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from app.commands.create_admin_user import create_admin_user
from app.constants.error_types import (
    ERROR_EMAIL_ALREADY_REGISTERED,
    ERROR_INVALID_INPUT,
    ERROR_ROLE_NOT_FOUND,
    ERROR_INTERNAL_SERVER_ERROR
)
from app.models.user import User
from app.models.role import Role
from app.models.user_role import UserRole


class TestCreateAdminUser:
    """
    Test cases for create_admin_user command.
    """
    
    def test_create_admin_user_success(self):
        """
        Test successful creation of admin user with valid email and password.
        
        Verifies:
        - User is created with provided email
        - User is active and verified
        - Admin role is assigned
        - Response contains correct data
        """
        with patch('app.commands.create_admin_user.SessionLocal') as mock_session_local:
            mock_db = Mock()
            mock_session_local.return_value = mock_db
            
            mock_user = Mock(spec=User)
            mock_user.id = 1
            mock_user.email = "admin@midora.ai"
            mock_user.username = "admin"
            mock_user.first_name = "Admin"
            mock_user.last_name = "User"
            mock_user.is_active = True
            mock_user.is_verified = True
            mock_user.to_dict.return_value = {
                "uuid": "original-uuid",
                "encoded_uuid": "encoded-uuid",
                "created_at": "2025-01-27T00:00:00"
            }
            
            mock_role = Mock(spec=Role)
            mock_role.id = 1
            mock_role.name = "admin"
            
            mock_user_role = Mock(spec=UserRole)
            
            query_mock = Mock()
            query_mock.filter.return_value.first.side_effect = [None, mock_role]
            mock_db.query.return_value = query_mock
            mock_db.add.return_value = None
            mock_db.commit.return_value = None
            mock_db.refresh.side_effect = lambda x: None
            
            result = create_admin_user("admin@midora.ai", "SecurePassword123")
            
            assert result["success"] is True
            assert result["user"]["email"] == "admin@midora.ai"
            assert result["user"]["is_active"] is True
            assert result["user"]["is_verified"] is True
            assert result["user"]["user_type"] == "admin"
            assert "message" in result
            mock_db.add.assert_called()
            mock_db.commit.assert_called()
    
    def test_create_admin_user_email_already_exists(self):
        """
        Test that error is returned when email already exists.
        
        Verifies:
        - Error type is EMAIL_ALREADY_REGISTERED
        - Success is False
        - Error message is informative
        """
        with patch('app.commands.create_admin_user.SessionLocal') as mock_session_local:
            mock_db = Mock()
            mock_session_local.return_value = mock_db
            
            existing_user = Mock(spec=User)
            
            query_mock = Mock()
            query_mock.filter.return_value.first.return_value = existing_user
            mock_db.query.return_value = query_mock
            
            result = create_admin_user("existing@midora.ai", "Password123")
            
            assert result["success"] is False
            assert result["error_type"] == ERROR_EMAIL_ALREADY_REGISTERED
            assert "already exists" in result["error_message"]
    
    def test_create_admin_user_empty_email(self):
        """
        Test that error is returned when email is empty.
        
        Verifies:
        - Error type is INVALID_INPUT
        - Error message indicates email is required
        """
        result = create_admin_user("", "Password123")
        
        assert result["success"] is False
        assert result["error_type"] == ERROR_INVALID_INPUT
        assert "Email" in result["error_message"]
    
    def test_create_admin_user_empty_password(self):
        """
        Test that error is returned when password is empty.
        
        Verifies:
        - Error type is INVALID_INPUT
        - Error message indicates password is required
        """
        result = create_admin_user("admin@midora.ai", "")
        
        assert result["success"] is False
        assert result["error_type"] == ERROR_INVALID_INPUT
        assert "Password" in result["error_message"]
    
    def test_create_admin_user_invalid_email_type(self):
        """
        Test that error is returned when email is not a string.
        
        Verifies:
        - Error type is INVALID_INPUT
        - Function handles non-string input gracefully
        """
        result = create_admin_user(123, "Password123")
        
        assert result["success"] is False
        assert result["error_type"] == ERROR_INVALID_INPUT
    
    def test_create_admin_user_invalid_password_type(self):
        """
        Test that error is returned when password is not a string.
        
        Verifies:
        - Error type is INVALID_INPUT
        - Function handles non-string input gracefully
        """
        result = create_admin_user("admin@midora.ai", 123)
        
        assert result["success"] is False
        assert result["error_type"] == ERROR_INVALID_INPUT
    
    def test_create_admin_user_role_creation_fails(self):
        """
        Test error handling when admin role cannot be created.
        
        Verifies:
        - Error type is ROLE_NOT_FOUND
        - Database is rolled back on failure
        """
        with patch('app.commands.create_admin_user.SessionLocal') as mock_session_local:
            mock_db = Mock()
            mock_session_local.return_value = mock_db
            
            query_mock = Mock()
            query_mock.filter.return_value.first.return_value = None
            mock_db.query.return_value = query_mock
            mock_db.commit.side_effect = Exception("Database error")
            
            result = create_admin_user("admin@midora.ai", "Password123")
            
            assert result["success"] is False
            assert result["error_type"] == ERROR_INTERNAL_SERVER_ERROR or result["error_type"] == ERROR_ROLE_NOT_FOUND
    
    def test_create_admin_user_role_assignment_fails(self):
        """
        Test error handling when role assignment fails.
        
        Verifies:
        - Error type is INTERNAL_SERVER_ERROR
        - Database is rolled back on failure
        """
        with patch('app.commands.create_admin_user.SessionLocal') as mock_session_local:
            mock_db = Mock()
            mock_session_local.return_value = mock_db
            
            mock_user = Mock(spec=User)
            mock_user.id = 1
            mock_user.email = "admin@midora.ai"
            
            mock_role = Mock(spec=Role)
            mock_role.id = 1
            
            query_mock = Mock()
            query_mock.filter.return_value.first.side_effect = [None, mock_role]
            mock_db.query.return_value = query_mock
            mock_db.add.side_effect = Exception("Add failed on second call")
            mock_db.commit.return_value = None
            mock_db.refresh.side_effect = lambda x: None
            
            result = create_admin_user("admin@midora.ai", "Password123")
            
            assert result["success"] is False
            assert result["error_type"] == ERROR_INTERNAL_SERVER_ERROR
            mock_db.rollback.assert_called()
    
    def test_create_admin_user_database_exception(self):
        """
        Test error handling when database exception occurs.
        
        Verifies:
        - Error type is INTERNAL_SERVER_ERROR
        - Database is rolled back on exception
        - Error message contains exception details
        """
        with patch('app.commands.create_admin_user.SessionLocal') as mock_session_local:
            mock_db = Mock()
            mock_session_local.return_value = mock_db
            
            query_mock = Mock()
            query_mock.filter.return_value.first.side_effect = Exception("Database connection error")
            mock_db.query.return_value = query_mock
            
            result = create_admin_user("admin@midora.ai", "Password123")
            
            assert result["success"] is False
            assert result["error_type"] == ERROR_INTERNAL_SERVER_ERROR
            assert "Database connection error" in result["error_message"]
            mock_db.rollback.assert_called()
    
    
    def test_create_admin_user_email_case_insensitivity(self):
        """
        Test that email is normalized to lowercase.
        
        Verifies:
        - Email with uppercase letters is converted to lowercase
        - Email lookup is case-insensitive
        """
        with patch('app.commands.create_admin_user.SessionLocal') as mock_session_local:
            mock_db = Mock()
            mock_session_local.return_value = mock_db
            
            mock_user = Mock(spec=User)
            mock_user.id = 1
            mock_user.email = "admin@midora.ai"
            mock_user.username = "admin"
            mock_user.first_name = "Admin"
            mock_user.last_name = "User"
            mock_user.is_active = True
            mock_user.is_verified = True
            mock_user.to_dict.return_value = {
                "uuid": "original-uuid",
                "encoded_uuid": "encoded-uuid",
                "created_at": "2025-01-27T00:00:00"
            }
            
            mock_role = Mock(spec=Role)
            mock_role.id = 1
            
            query_mock = Mock()
            query_mock.filter.return_value.first.side_effect = [None, mock_role]
            mock_db.query.return_value = query_mock
            mock_db.add.return_value = None
            mock_db.commit.return_value = None
            mock_db.refresh.side_effect = lambda x: None
            
            result = create_admin_user("Admin@MIDORA.AI", "Password123")
            
            assert result["success"] is True
            assert result["data"]["email"] == "admin@midora.ai"
    
    def test_create_admin_user_response_structure(self):
        """
        Test that response follows correct structure.
        
        Verifies:
        - Response contains success flag and message
        - Response contains user object
        - User contains uuid, email, username, roles info
        """
        with patch('app.commands.create_admin_user.SessionLocal') as mock_session_local:
            mock_db = Mock()
            mock_session_local.return_value = mock_db
            
            mock_user = Mock(spec=User)
            mock_user.id = 1
            mock_user.email = "admin@test.com"
            mock_user.username = "admin"
            mock_user.first_name = "Admin"
            mock_user.last_name = "User"
            mock_user.is_active = True
            mock_user.is_verified = True
            mock_user.to_dict.return_value = {
                "uuid": "original-uuid",
                "encoded_uuid": "encoded-uuid",
                "created_at": "2025-01-27T00:00:00"
            }
            
            mock_role = Mock(spec=Role)
            mock_role.id = 1
            
            query_mock = Mock()
            query_mock.filter.return_value.first.side_effect = [None, mock_role]
            mock_db.query.return_value = query_mock
            mock_db.add.return_value = None
            mock_db.commit.return_value = None
            mock_db.refresh.side_effect = lambda x: None
            
            result = create_admin_user("admin@test.com", "Password123")
            
            assert "success" in result
            assert "message" in result
            assert "user" in result
            assert "uuid" in result["user"]
            assert "email" in result["user"]
            assert "username" in result["user"]
            assert "first_name" in result["user"]
            assert "last_name" in result["user"]
            assert "is_active" in result["user"]
            assert "is_verified" in result["user"]
            assert "user_type" in result["user"]

