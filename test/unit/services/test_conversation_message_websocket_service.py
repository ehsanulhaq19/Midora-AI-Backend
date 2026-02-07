"""
Unit Tests for Conversation Message WebSocket Service
Tests broadcasting functionality for message events in conversations
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, MagicMock, patch
from sqlalchemy.orm import Session
from app.services.conversation_message_websocket_service import ConversationMessageWebSocketService
from app.constants.websocket_events import MESSAGE_CREATED, MESSAGE_UPDATED, MESSAGE_DELETED


class TestConversationMessageWebSocketService:
    """
    Test suite for ConversationMessageWebSocketService
    """

    @pytest.fixture
    def mock_db(self):
        """Fixture for mock database session"""
        return Mock(spec=Session)

    @pytest.fixture
    def mock_conversation_repository(self):
        """Fixture for mock conversation repository"""
        repo = Mock()
        repo.get_conversation_participants = Mock(return_value=[1, 2, 3, 4])
        return repo

    @pytest.fixture
    def ws_service(self, mock_db, mock_conversation_repository):
        """Fixture for WebSocket service with mocked repository"""
        service = ConversationMessageWebSocketService(mock_db)
        service.conversation_repository = mock_conversation_repository
        return service

    @pytest.fixture
    def sample_message_data(self):
        """Fixture for sample message data"""
        return {
            "uuid": "encoded-uuid-123",
            "content": "Test message content",
            "created_at": "2026-02-05T10:30:00Z",
            "updated_at": "2026-02-05T10:30:00Z",
            "sender_id": 1,
            "sender": {
                "id": 1,
                "email": "user@example.com",
                "first_name": "John",
                "last_name": "Doe"
            },
            "linked_files": [],
            "message_type": None,
            "model_name": "gpt-4"
        }

    @pytest.mark.asyncio
    async def test_broadcast_message_created_success(self, ws_service, sample_message_data):
        """Test successful broadcast of message_created event"""
        with patch('app.services.conversation_message_websocket_service.connection_manager') as mock_manager:
            mock_manager.send_to_user = AsyncMock(return_value=True)

            result = await ws_service.broadcast_message_created(
                conversation_id=1,
                message_data=sample_message_data,
                exclude_user_id=1
            )

            assert result["success"] is True
            assert result["data"]["event_type"] == MESSAGE_CREATED
            assert result["data"]["sent_count"] == 3  # Should send to users 2, 3, 4 (exclude user 1)
            assert result["data"]["failed_count"] == 0
            assert result["data"]["total_participants"] == 4

    @pytest.mark.asyncio
    async def test_broadcast_message_created_without_exclusion(self, ws_service, sample_message_data):
        """Test broadcast without excluding any user"""
        with patch('app.services.conversation_message_websocket_service.connection_manager') as mock_manager:
            mock_manager.send_to_user = AsyncMock(return_value=True)

            result = await ws_service.broadcast_message_created(
                conversation_id=1,
                message_data=sample_message_data
            )

            assert result["success"] is True
            assert result["data"]["sent_count"] == 4  # All users
            assert result["data"]["failed_count"] == 0

    @pytest.mark.asyncio
    async def test_broadcast_message_created_partial_failure(self, ws_service, sample_message_data):
        """Test broadcast with some users disconnected"""
        with patch('app.services.conversation_message_websocket_service.connection_manager') as mock_manager:
            # Simulate 2 successful, 2 failed
            mock_manager.send_to_user = AsyncMock(side_effect=[True, False, True, False])

            result = await ws_service.broadcast_message_created(
                conversation_id=1,
                message_data=sample_message_data
            )

            assert result["success"] is True
            assert result["data"]["sent_count"] == 2
            assert result["data"]["failed_count"] == 2

    @pytest.mark.asyncio
    async def test_broadcast_message_created_no_participants(self, ws_service, sample_message_data):
        """Test broadcast when no participants found"""
        ws_service.conversation_repository.get_conversation_participants = Mock(return_value=[])

        result = await ws_service.broadcast_message_created(
            conversation_id=999,
            message_data=sample_message_data
        )

        assert result["success"] is False
        assert "No participants found" in result["error"]

    @pytest.mark.asyncio
    async def test_broadcast_message_created_websocket_message_format(self, ws_service, sample_message_data):
        """Test that WebSocket message has correct format"""
        with patch('app.services.conversation_message_websocket_service.connection_manager') as mock_manager:
            mock_manager.send_to_user = AsyncMock(return_value=True)

            await ws_service.broadcast_message_created(
                conversation_id=1,
                message_data=sample_message_data
            )

            # Check the format of sent message
            call_args = mock_manager.send_to_user.call_args_list[0]
            sent_message = call_args[0][0]

            assert sent_message["type"] == MESSAGE_CREATED
            assert sent_message["data"] == sample_message_data

    @pytest.mark.asyncio
    async def test_broadcast_message_updated_success(self, ws_service, sample_message_data):
        """Test successful broadcast of message_updated event"""
        with patch('app.services.conversation_message_websocket_service.connection_manager') as mock_manager:
            mock_manager.send_to_user = AsyncMock(return_value=True)

            result = await ws_service.broadcast_message_updated(
                conversation_id=1,
                message_data=sample_message_data
            )

            assert result["success"] is True
            assert result["data"]["event_type"] == MESSAGE_UPDATED
            assert result["data"]["sent_count"] == 4

    @pytest.mark.asyncio
    async def test_broadcast_message_deleted_success(self, ws_service):
        """Test successful broadcast of message_deleted event"""
        with patch('app.services.conversation_message_websocket_service.connection_manager') as mock_manager:
            mock_manager.send_to_user = AsyncMock(return_value=True)

            result = await ws_service.broadcast_message_deleted(
                conversation_id=1,
                message_uuid="encoded-uuid-123",
                message_id=456
            )

            assert result["success"] is True
            assert result["data"]["event_type"] == MESSAGE_DELETED
            assert result["data"]["sent_count"] == 4

    @pytest.mark.asyncio
    async def test_broadcast_message_deleted_websocket_message_format(self, ws_service):
        """Test message_deleted event WebSocket format"""
        with patch('app.services.conversation_message_websocket_service.connection_manager') as mock_manager:
            mock_manager.send_to_user = AsyncMock(return_value=True)

            await ws_service.broadcast_message_deleted(
                conversation_id=1,
                message_uuid="encoded-uuid-123",
                message_id=456
            )

            call_args = mock_manager.send_to_user.call_args_list[0]
            sent_message = call_args[0][0]

            assert sent_message["type"] == MESSAGE_DELETED
            assert sent_message["data"]["message_uuid"] == "encoded-uuid-123"
            assert sent_message["data"]["message_id"] == 456
            assert sent_message["data"]["conversation_id"] == 1

    @pytest.mark.asyncio
    async def test_broadcast_error_handling(self, ws_service, sample_message_data):
        """Test that exceptions are caught and returned as error"""
        with patch('app.services.conversation_message_websocket_service.connection_manager') as mock_manager:
            mock_manager.send_to_user = AsyncMock(side_effect=Exception("Connection error"))

            result = await ws_service.broadcast_message_created(
                conversation_id=1,
                message_data=sample_message_data
            )

            assert result["success"] is False
            assert "Failed to broadcast message event" in result["error"]

    def test_get_conversation_user_ids_success(self, ws_service):
        """Test retrieving conversation participant IDs"""
        ws_service.conversation_repository.get_conversation_participants = Mock(return_value=[1, 2, 3])

        result = ws_service.get_conversation_user_ids(1)

        assert result == [1, 2, 3]
        ws_service.conversation_repository.get_conversation_participants.assert_called_once_with(1)

    def test_get_conversation_user_ids_empty(self, ws_service):
        """Test retrieving participants when conversation has no users"""
        ws_service.conversation_repository.get_conversation_participants = Mock(return_value=[])

        result = ws_service.get_conversation_user_ids(1)

        assert result == []

    def test_get_conversation_user_ids_error(self, ws_service):
        """Test error handling when fetching participants fails"""
        ws_service.conversation_repository.get_conversation_participants = Mock(
            side_effect=Exception("Database error")
        )

        result = ws_service.get_conversation_user_ids(1)

        assert result == []

    @pytest.mark.asyncio
    async def test_broadcast_multiple_participants_with_exclusion(self, ws_service, sample_message_data):
        """Test broadcasting correctly excludes specified user"""
        ws_service.conversation_repository.get_conversation_participants = Mock(
            return_value=[1, 2, 3, 4, 5]
        )

        with patch('app.services.conversation_message_websocket_service.connection_manager') as mock_manager:
            mock_manager.send_to_user = AsyncMock(return_value=True)

            await ws_service.broadcast_message_created(
                conversation_id=1,
                message_data=sample_message_data,
                exclude_user_id=3
            )

            # Should be called 4 times (all except user 3)
            assert mock_manager.send_to_user.call_count == 4

            # Verify user 3 was not called with
            user_ids_called = [call[0][1] for call in mock_manager.send_to_user.call_args_list]
            assert "3" not in user_ids_called

    @pytest.mark.asyncio
    async def test_broadcast_user_id_string_conversion(self, ws_service, sample_message_data):
        """Test that user IDs are converted to strings for WebSocket"""
        ws_service.conversation_repository.get_conversation_participants = Mock(return_value=[1])

        with patch('app.services.conversation_message_websocket_service.connection_manager') as mock_manager:
            mock_manager.send_to_user = AsyncMock(return_value=True)

            await ws_service.broadcast_message_created(
                conversation_id=1,
                message_data=sample_message_data
            )

            # Verify user_id is passed as string
            call_args = mock_manager.send_to_user.call_args_list[0]
            assert call_args[0][1] == "1"


class TestConversationMessageWebSocketServiceAsync:
    """
    Test suite for async broadcast methods
    """

    @pytest.fixture
    def ws_service(self):
        """Fixture for WebSocket service"""
        service = ConversationMessageWebSocketService(Mock(spec=Session))
        service.conversation_repository = Mock()
        service.conversation_repository.get_conversation_participants = Mock(return_value=[1, 2])
        return service

    @pytest.mark.asyncio
    async def test_broadcast_message_created_async_non_blocking(self, ws_service):
        """Test that async broadcast doesn't block"""
        with patch('asyncio.create_task') as mock_create_task:
            ws_service.broadcast_message_created_async(
                conversation_id=1,
                message_data={"uuid": "test"}
            )

            # Should create a task for non-blocking execution
            mock_create_task.assert_called_once()

    @pytest.mark.asyncio
    async def test_broadcast_message_created_async_error_handling(self, ws_service):
        """Test error handling in async broadcast"""
        with patch('asyncio.create_task', side_effect=Exception("Async error")):
            # Should not raise, just log
            ws_service.broadcast_message_created_async(
                conversation_id=1,
                message_data={"uuid": "test"}
            )
            # Test passes if no exception is raised


# Integration-like tests (would need real or properly mocked WebSocket)
class TestConversationMessageWebSocketIntegration:
    """
    Integration test patterns for WebSocket broadcasting
    """

    @pytest.mark.asyncio
    async def test_broadcast_complete_flow(self):
        """Test complete broadcast flow with mocked connections"""
        # This is a pattern test showing how the service integrates
        mock_db = Mock(spec=Session)
        service = ConversationMessageWebSocketService(mock_db)

        with patch('app.services.conversation_message_websocket_service.connection_manager') as mock_manager:
            service.conversation_repository = Mock()
            service.conversation_repository.get_conversation_participants = Mock(return_value=[1, 2])
            mock_manager.send_to_user = AsyncMock(return_value=True)

            message_data = {
                "uuid": "msg-uuid",
                "content": "Test",
                "sender_id": 1
            }

            result = await service.broadcast_message_created(
                conversation_id=1,
                message_data=message_data,
                exclude_user_id=1
            )

            assert result["success"] is True
            assert result["data"]["sent_count"] == 1  # Only user 2

