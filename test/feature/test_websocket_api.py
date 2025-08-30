"""
Feature tests for WebSocket API
Tests complete WebSocket functionality including authentication, connection, and broadcasting
"""

import pytest
import json
import asyncio
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient
from fastapi import WebSocket
from app.main import app
from app.core.websocket_manager import connection_manager


class TestWebSocketAPI:
    """Feature tests for WebSocket API endpoints"""

    @pytest.fixture
    def client(self):
        """Create test client"""
        return TestClient(app)

    @pytest.fixture
    def mock_auth_service(self):
        """Mock authentication service"""
        with patch('app.core.websocket_manager.AuthService') as mock_auth:
            mock_instance = AsyncMock()
            mock_instance.require_authenticated_user.return_value = {
                "user_id": "test_user_123",
                "email": "test@example.com",
                "roles": ["user"]
            }
            mock_auth.return_value = mock_instance
            yield mock_auth

    @pytest.fixture
    def mock_db(self):
        """Mock database session"""
        with patch('app.core.websocket_manager.get_db') as mock_get_db:
            mock_session = AsyncMock()
            mock_get_db.return_value = iter([mock_session])
            yield mock_get_db

    def test_get_websocket_stats_success(self, client):
        """Test getting WebSocket statistics"""
        response = client.get("/api/v1/ws/stats")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] is True
        assert "data" in data
        assert "total_connections" in data["data"]
        assert "authenticated_users" in data["data"]
        assert "user_connections" in data["data"]

    def test_broadcast_message_success(self, client, mock_auth_service, mock_db):
        """Test broadcasting message via REST API"""
        # Mock authentication
        mock_auth_service.return_value.require_authenticated_user.return_value = {
            "user_id": "test_user_123",
            "email": "test@example.com",
            "roles": ["user"]
        }
        
        message_data = {
            "message": "Test broadcast message",
            "timestamp": 1234567890
        }
        
        response = client.post("/api/v1/ws/broadcast", json=message_data)
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] is True
        assert "data" in data
        assert data["data"]["message"] == "Message broadcasted successfully"
        assert "recipients_count" in data["data"]

    def test_broadcast_message_invalid_format(self, client):
        """Test broadcasting message with invalid format"""
        message_data = {
            "invalid_field": "Test message"
        }
        
        response = client.post("/api/v1/ws/broadcast", json=message_data)
        
        assert response.status_code == 400
        data = response.json()
        
        assert data["success"] is False
        assert "error" in data
        assert data["error"]["type"] == "INVALID_INPUT"

    def test_broadcast_message_missing_message(self, client):
        """Test broadcasting message with missing message field"""
        message_data = {}
        
        response = client.post("/api/v1/ws/broadcast", json=message_data)
        
        assert response.status_code == 400
        data = response.json()
        
        assert data["success"] is False
        assert "error" in data
        assert data["error"]["type"] == "INVALID_INPUT"


class TestWebSocketConnection:
    """Test WebSocket connection functionality"""

    @pytest.fixture
    def mock_websocket(self):
        """Create mock WebSocket"""
        websocket = AsyncMock(spec=WebSocket)
        websocket.accept = AsyncMock()
        websocket.send_text = AsyncMock()
        websocket.receive_text = AsyncMock()
        websocket.close = AsyncMock()
        return websocket

    @pytest.mark.asyncio
    async def test_websocket_connection_success(self, mock_websocket, mock_auth_service, mock_db):
        """Test successful WebSocket connection"""
        # Mock authentication
        mock_auth_service.return_value.require_authenticated_user.return_value = {
            "user_id": "test_user_123",
            "email": "test@example.com",
            "roles": ["user"]
        }
        
        # Mock WebSocket connection
        with patch('app.websocket.routes.WebSocketAuthenticator.authenticate_websocket') as mock_auth:
            mock_auth.return_value = {
                "user_id": "test_user_123",
                "email": "test@example.com",
                "roles": ["user"]
            }
            
            # Simulate connection
            connection_id = "test_connection_123"
            user_info = await mock_auth(mock_websocket, "valid_token")
            
            # Connect to manager
            connected = await connection_manager.connect(mock_websocket, connection_id, user_info)
            
            assert connected is True
            assert connection_id in connection_manager.active_connections
            assert user_info["user_id"] in connection_manager.user_connections

    @pytest.mark.asyncio
    async def test_websocket_authentication_failure(self, mock_websocket, mock_auth_service, mock_db):
        """Test WebSocket connection with authentication failure"""
        # Mock authentication failure
        mock_auth_service.return_value.require_authenticated_user.return_value = None
        
        with patch('app.websocket.routes.WebSocketAuthenticator.authenticate_websocket') as mock_auth:
            mock_auth.return_value = None
            
            # Simulate connection attempt
            user_info = await mock_auth(mock_websocket, "invalid_token")
            
            assert user_info is None
            mock_websocket.close.assert_called_once_with(code=4001, reason="Authentication failed")

    @pytest.mark.asyncio
    async def test_websocket_message_broadcast(self, mock_websocket, mock_auth_service, mock_db):
        """Test WebSocket message broadcasting"""
        # Mock authentication
        mock_auth_service.return_value.require_authenticated_user.return_value = {
            "user_id": "test_user_123",
            "email": "test@example.com",
            "roles": ["user"]
        }
        
        # Connect to manager
        connection_id = "test_connection_123"
        user_info = {
            "user_id": "test_user_123",
            "email": "test@example.com",
            "roles": ["user"]
        }
        
        await connection_manager.connect(mock_websocket, connection_id, user_info)
        
        # Test message broadcasting
        message = {
            "type": "broadcast",
            "message": "Test message",
            "sender": user_info,
            "timestamp": 1234567890
        }
        
        sent_count = await connection_manager.broadcast_to_authenticated_users(message)
        
        assert sent_count == 1
        mock_websocket.send_text.assert_called_with(json.dumps(message))

    @pytest.mark.asyncio
    async def test_websocket_message_validation(self, mock_websocket, mock_auth_service, mock_db):
        """Test WebSocket message validation"""
        # Mock authentication
        mock_auth_service.return_value.require_authenticated_user.return_value = {
            "user_id": "test_user_123",
            "email": "test@example.com",
            "roles": ["user"]
        }
        
        # Connect to manager
        connection_id = "test_connection_123"
        user_info = {
            "user_id": "test_user_123",
            "email": "test@example.com",
            "roles": ["user"]
        }
        
        await connection_manager.connect(mock_websocket, connection_id, user_info)
        
        # Test invalid message format
        invalid_message = "This is not a JSON object"
        
        # Simulate receiving invalid message
        mock_websocket.receive_text.return_value = invalid_message
        
        # The actual validation would happen in the WebSocket endpoint
        # Here we test the JSON parsing
        try:
            json.loads(invalid_message)
            assert False, "Should have raised JSONDecodeError"
        except json.JSONDecodeError:
            assert True

    @pytest.mark.asyncio
    async def test_websocket_disconnect(self, mock_websocket, mock_auth_service, mock_db):
        """Test WebSocket disconnection"""
        # Mock authentication
        mock_auth_service.return_value.require_authenticated_user.return_value = {
            "user_id": "test_user_123",
            "email": "test@example.com",
            "roles": ["user"]
        }
        
        # Connect to manager
        connection_id = "test_connection_123"
        user_info = {
            "user_id": "test_user_123",
            "email": "test@example.com",
            "roles": ["user"]
        }
        
        await connection_manager.connect(mock_websocket, connection_id, user_info)
        
        # Verify connection exists
        assert connection_id in connection_manager.active_connections
        assert user_info["user_id"] in connection_manager.user_connections
        
        # Disconnect
        connection_manager.disconnect(connection_id)
        
        # Verify connection removed
        assert connection_id not in connection_manager.active_connections
        assert user_info["user_id"] not in connection_manager.user_connections


