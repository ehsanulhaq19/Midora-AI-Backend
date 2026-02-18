import pytest
import time
from unittest.mock import Mock, patch, MagicMock
from fastapi import Request, Response
from fastapi.testclient import TestClient
from jose import jwt
from app.middleware.token_refresh_middleware import TokenRefreshMiddleware
from app.core.config import settings


class TestTokenRefreshMiddleware:
    """
    Test cases for TokenRefreshMiddleware.
    
    Tests the automatic token refresh functionality for expired access tokens.
    """
    
    @pytest.fixture
    def middleware(self):
        """Create middleware instance for testing."""
        app = Mock()
        return TokenRefreshMiddleware(app)
    
    @pytest.fixture
    def mock_request(self):
        """Create mock request for testing."""
        request = Mock(spec=Request)
        request.url.path = "/api/v1/test"
        request.headers = {"authorization": "Bearer valid_token"}
        request.cookies = {"refresh_token": "valid_refresh_token"}
        return request
    
    @pytest.fixture
    def expired_token_payload(self):
        """Create expired token payload."""
        return {
            "sub": "test@example.com",
            "exp": int(time.time()) - 3600  # Expired 1 hour ago
        }
    
    @pytest.fixture
    def valid_token_payload(self):
        """Create valid token payload."""
        return {
            "sub": "test@example.com",
            "exp": int(time.time()) + 3600  # Valid for 1 hour
        }
    
    def test_should_skip_token_refresh_for_excluded_paths(self, middleware):
        """Test that token refresh is skipped for excluded paths."""
        excluded_paths = [
            "/",
            "/health",
            "/docs",
            "/redoc",
            "/openapi.json",
            "/api/docs",
            "/api/openapi.json"
        ]
        
        for path in excluded_paths:
            request = Mock()
            request.url.path = path
            assert middleware._should_skip_token_refresh(request) is True
    
    def test_should_skip_token_refresh_for_auth_paths(self, middleware):
        """Test that token refresh is skipped for auth paths."""
        auth_paths = [
            "/api/v1/auth/register",
            "/api/v1/auth/login",
            "/api/v1/auth/check-email",
            "/api/v1/auth/forgot-password",
            "/api/v1/auth/reset-password"
        ]
        
        for path in auth_paths:
            request = Mock()
            request.url.path = path
            assert middleware._should_skip_token_refresh(request) is True
    
    def test_should_skip_token_refresh_for_public_files(self, middleware):
        """Test that token refresh is skipped for public files."""
        request = Mock()
        request.url.path = "/public/images/test.jpg"
        assert middleware._should_skip_token_refresh(request) is True
    
    def test_should_skip_token_refresh_for_websocket(self, middleware):
        """Test that token refresh is skipped for WebSocket connections."""
        request = Mock()
        request.url.path = "/api/v1/ws"
        request.headers = {"upgrade": "websocket"}
        assert middleware._should_skip_token_refresh(request) is True
    
    def test_should_not_skip_token_refresh_for_protected_paths(self, middleware):
        """Test that token refresh is not skipped for protected paths."""
        protected_paths = [
            "/api/v1/conversations",
            "/api/v1/messages",
            "/api/v1/user/profile"
        ]
        
        for path in protected_paths:
            request = Mock()
            request.url.path = path
            assert middleware._should_skip_token_refresh(request) is False
    
    def test_is_token_expired_with_expired_token(self, middleware, expired_token_payload):
        """Test that expired token is correctly identified."""
        assert middleware._is_token_expired(expired_token_payload) is True
    
    def test_is_token_expired_with_valid_token(self, middleware, valid_token_payload):
        """Test that valid token is correctly identified."""
        assert middleware._is_token_expired(valid_token_payload) is False
    
    def test_is_token_expired_without_exp_field(self, middleware):
        """Test that token without exp field is considered expired."""
        payload = {"sub": "test@example.com"}
        assert middleware._is_token_expired(payload) is True
    
    @patch('app.middleware.token_refresh_middleware.get_db')
    @patch('app.middleware.token_refresh_middleware.AuthService')
    def test_dispatch_with_no_authorization_header(self, mock_auth_service, mock_get_db, middleware):
        """Test dispatch when no authorization header is present."""
        # Setup mocks
        mock_db = Mock()
        mock_get_db.return_value = [mock_db]
        mock_auth_service.return_value = Mock()
        
        # Create request without authorization header
        request = Mock(spec=Request)
        request.url.path = "/api/v1/test"
        request.headers = {}
        
        # Mock call_next
        call_next = Mock(return_value=Response())
        
        # Test
        result = await middleware.dispatch(request, call_next)
        
        # Verify call_next was called
        call_next.assert_called_once_with(request)
    
    @patch('app.middleware.token_refresh_middleware.get_db')
    @patch('app.middleware.token_refresh_middleware.AuthService')
    def test_dispatch_with_invalid_token(self, mock_auth_service, mock_get_db, middleware):
        """Test dispatch with invalid token."""
        # Setup mocks
        mock_db = Mock()
        mock_get_db.return_value = [mock_db]
        mock_auth_service.return_value = Mock()
        mock_auth_service.return_value.verify_token.return_value = None
        
        # Create request with invalid token
        request = Mock(spec=Request)
        request.url.path = "/api/v1/test"
        request.headers = {"authorization": "Bearer invalid_token"}
        
        # Mock call_next
        call_next = Mock(return_value=Response())
        
        # Test
        result = await middleware.dispatch(request, call_next)
        
        # Verify call_next was called
        call_next.assert_called_once_with(request)
    
    @patch('app.middleware.token_refresh_middleware.get_db')
    @patch('app.middleware.token_refresh_middleware.AuthService')
    def test_dispatch_with_valid_token(self, mock_auth_service, mock_get_db, middleware, valid_token_payload):
        """Test dispatch with valid token."""
        # Setup mocks
        mock_db = Mock()
        mock_get_db.return_value = [mock_db]
        mock_auth_service.return_value = Mock()
        mock_auth_service.return_value.verify_token.return_value = valid_token_payload
        
        # Create request with valid token
        request = Mock(spec=Request)
        request.url.path = "/api/v1/test"
        request.headers = {"authorization": "Bearer valid_token"}
        
        # Mock call_next
        call_next = Mock(return_value=Response())
        
        # Test
        result = await middleware.dispatch(request, call_next)
        
        # Verify call_next was called
        call_next.assert_called_once_with(request)
    
    @patch('app.middleware.token_refresh_middleware.get_db')
    @patch('app.middleware.token_refresh_middleware.AuthService')
    def test_dispatch_with_expired_token_and_valid_refresh(self, mock_auth_service, mock_get_db, middleware, expired_token_payload):
        """Test dispatch with expired token and valid refresh token."""
        # Setup mocks
        mock_db = Mock()
        mock_get_db.return_value = [mock_db]
        mock_auth_service.return_value = Mock()
        mock_auth_service.return_value.verify_token.side_effect = [expired_token_payload, {"sub": "test@example.com", "exp": int(time.time()) + 3600}]
        mock_auth_service.return_value.hash_token.return_value = "hashed_token"
        mock_auth_service.return_value.create_access_token.return_value = "new_access_token"
        mock_auth_service.return_value.create_refresh_token.return_value = "new_refresh_token"
        
        # Mock user repository
        mock_user = Mock()
        mock_user.id = 1
        mock_user.email = "test@example.com"
        mock_auth_service.return_value.user_repository.get_user_by_refresh_token.return_value = mock_user
        mock_auth_service.return_value.user_repository.update_user_tokens.return_value = True
        
        # Create request with expired token
        request = Mock(spec=Request)
        request.url.path = "/api/v1/test"
        request.headers = {"authorization": "Bearer expired_token"}
        request.cookies = {"refresh_token": "valid_refresh_token"}
        
        # Mock call_next
        mock_response = Mock(spec=Response)
        mock_response.set_cookie = Mock()
        call_next = Mock(return_value=mock_response)
        
        # Test
        result = await middleware.dispatch(request, call_next)
        
        # Verify new token was set in headers
        assert "authorization" in [header[0].decode() for header in request.headers.__dict__["_list"]]
        
        # Verify call_next was called
        call_next.assert_called_once()
        
        # Verify response cookie was set
        mock_response.set_cookie.assert_called_once()
    
    @patch('app.middleware.token_refresh_middleware.get_db')
    @patch('app.middleware.token_refresh_middleware.AuthService')
    def test_dispatch_with_expired_token_and_invalid_refresh(self, mock_auth_service, mock_get_db, middleware, expired_token_payload):
        """Test dispatch with expired token and invalid refresh token."""
        # Setup mocks
        mock_db = Mock()
        mock_get_db.return_value = [mock_db]
        mock_auth_service.return_value = Mock()
        mock_auth_service.return_value.verify_token.side_effect = [expired_token_payload, None]  # Invalid refresh token
        
        # Create request with expired token
        request = Mock(spec=Request)
        request.url.path = "/api/v1/test"
        request.headers = {"authorization": "Bearer expired_token"}
        request.cookies = {"refresh_token": "invalid_refresh_token"}
        
        # Mock call_next
        call_next = Mock(return_value=Response())
        
        # Test
        result = await middleware.dispatch(request, call_next)
        
        # Verify call_next was called with original request
        call_next.assert_called_once_with(request)
    
    def test_refresh_access_token_with_no_refresh_token(self, middleware):
        """Test refresh access token when no refresh token is provided."""
        request = Mock()
        request.cookies = {}
        
        result = middleware._refresh_access_token(request, Mock())
        
        assert result is None
    
    def test_refresh_access_token_with_invalid_refresh_token(self, middleware):
        """Test refresh access token with invalid refresh token."""
        request = Mock()
        request.cookies = {"refresh_token": "invalid_refresh_token"}
        
        auth_service = Mock()
        auth_service.verify_token.return_value = None
        
        result = middleware._refresh_access_token(request, auth_service)
        
        assert result is None
    
    @patch('app.middleware.token_refresh_middleware.datetime')
    def test_refresh_access_token_success(self, mock_datetime, middleware):
        """Test successful access token refresh."""
        from datetime import datetime, timedelta
        
        # Setup mocks
        mock_now = datetime.utcnow()
        mock_datetime.utcnow.return_value = mock_now
        
        request = Mock()
        request.cookies = {"refresh_token": "valid_refresh_token"}
        
        auth_service = Mock()
        auth_service.verify_token.return_value = {"sub": "test@example.com", "exp": int(time.time()) + 3600}
        auth_service.hash_token.return_value = "hashed_token"
        auth_service.create_access_token.return_value = "new_access_token"
        auth_service.create_refresh_token.return_value = "new_refresh_token"
        
        # Mock user
        mock_user = Mock()
        mock_user.id = 1
        mock_user.email = "test@example.com"
        auth_service.user_repository.get_user_by_refresh_token.return_value = mock_user
        auth_service.user_repository.update_user_tokens.return_value = True
        
        # Test
        result = middleware._refresh_access_token(request, auth_service)
        
        assert result == "new_access_token"
        auth_service.user_repository.update_user_tokens.assert_called_once()
    
    def test_refresh_access_token_user_not_found(self, middleware):
        """Test refresh access token when user is not found."""
        request = Mock()
        request.cookies = {"refresh_token": "valid_refresh_token"}
        
        auth_service = Mock()
        auth_service.verify_token.return_value = {"sub": "test@example.com", "exp": int(time.time()) + 3600}
        auth_service.hash_token.return_value = "hashed_token"
        auth_service.user_repository.get_user_by_refresh_token.return_value = None
        
        result = middleware._refresh_access_token(request, auth_service)
        
        assert result is None
