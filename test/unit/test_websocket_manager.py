"""
Unit tests for WebSocket Connection Manager
Tests connection handling, authentication, and broadcasting functionality
"""

import pytest
import json
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi import WebSocket
from app.core.websocket_manager import ConnectionManager, WebSocketAuthenticator


class TestConnectionManager:
    """Test cases for ConnectionManager class"""

    @pytest.fixture
    def connection_manager(self):
        """Create a fresh connection manager for each test"""
        return ConnectionManager()

    @pytest.fixture
    def mock_websocket(self):
        """Create a mock WebSocket object"""
        websocket = AsyncMock(spec=WebSocket)
        websocket.accept = AsyncMock()
        websocket.send_text = AsyncMock()
        websocket.close = AsyncMock()
        return websocket

    @pytest.fixture
    def sample_user_info(self):
        """Sample user information for testing"""
        return {
            "user_id": "test_user_123",
            "email": "test@example.com",
            "roles": ["user"]
        }

    @pytest.mark.asyncio
    async def test_connect_success(self, connection_manager, mock_websocket, sample_user_info):
        """Test successful WebSocket connection"""
        connection_id = "test_connection_123"
        
        result = await connection_manager.connect(mock_websocket, connection_id, sample_user_info)
        
        assert result is True
        assert connection_id in connection_manager.active_connections
        assert mock_websocket.accept.called
        assert sample_user_info["user_id"] in connection_manager.user_connections
        assert connection_id in connection_manager.user_connections[sample_user_info["user_id"]]

    @pytest.mark.asyncio
    async def test_connect_anonymous(self, connection_manager, mock_websocket):
        """Test anonymous WebSocket connection"""
        connection_id = "test_connection_123"
        
        result = await connection_manager.connect(mock_websocket, connection_id)
        
        assert result is True
        assert connection_id in connection_manager.active_connections
        assert mock_websocket.accept.called
        assert len(connection_manager.user_connections) == 0

    @pytest.mark.asyncio
    async def test_connect_failure(self, connection_manager, mock_websocket):
        """Test WebSocket connection failure"""
        connection_id = "test_connection_123"
        mock_websocket.accept.side_effect = Exception("Connection failed")
        
        result = await connection_manager.connect(mock_websocket, connection_id)
        
        assert result is False
        assert connection_id not in connection_manager.active_connections

    def test_disconnect_success(self, connection_manager, mock_websocket, sample_user_info):
        """Test successful WebSocket disconnection"""
        connection_id = "test_connection_123"
        
        # First connect
        asyncio.run(connection_manager.connect(mock_websocket, connection_id, sample_user_info))
        
        # Then disconnect
        connection_manager.disconnect(connection_id)
        
        assert connection_id not in connection_manager.active_connections
        assert sample_user_info["user_id"] not in connection_manager.user_connections

    def test_disconnect_nonexistent(self, connection_manager):
        """Test disconnecting non-existent connection"""
        connection_id = "nonexistent_connection"
        
        # Should not raise any exception
        connection_manager.disconnect(connection_id)
        
        assert connection_id not in connection_manager.active_connections

    @pytest.mark.asyncio
    async def test_send_personal_message_success(self, connection_manager, mock_websocket):
        """Test successful personal message sending"""
        connection_id = "test_connection_123"
        message = {"type": "test", "content": "Hello"}
        
        # Connect first
        await connection_manager.connect(mock_websocket, connection_id)
        
        # Send message
        result = await connection_manager.send_personal_message(message, connection_id)
        
        assert result is True
        mock_websocket.send_text.assert_called_once_with(json.dumps(message))

    @pytest.mark.asyncio
    async def test_send_personal_message_nonexistent(self, connection_manager):
        """Test sending personal message to non-existent connection"""
        connection_id = "nonexistent_connection"
        message = {"type": "test", "content": "Hello"}
        
        result = await connection_manager.send_personal_message(message, connection_id)
        
        assert result is False

    @pytest.mark.asyncio
    async def test_send_to_user_success(self, connection_manager, mock_websocket, sample_user_info):
        """Test successful message sending to user"""
        connection_id = "test_connection_123"
        message = {"type": "test", "content": "Hello"}
        
        # Connect first
        await connection_manager.connect(mock_websocket, connection_id, sample_user_info)
        
        # Send message to user
        result = await connection_manager.send_to_user(message, sample_user_info["user_id"])
        
        assert result is True
        mock_websocket.send_text.assert_called_once_with(json.dumps(message))

    @pytest.mark.asyncio
    async def test_send_to_user_nonexistent(self, connection_manager):
        """Test sending message to non-existent user"""
        user_id = "nonexistent_user"
        message = {"type": "test", "content": "Hello"}
        
        result = await connection_manager.send_to_user(message, user_id)
        
        assert result is False

    @pytest.mark.asyncio
    async def test_broadcast_success(self, connection_manager):
        """Test successful broadcast to all connections"""
        # Create multiple mock websockets
        websocket1 = AsyncMock(spec=WebSocket)
        websocket1.accept = AsyncMock()
        websocket1.send_text = AsyncMock()
        
        websocket2 = AsyncMock(spec=WebSocket)
        websocket2.accept = AsyncMock()
        websocket2.send_text = AsyncMock()
        
        # Connect both
        await connection_manager.connect(websocket1, "conn1")
        await connection_manager.connect(websocket2, "conn2")
        
        # Broadcast message
        message = {"type": "broadcast", "content": "Hello everyone"}
        sent_count = await connection_manager.broadcast(message)
        
        assert sent_count == 2
        websocket1.send_text.assert_called_once_with(json.dumps(message))
        websocket2.send_text.assert_called_once_with(json.dumps(message))

    @pytest.mark.asyncio
    async def test_broadcast_to_authenticated_users(self, connection_manager, sample_user_info):
        """Test broadcast to authenticated users only"""
        # Create mock websockets
        websocket1 = AsyncMock(spec=WebSocket)
        websocket1.accept = AsyncMock()
        websocket1.send_text = AsyncMock()
        
        websocket2 = AsyncMock(spec=WebSocket)
        websocket2.accept = AsyncMock()
        websocket2.send_text = AsyncMock()
        
        # Connect one authenticated, one anonymous
        await connection_manager.connect(websocket1, "conn1", sample_user_info)
        await connection_manager.connect(websocket2, "conn2")
        
        # Broadcast message
        message = {"type": "broadcast", "content": "Hello authenticated users"}
        sent_count = await connection_manager.broadcast_to_authenticated_users(message)
        
        assert sent_count == 1
        websocket1.send_text.assert_called_once_with(json.dumps(message))
        websocket2.send_text.assert_not_called()

    def test_get_connection_count(self, connection_manager, mock_websocket):
        """Test getting connection count"""
        # Initially no connections
        assert connection_manager.get_connection_count() == 0
        
        # Add a connection
        asyncio.run(connection_manager.connect(mock_websocket, "conn1"))
        assert connection_manager.get_connection_count() == 1
        
        # Add another connection
        asyncio.run(connection_manager.connect(mock_websocket, "conn2"))
        assert connection_manager.get_connection_count() == 2

    def test_get_authenticated_user_count(self, connection_manager, mock_websocket, sample_user_info):
        """Test getting authenticated user count"""
        # Initially no authenticated users
        assert connection_manager.get_authenticated_user_count() == 0
        
        # Add an authenticated user
        asyncio.run(connection_manager.connect(mock_websocket, "conn1", sample_user_info))
        assert connection_manager.get_authenticated_user_count() == 1
        
        # Add an anonymous connection
        asyncio.run(connection_manager.connect(mock_websocket, "conn2"))
        assert connection_manager.get_authenticated_user_count() == 1

    def test_get_user_connections(self, connection_manager, mock_websocket, sample_user_info):
        """Test getting user connections"""
        user_id = sample_user_info["user_id"]
        
        # Initially no connections for user
        assert connection_manager.get_user_connections(user_id) == []
        
        # Add connections for user
        asyncio.run(connection_manager.connect(mock_websocket, "conn1", sample_user_info))
        asyncio.run(connection_manager.connect(mock_websocket, "conn2", sample_user_info))
        
        connections = connection_manager.get_user_connections(user_id)
        assert len(connections) == 2
        assert "conn1" in connections
        assert "conn2" in connections