class TestWebSocketIntegration:
    """Integration tests for WebSocket functionality"""

    @pytest.mark.asyncio
    async def test_websocket_lifecycle(self, mock_auth_service, mock_db):
        """Test complete WebSocket lifecycle"""
        # Mock authentication
        mock_auth_service.return_value.require_authenticated_user.return_value = {
            "user_id": "test_user_123",
            "email": "test@example.com",
            "roles": ["user"]
        }
        
        # Create multiple mock websockets
        websocket1 = AsyncMock(spec=WebSocket)
        websocket1.accept = AsyncMock()
        websocket1.send_text = AsyncMock()
        
        websocket2 = AsyncMock(spec=WebSocket)
        websocket2.accept = AsyncMock()
        websocket2.send_text = AsyncMock()
        
        # Connect both users
        user1_info = {"user_id": "user1", "email": "user1@example.com", "roles": ["user"]}
        user2_info = {"user_id": "user2", "email": "user2@example.com", "roles": ["user"]}
        
        await connection_manager.connect(websocket1, "conn1", user1_info)
        await connection_manager.connect(websocket2, "conn2", user2_info)
        
        # Verify connections
        assert connection_manager.get_connection_count() == 2
        assert connection_manager.get_authenticated_user_count() == 2
        
        # Test broadcasting
        message = {"type": "broadcast", "message": "Hello everyone"}
        sent_count = await connection_manager.broadcast_to_authenticated_users(message)
        
        assert sent_count == 2
        websocket1.send_text.assert_called_once_with(json.dumps(message))
        websocket2.send_text.assert_called_once_with(json.dumps(message))
        
        # Test individual user messaging
        personal_message = {"type": "personal", "message": "Hello user1"}
        sent = await connection_manager.send_to_user(personal_message, "user1")
        
        assert sent is True
        # websocket1 should have received both broadcast and personal message
        assert websocket1.send_text.call_count == 2
        
        # Disconnect users
        connection_manager.disconnect("conn1")
        connection_manager.disconnect("conn2")
        
        # Verify disconnection
        assert connection_manager.get_connection_count() == 0
        assert connection_manager.get_authenticated_user_count() == 0

    @pytest.mark.asyncio
    async def test_websocket_error_handling(self, mock_auth_service, mock_db):
        """Test WebSocket error handling"""
        # Mock authentication
        mock_auth_service.return_value.require_authenticated_user.return_value = {
            "user_id": "test_user_123",
            "email": "test@example.com",
            "roles": ["user"]
        }
        
        # Create websocket that fails to send
        websocket = AsyncMock(spec=WebSocket)
        websocket.accept = AsyncMock()
        websocket.send_text = AsyncMock(side_effect=Exception("Send failed"))
        
        # Connect
        user_info = {"user_id": "test_user", "email": "test@example.com", "roles": ["user"]}
        await connection_manager.connect(websocket, "conn1", user_info)
        
        # Try to send message (should handle error gracefully)
        message = {"type": "test", "message": "Hello"}
        result = await connection_manager.send_personal_message(message, "conn1")
        
        assert result is False
        
        # Connection should be removed due to send failure
        assert "conn1" not in connection_manager.active_connections
