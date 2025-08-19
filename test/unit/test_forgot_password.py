import pytest
from unittest.mock import Mock, patch, MagicMock
from sqlalchemy.orm import Session
from app.services.auth_service import AuthService
from app.services.otp_service import OTPService
from app.repositories.user_repository import UserRepository
from app.schemas.user import ForgotPasswordRequest, PasswordResetRequest
from app.models.verify_token import VERIFY_TOKEN_TYPES
from app.constants.error_types import (
    ERROR_EMAIL_NOT_FOUND,
    ERROR_EMAIL_SEND_FAILED,
    ERROR_INVALID_OTP,
    ERROR_PASSWORD_TOO_WEAK,
    ERROR_USER_NOT_FOUND,
    ERROR_PASSWORD_RESET_FAILED
)


class TestForgotPassword:
    """Test cases for forgot password functionality"""

    @pytest.fixture
    def mock_db(self):
        """Mock database session"""
        return Mock(spec=Session)

    @pytest.fixture
    def mock_user_repository(self):
        """Mock user repository"""
        return Mock(spec=UserRepository)

    @pytest.fixture
    def mock_otp_service(self):
        """Mock OTP service"""
        return Mock(spec=OTPService)

    @pytest.fixture
    def auth_service(self, mock_db, mock_user_repository, mock_otp_service):
        """Auth service with mocked dependencies"""
        service = AuthService(mock_db)
        service.user_repository = mock_user_repository
        service.otp_service = mock_otp_service
        return service

    def test_validate_password_success(self, auth_service):
        """Test password validation with valid password"""
        valid_password = "SecurePass123!"
        result = auth_service.validate_password(valid_password)
        assert result is True

    def test_validate_password_too_short(self, auth_service):
        """Test password validation with password too short"""
        short_password = "Short1!"
        result = auth_service.validate_password(short_password)
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_PASSWORD_TOO_WEAK
        assert result["error"]["error_id"] == "PWD_001"

    def test_validate_password_no_uppercase(self, auth_service):
        """Test password validation with no uppercase letter"""
        password = "securepass123!"
        result = auth_service.validate_password(password)
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_PASSWORD_TOO_WEAK
        assert result["error"]["error_id"] == "PWD_002"

    def test_validate_password_no_lowercase(self, auth_service):
        """Test password validation with no lowercase letter"""
        password = "SECUREPASS123!"
        result = auth_service.validate_password(password)
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_PASSWORD_TOO_WEAK
        assert result["error"]["error_id"] == "PWD_003"

    def test_validate_password_no_digit(self, auth_service):
        """Test password validation with no digit"""
        password = "SecurePass!"
        result = auth_service.validate_password(password)
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_PASSWORD_TOO_WEAK
        assert result["error"]["error_id"] == "PWD_004"

    def test_validate_password_no_special_char(self, auth_service):
        """Test password validation with no special character"""
        password = "SecurePass123"
        result = auth_service.validate_password(password)
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_PASSWORD_TOO_WEAK
        assert result["error"]["error_id"] == "PWD_005"

    def test_forgot_password_success(self, auth_service, mock_user_repository, mock_otp_service):
        """Test successful forgot password request"""
        # Mock user
        mock_user = Mock()
        mock_user.email = "test@example.com"
        mock_user_repository.get_user_by_email.return_value = mock_user

        # Mock OTP service
        mock_otp_service.generate_and_send_forgot_password_otp.return_value = True

        # Test
        result = auth_service.forgot_password("test@example.com")

        # Assertions
        assert result["message"] == "Password reset code has been sent to your email address."
        assert result["email"] == "test@example.com"
        mock_user_repository.get_user_by_email.assert_called_once_with("test@example.com")
        mock_otp_service.generate_and_send_forgot_password_otp.assert_called_once_with(
            "test@example.com", mock_user.id
        )

    def test_forgot_password_email_not_found(self, auth_service, mock_user_repository):
        """Test forgot password with non-existent email"""
        # Mock user not found
        mock_user_repository.get_user_by_email.return_value = None

        # Test
        result = auth_service.forgot_password("nonexistent@example.com")

        # Assertions
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_EMAIL_NOT_FOUND
        assert result["error"]["error_id"] == "FP_001"
        mock_user_repository.get_user_by_email.assert_called_once_with("nonexistent@example.com")

    def test_forgot_password_email_send_failed(self, auth_service, mock_user_repository, mock_otp_service):
        """Test forgot password when email sending fails"""
        # Mock user
        mock_user = Mock()
        mock_user.email = "test@example.com"
        mock_user_repository.get_user_by_email.return_value = mock_user

        # Mock OTP service failure
        mock_otp_service.generate_and_send_forgot_password_otp.return_value = False

        # Test
        result = auth_service.forgot_password("test@example.com")

        # Assertions
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_EMAIL_SEND_FAILED
        assert result["error"]["error_id"] == "FP_002"

    def test_reset_password_success(self, auth_service, mock_user_repository, mock_otp_service):
        """Test successful password reset"""
        # Mock user
        mock_user = Mock()
        mock_user.email = "test@example.com"
        mock_user_repository.get_user_by_email.return_value = mock_user

        # Mock OTP verification success
        mock_otp_service.verify_otp.return_value = {
            "success": True,
            "message": "OTP verified successfully"
        }

        # Mock password update success
        mock_user_repository.update_user_password.return_value = True

        # Test
        result = auth_service.reset_password("test@example.com", "123456", "NewSecurePass123!")

        # Assertions
        assert result["message"] == "Password has been successfully reset."
        assert result["email"] == "test@example.com"
        mock_otp_service.verify_otp.assert_called_once()
        mock_user_repository.update_user_password.assert_called_once_with(mock_user.id, "NewSecurePass123!")

    def test_reset_password_weak_password(self, auth_service):
        """Test password reset with weak password"""
        # Test
        result = auth_service.reset_password("test@example.com", "123456", "weak")

        # Assertions
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_PASSWORD_TOO_WEAK

    def test_reset_password_invalid_otp(self, auth_service, mock_user_repository, mock_otp_service):
        """Test password reset with invalid OTP"""
        # Mock user
        mock_user = Mock()
        mock_user.email = "test@example.com"
        mock_user_repository.get_user_by_email.return_value = mock_user

        # Mock OTP verification failure
        mock_otp_service.verify_otp.return_value = {
            "success": False,
            "error": {
                "type": ERROR_INVALID_OTP,
                "message": "Invalid or expired OTP code.",
                "status_code": 400,
                "error_id": "OTP_VERIFY_002"
            }
        }

        # Test
        result = auth_service.reset_password("test@example.com", "invalid", "NewSecurePass123!")

        # Assertions
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_INVALID_OTP

    def test_reset_password_user_not_found(self, auth_service, mock_user_repository, mock_otp_service):
        """Test password reset when user not found during password update"""
        # Mock user for OTP verification
        mock_user = Mock()
        mock_user.email = "test@example.com"
        mock_user_repository.get_user_by_email.return_value = mock_user

        # Mock OTP verification success
        mock_otp_service.verify_otp.return_value = {
            "success": True,
            "message": "OTP verified successfully"
        }

        # Mock user not found during password update
        mock_user_repository.get_user_by_email.side_effect = [mock_user, None]

        # Test
        result = auth_service.reset_password("test@example.com", "123456", "NewSecurePass123!")

        # Assertions
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_USER_NOT_FOUND
        assert result["error"]["error_id"] == "RP_001"

    def test_reset_password_update_failed(self, auth_service, mock_user_repository, mock_otp_service):
        """Test password reset when password update fails"""
        # Mock user
        mock_user = Mock()
        mock_user.email = "test@example.com"
        mock_user_repository.get_user_by_email.return_value = mock_user

        # Mock OTP verification success
        mock_otp_service.verify_otp.return_value = {
            "success": True,
            "message": "OTP verified successfully"
        }

        # Mock password update failure
        mock_user_repository.update_user_password.return_value = False

        # Test
        result = auth_service.reset_password("test@example.com", "123456", "NewSecurePass123!")

        # Assertions
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_PASSWORD_RESET_FAILED
        assert result["error"]["error_id"] == "RP_002"


