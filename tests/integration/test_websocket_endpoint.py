"""
Integration tests for WebSocket endpoints

Tests the WebSocket connection, authentication, and message delivery.
"""

import pytest
import json
import asyncio
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch, AsyncMock
from app.main import app


class TestWebSocketUserChannel:
    """Test cases for /ws/user/<encoded_user_uuid> WebSocket endpoint"""

    @pytest.fixture
    def client(self):
        """Create a test client for FastAPI app"""
        return TestClient(app)

    def test_websocket_connection_without_token(self, client):
        """Test WebSocket connection fails without authentication token"""
        with pytest.raises(Exception):
            with client.websocket_connect("ws://localhost:8000/ws/user/test-uuid"):
                pass

    @patch('app.core.websocket_manager.WebSocketAuthenticator.authenticate_websocket')
    def test_websocket_connection_with_invalid_token(self, mock_auth, client):
        """Test WebSocket connection fails with invalid token"""
        mock_auth.return_value = None

        with pytest.raises(Exception):
            with client.websocket_connect(
                "ws://localhost:8000/ws/user/test-uuid?token=invalid_token"
            ):
                pass

    @patch('app.core.websocket_manager.WebSocketAuthenticator.authenticate_websocket')
    @patch('app.core.websocket_manager.ConnectionManager.connect')
    @patch('app.services.websocket_message_service.WebSocketMessageService.send_queued_events_to_user')
    def test_websocket_connection_success(self, mock_send_pending, mock_connect, mock_auth, client):
        """Test successful WebSocket connection and initialization"""
        mock_auth.return_value = {"user_id": 123, "uuid": "user-uuid"}
        mock_connect.return_value = True
        mock_send_pending.return_value = {
            "success": True,
            "data": {"total_events": 0, "sent_events": 0}
        }

        with client.websocket_connect(
            "ws://localhost:8000/ws/user/encoded-user-uuid?token=valid_token"
        ) as websocket:
            data = websocket.receive_json()
            assert data["type"] == "connection_established"

    @patch('app.core.websocket_manager.WebSocketAuthenticator.authenticate_websocket')
    @patch('app.core.websocket_manager.ConnectionManager.connect')
    @patch('app.services.websocket_message_service.WebSocketMessageService.send_queued_events_to_user')
    def test_websocket_ping_pong(self, mock_send_pending, mock_connect, mock_auth, client):
        """Test WebSocket ping/pong keep-alive mechanism"""
        mock_auth.return_value = {"user_id": 123, "uuid": "user-uuid"}
        mock_connect.return_value = True
        mock_send_pending.return_value = {
            "success": True,
            "data": {"total_events": 0, "sent_events": 0}
        }

        with client.websocket_connect(
            "ws://localhost:8000/ws/user/encoded-user-uuid?token=valid_token"
        ) as websocket:
            # Skip connection_established message
            websocket.receive_json()

            # Send ping
            ping_msg = {"type": "ping", "timestamp": "2024-01-28T10:00:00Z"}
            websocket.send_json(ping_msg)

            # Receive pong
            pong_msg = websocket.receive_json()
            assert pong_msg["type"] == "pong"
            assert pong_msg["timestamp"] == ping_msg["timestamp"]

    @patch('app.core.websocket_manager.WebSocketAuthenticator.authenticate_websocket')
    @patch('app.core.websocket_manager.ConnectionManager.connect')
    @patch('app.services.websocket_message_service.WebSocketMessageService.send_queued_events_to_user')
    def test_websocket_get_pending_request(self, mock_send_pending, mock_connect, mock_auth, client):
        """Test requesting pending events via WebSocket"""
        mock_auth.return_value = {"user_id": 123, "uuid": "user-uuid"}
        mock_connect.return_value = True

        pending_result = {
            "success": True,
            "data": {"total_events": 2, "sent_events": 2}
        }
        mock_send_pending.return_value = pending_result

        with client.websocket_connect(
            "ws://localhost:8000/ws/user/encoded-user-uuid?token=valid_token"
        ) as websocket:
            # Skip connection_established message
            websocket.receive_json()

            # Request pending events
            websocket.send_json({"type": "get_pending"})

            # Receive response
            response = websocket.receive_json()
            assert response["type"] == "pending_check_complete"
            assert response["data"]["total_events"] == 2
            assert response["data"]["sent_events"] == 2

    @patch('app.core.websocket_manager.WebSocketAuthenticator.authenticate_websocket')
    @patch('app.core.websocket_manager.ConnectionManager.connect')
    @patch('app.services.websocket_message_service.WebSocketMessageService.send_queued_events_to_user')
    def test_websocket_invalid_message_format(self, mock_send_pending, mock_connect, mock_auth, client):
        """Test handling of invalid JSON message format"""
        mock_auth.return_value = {"user_id": 123, "uuid": "user-uuid"}
        mock_connect.return_value = True
        mock_send_pending.return_value = {
            "success": True,
            "data": {"total_events": 0, "sent_events": 0}
        }

        with client.websocket_connect(
            "ws://localhost:8000/ws/user/encoded-user-uuid?token=valid_token"
        ) as websocket:
            # Skip connection_established message
            websocket.receive_json()

            # Send invalid JSON-like message (string instead of valid JSON)
            websocket.send_text("invalid json")

            # Should receive error message
            response = websocket.receive_json()
            assert response["type"] == "error"

    @patch('app.core.websocket_manager.WebSocketAuthenticator.authenticate_websocket')
    def test_websocket_invalid_user_uuid_format(self, mock_auth, client):
        """Test WebSocket connection with invalid user UUID format"""
        with pytest.raises(Exception):
            with client.websocket_connect(
                "ws://localhost:8000/ws/user/invalid-uuid-format?token=valid_token"
            ) as websocket:
                pass

    @patch('app.core.websocket_manager.WebSocketAuthenticator.authenticate_websocket')
    @patch('app.services.uuid_service.UUIDService.decode_uuid')
    def test_websocket_decode_uuid_error(self, mock_decode, mock_auth, client):
        """Test handling of UUID decode errors"""
        mock_auth.return_value = {"user_id": 123, "uuid": "user-uuid"}
        mock_decode.side_effect = ValueError("Invalid UUID")

        with pytest.raises(Exception):
            with client.websocket_connect(
                "ws://localhost:8000/ws/user/bad-encoded-uuid?token=valid_token"
            ) as websocket:
                pass


