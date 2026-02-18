import pytest
from unittest.mock import Mock, patch, MagicMock
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.models.user import User, USER_TYPE_USER
from app.models.sso_provider import SSOProvider, SSO_PROVIDER_GOOGLE, SSO_PROVIDER_MICROSOFT, SSO_PROVIDER_GITHUB
from app.services.auth_service import AuthService
from app.services.sso_service import SSOService


class TestSSORoutes:
    """
    Test cases for SSO route functionality.
    """
    
    @pytest.fixture
    def client(self):
        """
        FastAPI test client.
        """
        return TestClient(app)
    
    @pytest.fixture
    def mock_db(self):
        """
        Mock database session.
        """
        return Mock(spec=Session)
    
    @pytest.fixture
    def mock_user(self):
        """
        Mock user object.
        """
        user = Mock(spec=User)
        user.id = 1
        user.uuid = "test-uuid-123"
        user.email = "test@example.com"
        user.username = "testuser"
        user.first_name = "Test"
        user.last_name = "User"
        user.is_active = True
        user.is_verified = True
        user.user_type = USER_TYPE_USER
        return user
    
    @pytest.fixture
    def mock_sso_provider(self):
        """
        Mock SSO provider object.
        """
        provider = Mock(spec=SSOProvider)
        provider.id = 1
        provider.uuid = "sso-uuid-123"
        provider.user_id = 1
        provider.provider = SSO_PROVIDER_GOOGLE
        provider.provider_user_id = "google_user_123"
        provider.email = "test@example.com"
        provider.name = "Test User"
        provider.first_name = "Test"
        provider.last_name = "User"
        provider.picture_url = None
        provider.is_active = True
        return provider
    
    def test_get_google_auth_url(self, client):
        """
        Test getting Google OAuth authorization URL.
        """
        with patch('app.services.sso_service.settings') as mock_settings:
            mock_settings.google_client_id = "test_client_id"
            mock_settings.google_redirect_uri = "http://localhost:8000/callback"
            
            response = client.get("/api/v1/auth/google/auth-url")
            
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert "auth_url" in data["data"]
            assert data["data"]["provider"] == "google"
            assert "accounts.google.com" in data["data"]["auth_url"]
    
    def test_get_google_auth_url_with_state(self, client):
        """
        Test getting Google OAuth authorization URL with state parameter.
        """
        with patch('app.services.sso_service.settings') as mock_settings:
            mock_settings.google_client_id = "test_client_id"
            mock_settings.google_redirect_uri = "http://localhost:8000/callback"
            
            state = "test_state_123"
            response = client.get(f"/api/v1/auth/google/auth-url?state={state}")
            
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert state in data["data"]["auth_url"]
    
    def test_get_microsoft_auth_url(self, client):
        """
        Test getting Microsoft OAuth authorization URL.
        """
        with patch('app.services.sso_service.settings') as mock_settings:
            mock_settings.microsoft_client_id = "test_client_id"
            mock_settings.microsoft_redirect_uri = "http://localhost:8000/callback"
            mock_settings.microsoft_tenant_id = "common"
            
            response = client.get("/api/v1/auth/microsoft/auth-url")
            
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert "auth_url" in data["data"]
            assert data["data"]["provider"] == "microsoft"
            assert "login.microsoftonline.com" in data["data"]["auth_url"]
    
    @patch('app.services.sso_service.SSOService.authenticate_with_google')
    def test_google_sso_callback_success(self, mock_authenticate, client):
        """
        Test successful Google SSO callback.
        """
        mock_authenticate.return_value = {
            "success": True,
            "data": {
                "access_token": "test_access_token",
                "refresh_token": "test_refresh_token",
                "token_type": "bearer",
                "user": {
                    "uuid": "test-uuid-123",
                    "email": "test@example.com",
                    "username": "testuser",
                    "first_name": "Test",
                    "last_name": "User",
                    "is_active": True,
                    "is_verified": True,
                    "user_type": "user",
                    "sso_provider": {
                        "uuid": "sso-uuid-123",
                        "provider": "google",
                        "provider_user_id": "google_user_123",
                        "name": "Test User",
                        "first_name": "Test",
                        "last_name": "User",
                        "picture_url": None,
                        "is_active": True
                    }
                }
            }
        }
        
        response = client.post("/api/v1/auth/google/callback?code=test_code")
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "access_token" in data["data"]
        assert "refresh_token" in data["data"]
        assert "user" in data["data"]
        assert data["data"]["user"]["email"] == "test@example.com"
        assert data["data"]["user"]["sso_provider"]["provider"] == "google"
    
    @patch('app.services.sso_service.SSOService.authenticate_with_google')
    def test_google_sso_callback_failure(self, mock_authenticate, client):
        """
        Test Google SSO callback failure.
        """
        mock_authenticate.return_value = {
            "success": False,
            "error_type": "EXTERNAL_SERVICE_ERROR",
            "error_message": "Google authentication failed",
            "error_id": "GOOGLE_SSO_001"
        }
        
        response = client.post("/api/v1/auth/google/callback?code=invalid_code")
        
        assert response.status_code == 500
        data = response.json()
        assert data["success"] is False
        assert "error_type" in data
        assert "Google authentication failed" in data["error_message"]
    
    @patch('app.services.sso_service.SSOService.authenticate_with_microsoft')
    def test_microsoft_sso_callback_success(self, mock_authenticate, client):
        """
        Test successful Microsoft SSO callback.
        """
        mock_authenticate.return_value = {
            "success": True,
            "data": {
                "access_token": "test_access_token",
                "refresh_token": "test_refresh_token",
                "token_type": "bearer",
                "user": {
                    "uuid": "test-uuid-123",
                    "email": "test@example.com",
                    "username": "testuser",
                    "first_name": "Test",
                    "last_name": "User",
                    "is_active": True,
                    "is_verified": True,
                    "user_type": "user",
                    "sso_provider": {
                        "uuid": "sso-uuid-123",
                        "provider": "microsoft",
                        "provider_user_id": "microsoft_user_123",
                        "name": "Test User",
                        "first_name": "Test",
                        "last_name": "User",
                        "picture_url": None,
                        "is_active": True
                    }
                }
            }
        }
        
        response = client.post("/api/v1/auth/microsoft/callback?code=test_code")
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "access_token" in data["data"]
        assert "refresh_token" in data["data"]
        assert "user" in data["data"]
        assert data["data"]["user"]["email"] == "test@example.com"
        assert data["data"]["user"]["sso_provider"]["provider"] == "microsoft"
    
    def test_get_github_auth_url(self, client):
        """
        Test getting GitHub OAuth authorization URL.
        """
        with patch('app.services.sso_service.settings') as mock_settings:
            mock_settings.github_client_id = "test_client_id"
            mock_settings.github_redirect_uri = "http://localhost:8000/callback"
            
            response = client.get("/api/v1/auth/github/auth-url")
            
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert "auth_url" in data["data"]
            assert data["data"]["provider"] == "github"
            assert "github.com" in data["data"]["auth_url"]
            assert "login/oauth/authorize" in data["data"]["auth_url"]
    
    def test_get_github_auth_url_with_state(self, client):
        """
        Test getting GitHub OAuth authorization URL with state parameter.
        """
        with patch('app.services.sso_service.settings') as mock_settings:
            mock_settings.github_client_id = "test_client_id"
            mock_settings.github_redirect_uri = "http://localhost:8000/callback"
            
            state = "test_state_123"
            response = client.get(f"/api/v1/auth/github/auth-url?state={state}")
            
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert state in data["data"]["auth_url"]
    
    @patch('app.services.sso_service.SSOService.authenticate_with_github')
    def test_github_sso_callback_success(self, mock_authenticate, client):
        """
        Test successful GitHub SSO callback.
        """
        mock_authenticate.return_value = {
            "success": True,
            "data": {
                "access_token": "test_access_token",
                "refresh_token": "test_refresh_token",
                "token_type": "bearer",
                "user": {
                    "uuid": "test-uuid-123",
                    "email": "test@example.com",
                    "username": "testuser",
                    "first_name": "Test",
                    "last_name": "User",
                    "is_active": True,
                    "is_verified": True,
                    "user_type": "user",
                    "sso_provider": {
                        "uuid": "sso-uuid-123",
                        "provider": "github",
                        "provider_user_id": "12345678",
                        "name": "Test User",
                        "first_name": "Test",
                        "last_name": "User",
                        "picture_url": "https://avatars.githubusercontent.com/u/12345678?v=4",
                        "is_active": True
                    }
                }
            }
        }
        
        response = client.post("/api/v1/auth/github/callback?code=test_code")
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "access_token" in data["data"]
        assert "refresh_token" in data["data"]
        assert "user" in data["data"]
        assert data["data"]["user"]["email"] == "test@example.com"
        assert data["data"]["user"]["sso_provider"]["provider"] == "github"
        assert data["data"]["user"]["sso_provider"]["provider_user_id"] == "12345678"
        assert "avatars.githubusercontent.com" in data["data"]["user"]["sso_provider"]["picture_url"]
    
    @patch('app.services.sso_service.SSOService.authenticate_with_github')
    def test_github_sso_callback_failure(self, mock_authenticate, client):
        """
        Test GitHub SSO callback failure.
        """
        mock_authenticate.return_value = {
            "success": False,
            "error_type": "EXTERNAL_SERVICE_ERROR",
            "error_message": "GitHub authentication failed",
            "error_id": "GITHUB_SSO_001"
        }
        
        response = client.post("/api/v1/auth/github/callback?code=invalid_code")
        
        assert response.status_code == 500
        data = response.json()
        assert data["success"] is False
        assert "error_type" in data
        assert "GitHub authentication failed" in data["error_message"]
    
