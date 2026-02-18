"""
Unit tests for Onboarding Service
"""

import pytest
from unittest.mock import Mock, patch
from sqlalchemy.orm import Session

from app.services.onboarding_service import OnboardingService
from app.schemas.onboarding import OnboardingRequest
from app.constants.error_types import (
    ERROR_INVALID_INPUT,
    ERROR_USER_NOT_FOUND,
    ERROR_INTERNAL_SERVER_ERROR
)


class TestOnboardingService:
    """Test cases for Onboarding Service"""

    @pytest.fixture
    def mock_db(self):
        """Mock database session"""
        return Mock(spec=Session)

    @pytest.fixture
    def mock_auth_service(self):
        """Mock auth service"""
        mock_service = Mock()
        mock_service.get_current_user.return_value = {"id": 1, "email": "test@example.com"}
        return mock_service

    @pytest.fixture
    def mock_user_repository(self):
        """Mock user repository"""
        mock_repo = Mock()
        mock_user = Mock()
        mock_user.id = 1
        mock_user.meta_data = {}
        mock_repo.get_user_by_id.return_value = mock_user
        mock_repo.update_user.return_value = mock_user
        return mock_repo

    @pytest.fixture
    def onboarding_service(self, mock_db, mock_auth_service, mock_user_repository):
        """Onboarding service with mocked dependencies"""
        with patch('app.services.onboarding_service.AuthService', return_value=mock_auth_service), \
             patch('app.services.onboarding_service.UserRepository', return_value=mock_user_repository):
            service = OnboardingService(mock_db)
            service.auth_service = mock_auth_service
            service.user_repository = mock_user_repository
            return service

    def test_onboard_user_success(self, onboarding_service, mock_auth_service, mock_user_repository):
        """Test successful user onboarding"""
        # Arrange
        token = "valid_token"
        onboarding_data = OnboardingRequest(
            full_name="John Doe",
            profession=["Software Engineer", "Research & Analysis"]
        )
        
        # Act
        result = onboarding_service.onboard_user(token, onboarding_data)
        
        # Assert
        assert result["success"] is True
        assert result["data"]["message"] == "User onboarding completed successfully"
        assert result["data"]["is_onboarded"] is True
        
        # Verify that update_user was called with correct data
        mock_user_repository.update_user.assert_called_once()
        call_args = mock_user_repository.update_user.call_args
        assert call_args[0][0] == 1  # user_id
        update_data = call_args[0][1]
        assert update_data["first_name"] == "John"
        assert update_data["last_name"] == "Doe"
        assert update_data["is_onboarded"] is True
        assert update_data["meta_data"]["profession"] == ["Software Engineer", "Research & Analysis"]

    def test_onboard_user_invalid_token(self, onboarding_service, mock_auth_service):
        """Test onboarding with invalid token"""
        # Arrange
        token = "invalid_token"
        onboarding_data = OnboardingRequest(
            full_name="John Doe",
            profession=["Software Engineer"]
        )
        mock_auth_service.get_current_user.return_value = None
        
        # Act
        result = onboarding_service.onboard_user(token, onboarding_data)
        
        # Assert
        assert result["success"] is False
        assert result["error_type"] == ERROR_INVALID_INPUT
        assert "Invalid or expired token" in result["error_message"]

    def test_onboard_user_not_found(self, onboarding_service, mock_auth_service, mock_user_repository):
        """Test onboarding when user is not found"""
        # Arrange
        token = "valid_token"
        onboarding_data = OnboardingRequest(
            full_name="John Doe",
            profession=["Software Engineer"]
        )
        mock_user_repository.get_user_by_id.return_value = None
        
        # Act
        result = onboarding_service.onboard_user(token, onboarding_data)
        
        # Assert
        assert result["success"] is False
        assert result["error_type"] == ERROR_USER_NOT_FOUND
        assert result["error_id"] == "ONBOARD_002"

    def test_onboard_user_update_failed(self, onboarding_service, mock_auth_service, mock_user_repository):
        """Test onboarding when user update fails"""
        # Arrange
        token = "valid_token"
        onboarding_data = OnboardingRequest(
            full_name="John Doe",
            profession=["Software Engineer"]
        )
        mock_user_repository.update_user.return_value = None
        
        # Act
        result = onboarding_service.onboard_user(token, onboarding_data)
        
        # Assert
        assert result["success"] is False
        assert result["error_type"] == ERROR_INTERNAL_SERVER_ERROR
        assert "Failed to update user profile" in result["error_message"]
        assert result["error_id"] == "ONBOARD_003"

    def test_onboard_user_single_name(self, onboarding_service, mock_auth_service, mock_user_repository):
        """Test onboarding with single name"""
        # Arrange
        token = "valid_token"
        onboarding_data = OnboardingRequest(
            full_name="John",
            profession=["Software Engineer"]
        )
        
        # Act
        result = onboarding_service.onboard_user(token, onboarding_data)
        
        # Assert
        assert result["success"] is True
        
        # Verify name splitting
        call_args = mock_user_repository.update_user.call_args
        update_data = call_args[0][1]
        assert update_data["first_name"] == "John"
        assert update_data["last_name"] == ""

    def test_onboard_user_multiple_names(self, onboarding_service, mock_auth_service, mock_user_repository):
        """Test onboarding with multiple names"""
        # Arrange
        token = "valid_token"
        onboarding_data = OnboardingRequest(
            full_name="John Michael Doe",
            profession=["Software Engineer"]
        )
        
        # Act
        result = onboarding_service.onboard_user(token, onboarding_data)
        
        # Assert
        assert result["success"] is True
        
        # Verify name splitting
        call_args = mock_user_repository.update_user.call_args
        update_data = call_args[0][1]
        assert update_data["first_name"] == "John"
        assert update_data["last_name"] == "Michael Doe"

    def test_onboard_user_existing_meta_data(self, onboarding_service, mock_auth_service, mock_user_repository):
        """Test onboarding when user has existing meta_data"""
        # Arrange
        token = "valid_token"
        onboarding_data = OnboardingRequest(
            full_name="John Doe",
            profession=["Software Engineer"]
        )
        
        # Mock user with existing meta_data
        mock_user = Mock()
        mock_user.id = 1
        mock_user.meta_data = {"existing_field": "existing_value"}
        mock_user_repository.get_user_by_id.return_value = mock_user
        
        # Act
        result = onboarding_service.onboard_user(token, onboarding_data)
        
        # Assert
        assert result["success"] is True
        
        # Verify meta_data is preserved and updated
        call_args = mock_user_repository.update_user.call_args
        update_data = call_args[0][1]
        assert update_data["meta_data"]["existing_field"] == "existing_value"
        assert update_data["meta_data"]["profession"] == ["Software Engineer"]

    def test_onboard_user_exception_handling(self, onboarding_service, mock_auth_service):
        """Test onboarding exception handling"""
        # Arrange
        token = "valid_token"
        onboarding_data = OnboardingRequest(
            full_name="John Doe",
            profession=["Software Engineer"]
        )
        mock_auth_service.get_current_user.side_effect = Exception("Database error")
        
        # Act
        result = onboarding_service.onboard_user(token, onboarding_data)
        
        # Assert
        assert result["success"] is False
        assert result["error_type"] == ERROR_INTERNAL_SERVER_ERROR
        assert "Onboarding failed: Database error" in result["error_message"]
        assert result["error_id"] == "ONBOARD_004"
