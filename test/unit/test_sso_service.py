import pytest
from unittest.mock import Mock, patch, MagicMock
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from app.services.sso_service import SSOService
from app.models.sso_provider import SSOProvider, SSO_PROVIDER_GOOGLE, SSO_PROVIDER_MICROSOFT, SSO_PROVIDER_GITHUB
from app.models.user import User, USER_TYPE_USER
from app.schemas.sso import SSOProviderInfo
from app.constants.error_types import ERROR_EXTERNAL_SERVICE_ERROR, ERROR_INTERNAL_SERVER_ERROR


class TestSSOService:
    """
    Test cases for SSO service functionality.
    """
    
    @pytest.fixture
    def mock_db(self):
        """
        Mock database session.
        """
        return Mock(spec=Session)
    
    @pytest.fixture
    def sso_service(self, mock_db):
        """
        SSO service instance with mocked dependencies.
        """
        with patch('app.services.sso_service.SSOProviderRepository'), \
             patch('app.services.sso_service.UserRepository'), \
             patch('app.services.sso_service.AuthService'):
            service = SSOService(mock_db)
            service.sso_repository = Mock()
            service.user_repository = Mock()
            service.auth_service = Mock()
            return service
    
    def test_get_google_auth_url(self, sso_service):
        """
        Test Google OAuth URL generation.
        """
        with patch('app.services.sso_service.settings') as mock_settings:
            mock_settings.google_client_id = "test_client_id"
            mock_settings.google_redirect_uri = "http://localhost:8000/callback"
            
            auth_url = sso_service.get_google_auth_url()
            
            assert "accounts.google.com" in auth_url
            assert "client_id=test_client_id" in auth_url
            assert "redirect_uri=http%3A//localhost%3A8000/callback" in auth_url
            assert "scope=openid+email+profile" in auth_url
            assert "response_type=code" in auth_url
    
    def test_get_google_auth_url_with_state(self, sso_service):
        """
        Test Google OAuth URL generation with state parameter.
        """
        with patch('app.services.sso_service.settings') as mock_settings:
            mock_settings.google_client_id = "test_client_id"
            mock_settings.google_redirect_uri = "http://localhost:8000/callback"
            
            state = "test_state_123"
            auth_url = sso_service.get_google_auth_url(state)
            
            assert f"state={state}" in auth_url
    
    def test_get_microsoft_auth_url(self, sso_service):
        """
        Test Microsoft OAuth URL generation.
        """
        with patch('app.services.sso_service.settings') as mock_settings:
            mock_settings.microsoft_client_id = "test_client_id"
            mock_settings.microsoft_redirect_uri = "http://localhost:8000/callback"
            mock_settings.microsoft_tenant_id = "common"
            
            auth_url = sso_service.get_microsoft_auth_url()
            
            assert "login.microsoftonline.com" in auth_url
            assert "common" in auth_url
            assert "client_id=test_client_id" in auth_url
            assert "redirect_uri=http%3A//localhost%3A8000/callback" in auth_url
            assert "scope=openid+email+profile" in auth_url
            assert "response_type=code" in auth_url
    
    @patch('app.services.sso_service.requests.post')
    def test_exchange_google_code_for_token_success(self, mock_post, sso_service):
        """
        Test successful Google code exchange for token.
        """
        mock_response = Mock()
        mock_response.json.return_value = {
            "access_token": "test_access_token",
            "token_type": "Bearer",
            "expires_in": 3600
        }
        mock_response.raise_for_status.return_value = None
        mock_post.return_value = mock_response
        
        with patch('app.services.sso_service.settings') as mock_settings:
            mock_settings.google_client_id = "test_client_id"
            mock_settings.google_client_secret = "test_client_secret"
            mock_settings.google_redirect_uri = "http://localhost:8000/callback"
            
            result = sso_service.exchange_google_code_for_token("test_code")
            
            assert result["access_token"] == "test_access_token"
            assert result["token_type"] == "Bearer"
            mock_post.assert_called_once()
    
    @patch('app.services.sso_service.requests.post')
    def test_exchange_google_code_for_token_failure(self, mock_post, sso_service):
        """
        Test Google code exchange failure.
        """
        mock_post.side_effect = Exception("Network error")
        
        with pytest.raises(Exception) as exc_info:
            sso_service.exchange_google_code_for_token("test_code")
        
        assert "Network error" in str(exc_info.value)
    
    @patch('app.services.sso_service.requests.get')
    def test_get_google_user_info_success(self, mock_get, sso_service):
        """
        Test successful Google user info retrieval.
        """
        mock_response = Mock()
        mock_response.json.return_value = {
            "id": "google_user_123",
            "email": "test@example.com",
            "name": "Test User",
            "given_name": "Test",
            "family_name": "User",
            "picture": "https://example.com/picture.jpg"
        }
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response
        
        result = sso_service.get_google_user_info("test_access_token")
        
        assert isinstance(result, SSOProviderInfo)
        assert result.provider_user_id == "google_user_123"
        assert result.email == "test@example.com"
        assert result.name == "Test User"
        assert result.first_name == "Test"
        assert result.last_name == "User"
        assert result.picture_url == "https://example.com/picture.jpg"
    
    @patch('app.services.sso_service.requests.get')
    def test_get_microsoft_user_info_success(self, mock_get, sso_service):
        """
        Test successful Microsoft user info retrieval.
        """
        mock_response = Mock()
        mock_response.json.return_value = {
            "id": "microsoft_user_123",
            "mail": "test@example.com",
            "displayName": "Test User",
            "givenName": "Test",
            "surname": "User"
        }
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response
        
        result = sso_service.get_microsoft_user_info("test_access_token")
        
        assert isinstance(result, SSOProviderInfo)
        assert result.provider_user_id == "microsoft_user_123"
        assert result.email == "test@example.com"
        assert result.name == "Test User"
        assert result.first_name == "Test"
        assert result.last_name == "User"
    
    def test_process_sso_authentication_existing_user(self, sso_service):
        """
        Test SSO authentication with existing user.
        """
        # Mock existing SSO provider
        mock_sso_provider = Mock(spec=SSOProvider)
        mock_sso_provider.user_id = 1
        mock_sso_provider.id = 1
        
        # Mock existing user
        mock_user = Mock(spec=User)
        mock_user.id = 1
        mock_user.email = "test@example.com"
        mock_user.uuid = "test-uuid-123"
        mock_user.username = "testuser"
        mock_user.first_name = "Test"
        mock_user.last_name = "User"
        mock_user.is_active = True
        mock_user.is_verified = True
        mock_user.user_type = USER_TYPE_USER
        
        # Mock repository responses
        sso_service.sso_repository.get_sso_provider_by_provider_user_id.return_value = mock_sso_provider
        sso_service.user_repository.get_user_by_id.return_value = mock_user
        sso_service.auth_service.create_access_token.return_value = "test_access_token"
        sso_service.auth_service.create_refresh_token.return_value = "test_refresh_token"
        sso_service.auth_service.hash_token.return_value = "hashed_token"
        
        # Mock user info
        user_info = SSOProviderInfo(
            provider_user_id="google_user_123",
            email="test@example.com",
            name="Test User",
            first_name="Test",
            last_name="User"
        )
        
        result = sso_service._process_sso_authentication(SSO_PROVIDER_GOOGLE, user_info)
        
        assert result["success"] is True
        assert "access_token" in result["data"]
        assert "refresh_token" in result["data"]
        assert "user" in result["data"]
        assert result["data"]["user"]["email"] == "test@example.com"
    
    def test_process_sso_authentication_new_user(self, sso_service):
        """
        Test SSO authentication with new user creation.
        """
        # Mock no existing SSO provider
        sso_service.sso_repository.get_sso_provider_by_provider_user_id.return_value = None
        sso_service.user_repository.get_user_by_email.return_value = None
        
        # Mock new user creation
        mock_user = Mock(spec=User)
        mock_user.id = 1
        mock_user.email = "test@example.com"
        mock_user.uuid = "test-uuid-123"
        mock_user.username = "testuser"
        mock_user.first_name = "Test"
        mock_user.last_name = "User"
        mock_user.is_active = True
        mock_user.is_verified = True
        mock_user.user_type = USER_TYPE_USER
        
        sso_service.user_repository.create_user_with_data.return_value = mock_user
        sso_service.user_repository.generate_unique_username.return_value = "testuser"
        sso_service.auth_service.create_access_token.return_value = "test_access_token"
        sso_service.auth_service.create_refresh_token.return_value = "test_refresh_token"
        sso_service.auth_service.hash_token.return_value = "hashed_token"
        
        # Mock SSO provider creation
        mock_sso_provider = Mock(spec=SSOProvider)
        mock_sso_provider.uuid = "sso-uuid-123"
        mock_sso_provider.provider = SSO_PROVIDER_GOOGLE
        mock_sso_provider.provider_user_id = "google_user_123"
        mock_sso_provider.name = "Test User"
        mock_sso_provider.first_name = "Test"
        mock_sso_provider.last_name = "User"
        mock_sso_provider.picture_url = None
        mock_sso_provider.is_active = True
        
        sso_service.sso_repository.create_sso_provider.return_value = mock_sso_provider
        sso_service.sso_repository.get_sso_provider_by_provider_user_id.return_value = mock_sso_provider
        
        # Mock user info
        user_info = SSOProviderInfo(
            provider_user_id="google_user_123",
            email="test@example.com",
            name="Test User",
            first_name="Test",
            last_name="User"
        )
        
        result = sso_service._process_sso_authentication(SSO_PROVIDER_GOOGLE, user_info)
        
        assert result["success"] is True
        assert "access_token" in result["data"]
        assert "refresh_token" in result["data"]
        assert "user" in result["data"]
        assert result["data"]["user"]["email"] == "test@example.com"
        assert "sso_provider" in result["data"]["user"]
    
    def test_get_github_auth_url(self, sso_service):
        """
        Test GitHub OAuth URL generation.
        """
        with patch('app.services.sso_service.settings') as mock_settings:
            mock_settings.github_client_id = "test_client_id"
            mock_settings.github_redirect_uri = "http://localhost:8000/callback"
            
            auth_url = sso_service.get_github_auth_url()
            
            assert "github.com" in auth_url
            assert "login/oauth/authorize" in auth_url
            assert "client_id=test_client_id" in auth_url
            assert "redirect_uri=http%3A//localhost%3A8000/callback" in auth_url
            assert "scope=user%3Aemail" in auth_url
            assert "response_type=code" in auth_url
    
    def test_get_github_auth_url_with_state(self, sso_service):
        """
        Test GitHub OAuth URL generation with state parameter.
        """
        with patch('app.services.sso_service.settings') as mock_settings:
            mock_settings.github_client_id = "test_client_id"
            mock_settings.github_redirect_uri = "http://localhost:8000/callback"
            
            state = "test_state_123"
            auth_url = sso_service.get_github_auth_url(state)
            
            assert f"state={state}" in auth_url
    
    @patch('app.services.sso_service.requests.post')
    def test_exchange_github_code_for_token_success(self, mock_post, sso_service):
        """
        Test successful GitHub code exchange for token.
        """
        mock_response = Mock()
        mock_response.json.return_value = {
            "access_token": "test_access_token",
            "token_type": "bearer",
            "scope": "user:email"
        }
        mock_response.raise_for_status.return_value = None
        mock_post.return_value = mock_response
        
        with patch('app.services.sso_service.settings') as mock_settings:
            mock_settings.github_client_id = "test_client_id"
            mock_settings.github_client_secret = "test_client_secret"
            mock_settings.github_redirect_uri = "http://localhost:8000/callback"
            
            result = sso_service.exchange_github_code_for_token("test_code")
            
            assert result["access_token"] == "test_access_token"
            assert result["token_type"] == "bearer"
            mock_post.assert_called_once()
    
    @patch('app.services.sso_service.requests.post')
    def test_exchange_github_code_for_token_failure(self, mock_post, sso_service):
        """
        Test GitHub code exchange failure.
        """
        mock_post.side_effect = Exception("Network error")
        
        with pytest.raises(Exception) as exc_info:
            sso_service.exchange_github_code_for_token("test_code")
        
        assert "Network error" in str(exc_info.value)
    
    @patch('app.services.sso_service.requests.get')
    def test_get_github_user_info_success(self, mock_get, sso_service):
        """
        Test successful GitHub user info retrieval.
        """
        # Mock user profile response
        mock_user_response = Mock()
        mock_user_response.json.return_value = {
            "id": 12345678,
            "login": "testuser",
            "name": "Test User",
            "email": "test@example.com",
            "avatar_url": "https://avatars.githubusercontent.com/u/12345678?v=4"
        }
        mock_user_response.raise_for_status.return_value = None
        
        # Mock email response
        mock_email_response = Mock()
        mock_email_response.json.return_value = [
            {
                "email": "test@example.com",
                "primary": True,
                "verified": True
            }
        ]
        mock_email_response.raise_for_status.return_value = None
        
        # Configure mock to return different responses for different URLs
        def mock_get_side_effect(url, **kwargs):
            if "user/emails" in url:
                return mock_email_response
            else:
                return mock_user_response
        
        mock_get.side_effect = mock_get_side_effect
        
        result = sso_service.get_github_user_info("test_access_token")
        
        assert isinstance(result, SSOProviderInfo)
        assert result.provider_user_id == "12345678"
        assert result.email == "test@example.com"
        assert result.name == "Test User"
        assert result.first_name == "Test"
        assert result.last_name == "User"
        assert result.picture_url == "https://avatars.githubusercontent.com/u/12345678?v=4"
    
    @patch('app.services.sso_service.requests.get')
    def test_get_github_user_info_no_primary_email(self, mock_get, sso_service):
        """
        Test GitHub user info retrieval when no primary email is set.
        """
        # Mock user profile response
        mock_user_response = Mock()
        mock_user_response.json.return_value = {
            "id": 12345678,
            "login": "testuser",
            "name": "Test User",
            "email": None,
            "avatar_url": "https://avatars.githubusercontent.com/u/12345678?v=4"
        }
        mock_user_response.raise_for_status.return_value = None
        
        # Mock email response with no primary email
        mock_email_response = Mock()
        mock_email_response.json.return_value = [
            {
                "email": "test@example.com",
                "primary": False,
                "verified": True
            }
        ]
        mock_email_response.raise_for_status.return_value = None
        
        # Configure mock to return different responses for different URLs
        def mock_get_side_effect(url, **kwargs):
            if "user/emails" in url:
                return mock_email_response
            else:
                return mock_user_response
        
        mock_get.side_effect = mock_get_side_effect
        
        result = sso_service.get_github_user_info("test_access_token")
        
        assert isinstance(result, SSOProviderInfo)
        assert result.provider_user_id == "12345678"
        assert result.email == "test@example.com"  # Should use first email when no primary
        assert result.name == "Test User"
    
    @patch('app.services.sso_service.requests.get')
    def test_get_github_user_info_no_emails(self, mock_get, sso_service):
        """
        Test GitHub user info retrieval when no emails are available.
        """
        # Mock user profile response
        mock_user_response = Mock()
        mock_user_response.json.return_value = {
            "id": 12345678,
            "login": "testuser",
            "name": "Test User",
            "email": "fallback@example.com",
            "avatar_url": "https://avatars.githubusercontent.com/u/12345678?v=4"
        }
        mock_user_response.raise_for_status.return_value = None
        
        # Mock empty email response
        mock_email_response = Mock()
        mock_email_response.json.return_value = []
        mock_email_response.raise_for_status.return_value = None
        
        # Configure mock to return different responses for different URLs
        def mock_get_side_effect(url, **kwargs):
            if "user/emails" in url:
                return mock_email_response
            else:
                return mock_user_response
        
        mock_get.side_effect = mock_get_side_effect
        
        result = sso_service.get_github_user_info("test_access_token")
        
        assert isinstance(result, SSOProviderInfo)
        assert result.provider_user_id == "12345678"
        assert result.email == "fallback@example.com"  # Should use fallback email
        assert result.name == "Test User"
    
