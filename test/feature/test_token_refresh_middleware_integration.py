import pytest
import time
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from unittest.mock import patch, Mock
from app.middleware.token_refresh_middleware import TokenRefreshMiddleware


class TestTokenRefreshMiddlewareIntegration:
    """
    Integration tests for TokenRefreshMiddleware.
    
    Tests the middleware behavior in a real FastAPI application context.
    """
    
    @pytest.fixture
    def app(self):
        """Create FastAPI app with middleware for testing."""
        app = FastAPI()
        
        @app.get("/api/v1/test")
        async def test_endpoint():
            return {"message": "success"}
        
        @app.get("/api/v1/auth/login")
        async def login_endpoint():
            return {"message": "login"}
        
        @app.get("/health")
        async def health_endpoint():
            return {"status": "healthy"}
        
        app.add_middleware(TokenRefreshMiddleware)
        return app
    
    @pytest.fixture
    def client(self, app):
        """Create test client."""
        return TestClient(app)
    
    @pytest.fixture
    def expired_token(self):
        """Create an expired JWT token."""
        import jwt
        from app.core.config import settings
        
        payload = {
            "sub": "test@example.com",
            "exp": int(time.time()) - 3600  # Expired 1 hour ago
        }
        
        return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
    
    @pytest.fixture
    def valid_token(self):
        """Create a valid JWT token."""
        import jwt
        from app.core.config import settings
        
        payload = {
            "sub": "test@example.com",
            "exp": int(time.time()) + 3600  # Valid for 1 hour
        }
        
        return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
    
    def test_excluded_paths_skip_middleware(self, client):
        """Test that excluded paths skip middleware processing."""
        # Test health endpoint
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "healthy"}
        
        # Test auth login endpoint
        response = client.get("/api/v1/auth/login")
        assert response.status_code == 200
        assert response.json() == {"message": "login"}
    
    def test_no_authorization_header(self, client):
        """Test request without authorization header."""
        response = client.get("/api/v1/test")
        assert response.status_code == 200
        assert response.json() == {"message": "success"}
    
    def test_invalid_authorization_header(self, client):
        """Test request with invalid authorization header."""
        response = client.get(
            "/api/v1/test",
            headers={"Authorization": "InvalidFormat token"}
        )
        assert response.status_code == 200
        assert response.json() == {"message": "success"}
    
    @patch('app.middleware.token_refresh_middleware.get_db')
    @patch('app.middleware.token_refresh_middleware.AuthService')
    def test_valid_token_continues_normally(self, mock_auth_service, mock_get_db, client, valid_token):
        """Test that valid token allows normal request processing."""
        # Setup mocks
        mock_db = Mock()
        mock_get_db.return_value = [mock_db]
        
        mock_auth_service.return_value = Mock()
        mock_auth_service.return_value.verify_token.return_value = {
            "sub": "test@example.com",
            "exp": int(time.time()) + 3600
        }
        
        response = client.get(
            "/api/v1/test",
            headers={"Authorization": f"Bearer {valid_token}"}
        )
        
        assert response.status_code == 200
        assert response.json() == {"message": "success"}
    
    @patch('app.middleware.token_refresh_middleware.get_db')
    @patch('app.middleware.token_refresh_middleware.AuthService')
    def test_expired_token_without_refresh_token(self, mock_auth_service, mock_get_db, client, expired_token):
        """Test expired token without refresh token continues to endpoint."""
        # Setup mocks
        mock_db = Mock()
        mock_get_db.return_value = [mock_db]
        
        mock_auth_service.return_value = Mock()
        mock_auth_service.return_value.verify_token.return_value = {
            "sub": "test@example.com",
            "exp": int(time.time()) - 3600
        }
        
        response = client.get(
            "/api/v1/test",
            headers={"Authorization": f"Bearer {expired_token}"}
        )
        
        assert response.status_code == 200
        assert response.json() == {"message": "success"}
    
    @patch('app.middleware.token_refresh_middleware.get_db')
    @patch('app.middleware.token_refresh_middleware.AuthService')
    def test_expired_token_with_valid_refresh_token(self, mock_auth_service, mock_get_db, client, expired_token):
        """Test expired token with valid refresh token gets refreshed."""
        # Setup mocks
        mock_db = Mock()
        mock_get_db.return_value = [mock_db]
        
        mock_auth_service.return_value = Mock()
        mock_auth_service.return_value.verify_token.side_effect = [
            # First call for access token (expired)
            {"sub": "test@example.com", "exp": int(time.time()) - 3600},
            # Second call for refresh token (valid)
            {"sub": "test@example.com", "exp": int(time.time()) + 3600}
        ]
        mock_auth_service.return_value.hash_token.return_value = "hashed_token"
        mock_auth_service.return_value.create_access_token.return_value = "new_access_token"
        mock_auth_service.return_value.create_refresh_token.return_value = "new_refresh_token"
        
        # Mock user
        mock_user = Mock()
        mock_user.id = 1
        mock_user.email = "test@example.com"
        mock_auth_service.return_value.user_repository.get_user_by_refresh_token.return_value = mock_user
        mock_auth_service.return_value.user_repository.update_user_tokens.return_value = True
        
        response = client.get(
            "/api/v1/test",
            headers={"Authorization": f"Bearer {expired_token}"},
            cookies={"refresh_token": "valid_refresh_token"}
        )
        
        assert response.status_code == 200
        assert response.json() == {"message": "success"}
        
        # Check that new access token cookie was set
        assert "access_token" in response.cookies
        assert response.cookies["access_token"] == "new_access_token"
    
    @patch('app.middleware.token_refresh_middleware.get_db')
    @patch('app.middleware.token_refresh_middleware.AuthService')
    def test_expired_token_with_invalid_refresh_token(self, mock_auth_service, mock_get_db, client, expired_token):
        """Test expired token with invalid refresh token continues to endpoint."""
        # Setup mocks
        mock_db = Mock()
        mock_get_db.return_value = [mock_db]
        
        mock_auth_service.return_value = Mock()
        mock_auth_service.return_value.verify_token.side_effect = [
            # First call for access token (expired)
            {"sub": "test@example.com", "exp": int(time.time()) - 3600},
            # Second call for refresh token (invalid)
            None
        ]
        
        response = client.get(
            "/api/v1/test",
            headers={"Authorization": f"Bearer {expired_token}"},
            cookies={"refresh_token": "invalid_refresh_token"}
        )
        
        assert response.status_code == 200
        assert response.json() == {"message": "success"}
        
        # Check that no new access token cookie was set
        assert "access_token" not in response.cookies
    
    def test_middleware_handles_exceptions_gracefully(self, client):
        """Test that middleware handles exceptions gracefully."""
        with patch('app.middleware.token_refresh_middleware.get_db') as mock_get_db:
            # Make get_db raise an exception
            mock_get_db.side_effect = Exception("Database error")
            
            response = client.get(
                "/api/v1/test",
                headers={"Authorization": "Bearer some_token"}
            )
            
            # Should still return success as middleware gracefully handles exceptions
            assert response.status_code == 200
            assert response.json() == {"message": "success"}