class TestWebSocketAuthenticator:
    """Test cases for WebSocketAuthenticator class"""

    @pytest.fixture
    def mock_websocket(self):
        """Create a mock WebSocket object"""
        websocket = AsyncMock(spec=WebSocket)
        websocket.close = AsyncMock()
        return websocket

    @pytest.fixture
    def sample_user_info(self):
        """Sample user information for testing"""
        return {
            "user_id": "test_user_123",
            "email": "test@example.com",
            "roles": ["user"]
        }

    @pytest.mark.asyncio
    async def test_authenticate_websocket_success(self, mock_websocket, sample_user_info):
        """Test successful WebSocket authentication"""
        token = "valid_jwt_token"
        
        with patch('app.core.websocket_manager.get_db') as mock_get_db, \
             patch('app.core.websocket_manager.AuthService') as mock_auth_service:
            
            # Mock database session
            mock_db = MagicMock()
            mock_get_db.return_value = iter([mock_db])
            
            # Mock auth service
            mock_auth_instance = MagicMock()
            mock_auth_instance.require_authenticated_user.return_value = sample_user_info
            mock_auth_service.return_value = mock_auth_instance
            
            result = await WebSocketAuthenticator.authenticate_websocket(mock_websocket, token)
            
            assert result == sample_user_info
            mock_auth_instance.require_authenticated_user.assert_called_once_with(token)
            mock_websocket.close.assert_not_called()

    @pytest.mark.asyncio
    async def test_authenticate_websocket_failure(self, mock_websocket):
        """Test failed WebSocket authentication"""
        token = "invalid_jwt_token"
        
        with patch('app.core.websocket_manager.get_db') as mock_get_db, \
             patch('app.core.websocket_manager.AuthService') as mock_auth_service:
            
            # Mock database session
            mock_db = MagicMock()
            mock_get_db.return_value = iter([mock_db])
            
            # Mock auth service
            mock_auth_instance = MagicMock()
            mock_auth_instance.require_authenticated_user.return_value = None
            mock_auth_service.return_value = mock_auth_instance
            
            result = await WebSocketAuthenticator.authenticate_websocket(mock_websocket, token)
            
            assert result is None
            mock_websocket.close.assert_called_once_with(code=4001, reason="Authentication failed")

    @pytest.mark.asyncio
    async def test_authenticate_websocket_exception(self, mock_websocket):
        """Test WebSocket authentication with exception"""
        token = "invalid_jwt_token"
        
        with patch('app.core.websocket_manager.get_db') as mock_get_db, \
             patch('app.core.websocket_manager.AuthService') as mock_auth_service:
            
            # Mock database session to raise exception
            mock_get_db.side_effect = Exception("Database error")
            
            result = await WebSocketAuthenticator.authenticate_websocket(mock_websocket, token)
            
            assert result is None
            mock_websocket.close.assert_called_once_with(code=4001, reason="Authentication error")