class TestOTPServiceForgotPassword:
    """Test cases for OTP service forgot password functionality"""

    @pytest.fixture
    def mock_db(self):
        """Mock database session"""
        return Mock(spec=Session)

    @pytest.fixture
    def mock_user_repository(self):
        """Mock user repository"""
        return Mock(spec=UserRepository)

    @pytest.fixture
    def mock_otp_repository(self):
        """Mock OTP repository"""
        return Mock(spec=OTPService)

    @pytest.fixture
    def mock_email_service(self):
        """Mock email service"""
        return Mock()

    @pytest.fixture
    def otp_service(self, mock_db, mock_user_repository, mock_otp_repository, mock_email_service):
        """OTP service with mocked dependencies"""
        service = OTPService(mock_db)
        service.user_repository = mock_user_repository
        service.otp_repository = mock_otp_repository
        service.email_service = mock_email_service
        return service

    @patch('app.services.otp_service.Template')
    @patch('builtins.open', create=True)
    def test_send_forgot_password_email_success(self, mock_open, mock_template, otp_service, mock_email_service):
        """Test successful forgot password email sending"""
        # Mock file reading
        mock_open.return_value.__enter__.return_value.read.return_value = "template content"
        
        # Mock template rendering
        mock_template_instance = Mock()
        mock_template_instance.render.return_value = "rendered html"
        mock_template.return_value = mock_template_instance
        
        # Mock email service
        mock_email_service.send_email.return_value = True

        # Test
        result = otp_service.send_forgot_password_email("test@example.com", "John Doe", "123456")

        # Assertions
        assert result is True
        mock_email_service.send_email.assert_called_once_with(
            to_email="test@example.com",
            subject="Reset Your Password - Midora AI",
            message="rendered html"
        )

    def test_send_forgot_password_email_failure(self, otp_service, mock_email_service):
        """Test forgot password email sending failure"""
        # Mock email service failure
        mock_email_service.send_email.return_value = False

        # Test
        result = otp_service.send_forgot_password_email("test@example.com", "John Doe", "123456")

        # Assertions
        assert result is False

    def test_generate_and_send_forgot_password_otp_success(self, otp_service, mock_user_repository, mock_otp_repository):
        """Test successful forgot password OTP generation and sending"""
        # Mock user
        mock_user = Mock()
        mock_user.first_name = "John"
        mock_user.last_name = "Doe"
        mock_user_repository.get_user_by_id.return_value = mock_user

        # Mock OTP repository
        mock_otp_repository.create_verify_token.return_value = None

        # Mock email sending
        with patch.object(otp_service, 'send_forgot_password_email', return_value=True):
            result = otp_service.generate_and_send_forgot_password_otp("test@example.com", 1)

        # Assertions
        assert result is True
        mock_otp_repository.invalidate_user_tokens_by_type.assert_called_once_with(1, VERIFY_TOKEN_TYPES["FORGOT_PASSWORD"])
        mock_otp_repository.create_verify_token.assert_called_once()

    def test_generate_and_send_forgot_password_otp_user_not_found(self, otp_service, mock_user_repository):
        """Test forgot password OTP generation when user not found"""
        # Mock user not found
        mock_user_repository.get_user_by_id.return_value = None

        # Test
        result = otp_service.generate_and_send_forgot_password_otp("test@example.com", 999)

        # Assertions
        assert result is False
        mock_user_repository.get_user_by_id.assert_called_once_with(999)


