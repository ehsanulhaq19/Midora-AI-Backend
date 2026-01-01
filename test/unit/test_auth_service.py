import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta
from app.services.auth_service import AuthService
from app.schemas.user import UserCreate, UserLogin, RefreshToken
from fastapi import HTTPException

class TestAuthService:
    def setup_method(self):
        """Setup method for each test"""
        self.mock_db = Mock()
        self.auth_service = AuthService(self.mock_db)

    def test_create_access_token(self):
        """Test creating access token"""
        data = {"sub": "test@example.com"}
        token = self.auth_service.create_access_token(data)
        assert isinstance(token, str)
        assert len(token) > 0

    def test_create_refresh_token(self):
        """Test creating refresh token"""
        data = {"sub": "test@example.com"}
        token = self.auth_service.create_refresh_token(data)
        assert isinstance(token, str)
        assert len(token) > 0

    def test_verify_token_valid(self):
        """Test verifying valid token"""
        data = {"sub": "test@example.com"}
        token = self.auth_service.create_access_token(data)
        payload = self.auth_service.verify_token(token)
        assert payload is not None
        assert payload["sub"] == "test@example.com"

    def test_verify_token_invalid(self):
        """Test verifying invalid token"""
        payload = self.auth_service.verify_token("invalid_token")
        assert payload is None

    def test_hash_token(self):
        """Test token hashing"""
        token = "test_token"
        hashed = self.auth_service.hash_token(token)
        assert isinstance(hashed, str)
        assert len(hashed) == 64

    def test_authenticate_user_success(self):
        """Test successful user authentication"""
        mock_user = Mock()
        mock_user.id = 1
        mock_user.email = "test@example.com"
        mock_user.username = "testuser"
        mock_user.hashed_password = "hashed_password"
        
        self.auth_service.user_repository.get_user_by_email.return_value = mock_user
        self.auth_service.user_repository.verify_password.return_value = True
        
        result = self.auth_service.authenticate_user("test@example.com", "password")
        assert result is not None
        assert result["id"] == 1
        assert result["email"] == "test@example.com"

    def test_authenticate_user_invalid_email(self):
        """Test authentication with invalid email"""
        self.auth_service.user_repository.get_user_by_email.return_value = None
        
        result = self.auth_service.authenticate_user("invalid@example.com", "password")
        assert result is None

    def test_authenticate_user_invalid_password(self):
        """Test authentication with invalid password"""
        mock_user = Mock()
        mock_user.hashed_password = "hashed_password"
        
        self.auth_service.user_repository.get_user_by_email.return_value = mock_user
        self.auth_service.user_repository.verify_password.return_value = False
        
        result = self.auth_service.authenticate_user("test@example.com", "wrong_password")
        assert result is None

    def test_register_user_success(self):
        """Test successful user registration with role assignment"""
        user_data = UserCreate(
            email="test@example.com", 
            first_name="John", 
            last_name="Doe", 
            password="password"
        )
        mock_user = Mock()
        mock_user.id = 1
        mock_user.email = "test@example.com"
        mock_user.username = "johndoe123"
        mock_user.first_name = "John"
        mock_user.last_name = "Doe"
        mock_user.is_active = True
        mock_user.is_verified = False
        mock_user.created_at = datetime.utcnow()
        mock_user.uuid = "test-uuid-123"
        
        mock_user_role = Mock()
        mock_user_role.id = 1
        mock_user_role.name = "user"
        mock_user_role.description = "Standard user role with basic access"
        
        self.auth_service.user_repository.get_user_by_email.return_value = None
        self.auth_service.user_repository.create_user.return_value = mock_user
        self.auth_service.role_repository.get_role_by_name.return_value = mock_user_role
        self.auth_service.role_repository.assign_role_to_user.return_value = Mock()
        self.auth_service.otp_service.generate_and_send_otp.return_value = True
        self.auth_service.validate_password.return_value = True
        
        # Mock subscription-related repositories
        with patch('app.services.auth_service.SubscriptionPlanRepository') as mock_plan_repo, \
             patch('app.services.auth_service.SubscriptionRepository') as mock_sub_repo, \
             patch('app.services.auth_service.UserCreditsRepository') as mock_credits_repo:
            
            # Mock free plan
            mock_free_plan = Mock()
            mock_free_plan.id = 1
            mock_free_plan.credits_per_month = 100
            mock_plan_instance = Mock()
            mock_plan_instance.get_plan_by_name.return_value = mock_free_plan
            mock_plan_repo.return_value = mock_plan_instance
            
            # Mock subscription
            mock_subscription = Mock()
            mock_subscription.id = 1
            mock_sub_instance = Mock()
            mock_sub_instance.create_subscription.return_value = mock_subscription
            mock_sub_repo.return_value = mock_sub_instance
            
            # Mock credits repository
            mock_credits_instance = Mock()
            mock_credits_repo.return_value = mock_credits_instance
            
            result = self.auth_service.register_user(user_data)
            assert result["success"] is True
            assert result["data"]["email"] == "test@example.com"
            assert result["data"]["username"] == "johndoe123"
            assert result["data"]["first_name"] == "John"
            assert result["data"]["last_name"] == "Doe"
            
            # Verify role assignment was called
            self.auth_service.role_repository.get_role_by_name.assert_called_once_with("user")
            self.auth_service.role_repository.assign_role_to_user.assert_called_once_with(1, mock_user_role.id)

    def test_register_user_email_exists(self):
        """Test registration with existing email"""
        user_data = UserCreate(
            email="existing@example.com", 
            first_name="John", 
            last_name="Doe", 
            password="password"
        )
        
        self.auth_service.user_repository.get_user_by_email.return_value = Mock()
        
        result = self.auth_service.register_user(user_data)
        assert result["success"] is False
        assert result["error_type"] == "EMAIL_ALREADY_REGISTERED"
    
    def test_register_user_creates_role_if_not_exists(self):
        """Test that user role is created if it doesn't exist during registration"""
        user_data = UserCreate(
            email="test@example.com", 
            first_name="John", 
            last_name="Doe", 
            password="password"
        )
        mock_user = Mock()
        mock_user.id = 1
        mock_user.email = "test@example.com"
        mock_user.username = "johndoe123"
        mock_user.first_name = "John"
        mock_user.last_name = "Doe"
        mock_user.is_active = True
        mock_user.is_verified = False
        mock_user.created_at = datetime.utcnow()
        mock_user.uuid = "test-uuid-123"
        
        mock_created_role = Mock()
        mock_created_role.id = 1
        mock_created_role.name = "user"
        
        mock_assigned_role = Mock()
        
        self.auth_service.user_repository.get_user_by_email.return_value = None
        self.auth_service.user_repository.create_user.return_value = mock_user
        self.auth_service.role_repository.get_role_by_name.return_value = None
        self.auth_service.role_repository.create_role.return_value = mock_created_role
        self.auth_service.role_repository.assign_role_to_user.return_value = mock_assigned_role
        self.auth_service.otp_service.generate_and_send_otp.return_value = True
        self.auth_service.validate_password.return_value = True
        
        # Mock subscription-related repositories
        with patch('app.services.auth_service.SubscriptionPlanRepository') as mock_plan_repo, \
             patch('app.services.auth_service.SubscriptionRepository') as mock_sub_repo, \
             patch('app.services.auth_service.UserCreditsRepository') as mock_credits_repo:
            
            # Mock free plan
            mock_free_plan = Mock()
            mock_free_plan.id = 1
            mock_free_plan.credits_per_month = 100
            mock_plan_instance = Mock()
            mock_plan_instance.get_plan_by_name.return_value = mock_free_plan
            mock_plan_repo.return_value = mock_plan_instance
            
            # Mock subscription
            mock_subscription = Mock()
            mock_subscription.id = 1
            mock_sub_instance = Mock()
            mock_sub_instance.create_subscription.return_value = mock_subscription
            mock_sub_repo.return_value = mock_sub_instance
            
            # Mock credits repository
            mock_credits_instance = Mock()
            mock_credits_repo.return_value = mock_credits_instance
            
            result = self.auth_service.register_user(user_data)
            assert result["success"] is True
            
            # Verify role was created and assigned
            self.auth_service.role_repository.get_role_by_name.assert_called_once_with("user")
            self.auth_service.role_repository.create_role.assert_called_once_with(
                name="user",
                description="Standard user role with basic access"
            )
            self.auth_service.role_repository.assign_role_to_user.assert_called_once_with(1, mock_created_role.id)

    def test_login_user_success(self):
        """Test successful user login"""
        user_data = UserLogin(email="test@example.com", password="password")
        mock_user = Mock()
        mock_user.id = 1
        mock_user.email = "test@example.com"
        mock_user.is_active = True
        mock_user.is_verified = True
        mock_user.user_type = 1  # Regular user type
        
        self.auth_service.authenticate_user = Mock(return_value={"id": 1, "email": "test@example.com", "username": "testuser"})
        self.auth_service.user_repository.get_user_by_id.return_value = mock_user
        self.auth_service.user_repository.update_user_tokens.return_value = True
        
        result = self.auth_service.login_user(user_data)
        assert "access_token" in result
        assert "refresh_token" in result
        assert result.token_type == "bearer"

    def test_login_user_invalid_credentials(self):
        """Test login with invalid credentials"""
        user_data = UserLogin(email="test@example.com", password="wrong_password")
        
        self.auth_service.authenticate_user = Mock(return_value=None)
        
        with pytest.raises(HTTPException) as exc_info:
            self.auth_service.login_user(user_data)
        assert exc_info.value.status_code == 401
        assert "Incorrect email or password" in str(exc_info.value.detail)

    def test_login_user_inactive_account(self):
        """Test login with inactive account"""
        user_data = UserLogin(email="test@example.com", password="password")
        mock_user = Mock()
        mock_user.is_active = False
        
        self.auth_service.authenticate_user = Mock(return_value={"id": 1, "email": "test@example.com", "username": "testuser"})
        self.auth_service.user_repository.get_user_by_id.return_value = mock_user
        
        with pytest.raises(HTTPException) as exc_info:
            self.auth_service.login_user(user_data)
        assert exc_info.value.status_code == 401
        assert "User account is disabled" in str(exc_info.value.detail)

    def test_login_user_restricted_user_type(self):
        """Test login with restricted user type (bot users cannot login)"""
        user_data = UserLogin(email="bot@example.com", password="password")
        mock_user = Mock()
        mock_user.id = 1
        mock_user.email = "bot@example.com"
        mock_user.is_active = True
        mock_user.is_verified = True
        mock_user.user_type = 2  # Bot user type
        
        self.auth_service.authenticate_user = Mock(return_value={"id": 1, "email": "bot@example.com", "username": "botuser"})
        self.auth_service.user_repository.get_user_by_id.return_value = mock_user
        
        with pytest.raises(HTTPException) as exc_info:
            self.auth_service.login_user(user_data)
        assert exc_info.value.status_code == 403
        assert "You do not have sufficient permissions" in str(exc_info.value.detail) 