class TestWebSocketAuthentication:
    """Test WebSocket authentication mechanisms"""

    @pytest.fixture
    def client(self):
        """Create a test client"""
        return TestClient(app)

    @patch('app.core.websocket_manager.WebSocketAuthenticator.authenticate_websocket')
    def test_websocket_no_token_parameter(self, mock_auth, client):
        """Test WebSocket connection without token query parameter"""
        with pytest.raises(Exception):
            with client.websocket_connect("ws://localhost:8000/ws/user/user-uuid"):
                pass

    @patch('app.core.websocket_manager.WebSocketAuthenticator.authenticate_websocket')
    def test_websocket_empty_token(self, mock_auth, client):
        """Test WebSocket connection with empty token"""
        mock_auth.return_value = None

        with pytest.raises(Exception):
            with client.websocket_connect(
                "ws://localhost:8000/ws/user/user-uuid?token="
            ) as websocket:
                pass

    @patch('app.core.websocket_manager.WebSocketAuthenticator.authenticate_websocket')
    @patch('app.core.websocket_manager.ConnectionManager.connect')
    @patch('app.services.websocket_message_service.WebSocketMessageService.send_queued_events_to_user')
    def test_websocket_user_info_mismatch(self, mock_send_pending, mock_connect, mock_auth, client):
        """Test that connection succeeds even if user UUID in path differs from authenticated user"""
        mock_auth.return_value = {"user_id": 123, "uuid": "different-user-uuid"}
        mock_connect.return_value = True
        mock_send_pending.return_value = {
            "success": True,
            "data": {"total_events": 0, "sent_events": 0}
        }

        with client.websocket_connect(
            "ws://localhost:8000/ws/user/encoded-user-uuid-1?token=valid_token"
        ) as websocket:
            # Connection should still succeed based on JWT token
            data = websocket.receive_json()
            assert data["type"] == "connection_established"


class TestWebSocketMessageDelivery:
    """Test WebSocket message delivery flow"""

    @pytest.fixture
    def client(self):
        """Create a test client"""
        return TestClient(app)

    @patch('app.core.websocket_manager.WebSocketAuthenticator.authenticate_websocket')
    @patch('app.core.websocket_manager.ConnectionManager.connect')
    @patch('app.services.websocket_message_service.WebSocketMessageService.send_queued_events_to_user')
    def test_websocket_receives_queued_events_on_connect(self, mock_send_pending, mock_connect, mock_auth, client):
        """Test that pending events are sent immediately after connection"""
        mock_auth.return_value = {"user_id": 123, "uuid": "user-uuid"}
        mock_connect.return_value = True

        # Simulate 2 pending events
        pending_result = {
            "success": True,
            "data": {"total_events": 2, "sent_events": 2}
        }
        mock_send_pending.return_value = pending_result

        with client.websocket_connect(
            "ws://localhost:8000/ws/user/encoded-user-uuid?token=valid_token"
        ) as websocket:
            response = websocket.receive_json()
            assert response["type"] == "connection_established"

            # Verify send_queued_events_to_user was called on connect
            mock_send_pending.assert_called_once_with(123)

    @patch('app.core.websocket_manager.WebSocketAuthenticator.authenticate_websocket')
    @patch('app.core.websocket_manager.ConnectionManager.connect')
    @patch('app.services.websocket_message_service.WebSocketMessageService.send_queued_events_to_user')
    def test_websocket_connection_persistence(self, mock_send_pending, mock_connect, mock_auth, client):
        """Test that WebSocket connection persists after initial setup"""
        mock_auth.return_value = {"user_id": 123, "uuid": "user-uuid"}
        mock_connect.return_value = True
        mock_send_pending.return_value = {
            "success": True,
            "data": {"total_events": 0, "sent_events": 0}
        }

        with client.websocket_connect(
            "ws://localhost:8000/ws/user/encoded-user-uuid?token=valid_token"
        ) as websocket:
            # Receive connection message
            websocket.receive_json()

            # Send multiple messages
            for i in range(3):
                websocket.send_json({"type": "ping", "timestamp": f"2024-01-28T10:00:{i:02d}Z"})

            # Receive all pongs
            for i in range(3):
                response = websocket.receive_json()
                assert response["type"] == "pong"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