class TestPasswordValidation:
    """Test cases for password validation in registration"""

    @pytest.fixture
    def mock_db(self):
        """Mock database session"""
        return Mock(spec=Session)

    @pytest.fixture
    def auth_service(self, mock_db):
        """Auth service instance"""
        return AuthService(mock_db)

    def test_register_user_with_weak_password(self, auth_service):
        """Test user registration with weak password"""
        from app.schemas.user import UserCreate
        
        # Create user data with weak password
        user_data = UserCreate(
            email="test@example.com",
            password="weak",
            first_name="John",
            last_name="Doe"
        )

        # Test
        result = auth_service.register_user(user_data)

        # Assertions
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_PASSWORD_TOO_WEAK

    def test_register_user_with_strong_password(self, auth_service):
        """Test user registration with strong password"""
        from app.schemas.user import UserCreate
        
        # Create user data with strong password
        user_data = UserCreate(
            email="test@example.com",
            password="SecurePass123!",
            first_name="John",
            last_name="Doe"
        )

        # Mock user repository methods
        auth_service.user_repository.get_user_by_email.return_value = None
        auth_service.user_repository.create_user.return_value = Mock()
        auth_service.otp_service.generate_and_send_otp.return_value = True

        # Test
        result = auth_service.register_user(user_data)

        # Assertions
        assert "uuid" in result
        assert result["email"] == "test@example.com"
        assert result["message"] == "Registration successful. Please check your email for verification code." 