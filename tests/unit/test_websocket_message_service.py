"""
Unit tests for WebSocket Message Service

Tests the business logic for queueing and delivering WebSocket message events.
"""

import pytest
from unittest.mock import Mock, patch, AsyncMock, MagicMock
from datetime import datetime, timedelta
from app.services.websocket_message_service import WebSocketMessageService
from app.models.websocket_message_event import MessageEventType


class TestWebSocketMessageService:
    """Test cases for WebSocketMessageService"""

    @pytest.fixture
    def mock_db(self):
        """Create a mock database session"""
        return Mock()

    @pytest.fixture
    def service(self, mock_db):
        """Create WebSocketMessageService instance with mocked database"""
        return WebSocketMessageService(mock_db)

    @pytest.fixture
    def sample_message_data(self):
        """Sample message data for testing"""
        return {
            "uuid": "msg-123-abc",
            "content": "Test message",
            "created_at": "2024-01-28T10:00:00Z",
            "updated_at": "2024-01-28T10:00:00Z",
            "sender_id": 1,
            "model_name": "GPT-4"
        }

    @pytest.fixture
    def sample_response_message(self):
        """Sample response message data"""
        return {
            "conversation_uuid": "conv-456-def",
            "conversation_original_uuid": "original-uuid-456"
        }

    def test_queue_message_event_success(self, service, mock_db, sample_message_data, sample_response_message):
        """Test successful queueing of a message event"""
        mock_db.add = Mock()
        mock_db.commit = Mock()
        mock_db.refresh = Mock()

        with patch.object(service.repository, 'create_event') as mock_create:
            mock_create.return_value = {
                "success": True,
                "data": {
                    "id": 1,
                    "event_type": "message_generate",
                    "user_id": 123,
                    "status": "pending"
                }
            }

            result = service.queue_message_event(
                event_type="message_generate",
                user_id=123,
                message_data=sample_message_data,
                response_message=sample_response_message
            )

            assert result["success"] is True
            assert result["data"]["event_type"] == "message_generate"
            assert result["data"]["user_id"] == 123
            mock_create.assert_called_once()

    def test_queue_message_event_invalid_type(self, service):
        """Test queueing with invalid event type"""
        with pytest.raises(ValueError):
            service.queue_message_event(
                event_type="invalid_type",
                user_id=123,
                message_data={"uuid": "msg-123"}
            )

    def test_queue_message_event_without_response_message(self, service, sample_message_data):
        """Test queueing without optional response_message"""
        with patch.object(service.repository, 'create_event') as mock_create:
            mock_create.return_value = {
                "success": True,
                "data": {"id": 1, "event_type": "message_generate", "status": "pending"}
            }

            result = service.queue_message_event(
                event_type="message_generate",
                user_id=123,
                message_data=sample_message_data,
                response_message=None
            )

            assert result["success"] is True

    def test_queue_message_event_error_handling(self, service, sample_message_data):
        """Test error handling when event creation fails"""
        with patch.object(service.repository, 'create_event') as mock_create:
            mock_create.side_effect = Exception("Database error")

            result = service.queue_message_event(
                event_type="message_generate",
                user_id=123,
                message_data=sample_message_data
            )

            assert result["success"] is False
            assert "error" in result

    @pytest.mark.asyncio
    async def test_send_queued_events_to_user_success(self, service):
        """Test successfully sending queued events to a user"""
        mock_events = [
            {
                "id": 1,
                "event_type": "message_generate",
                "user_id": 123,
                "message_data": {"uuid": "msg-1", "content": "Test 1"},
                "response_message": {"conversation_uuid": "conv-1"},
                "status": "pending"
            }
        ]

        with patch.object(service.repository, 'get_pending_events_by_user') as mock_get:
            mock_get.return_value = {
                "success": True,
                "data": mock_events
            }

            with patch('app.services.websocket_message_service.connection_manager.send_to_user') as mock_send:
                mock_send.return_value = True

                with patch.object(service.repository, 'mark_event_sent') as mock_mark_sent:
                    result = await service.send_queued_events_to_user(123)

                    assert result["success"] is True
                    assert result["data"]["total_events"] == 1
                    assert result["data"]["sent_events"] == 1
                    mock_mark_sent.assert_called_once_with(1)

    @pytest.mark.asyncio
    async def test_send_queued_events_user_not_connected(self, service):
        """Test handling when user is not connected to WebSocket"""
        mock_events = [
            {
                "id": 1,
                "event_type": "message_generate",
                "user_id": 123,
                "message_data": {"uuid": "msg-1"},
                "response_message": None,
                "status": "pending"
            }
        ]

        with patch.object(service.repository, 'get_pending_events_by_user') as mock_get:
            mock_get.return_value = {
                "success": True,
                "data": mock_events
            }

            with patch('app.services.websocket_message_service.connection_manager.send_to_user') as mock_send:
                mock_send.return_value = False

                result = await service.send_queued_events_to_user(123)

                assert result["success"] is True
                assert result["data"]["sent_events"] == 0

    @pytest.mark.asyncio
    async def test_send_queued_events_no_pending_events(self, service):
        """Test sending when there are no pending events"""
        with patch.object(service.repository, 'get_pending_events_by_user') as mock_get:
            mock_get.return_value = {
                "success": True,
                "data": []
            }

            result = await service.send_queued_events_to_user(123)

            assert result["success"] is True
            assert result["data"]["total_events"] == 0
            assert result["data"]["sent_events"] == 0

    @pytest.mark.asyncio
    async def test_send_queued_events_partial_failure(self, service):
        """Test partial failure when some events fail to send"""
        mock_events = [
            {
                "id": 1,
                "event_type": "message_generate",
                "user_id": 123,
                "message_data": {"uuid": "msg-1"},
                "response_message": None,
                "status": "pending"
            },
            {
                "id": 2,
                "event_type": "message_generate",
                "user_id": 123,
                "message_data": {"uuid": "msg-2"},
                "response_message": None,
                "status": "pending"
            }
        ]

        with patch.object(service.repository, 'get_pending_events_by_user') as mock_get:
            mock_get.return_value = {
                "success": True,
                "data": mock_events
            }

            call_count = [0]

            def side_effect(*args, **kwargs):
                call_count[0] += 1
                return call_count[0] == 1

            with patch('app.services.websocket_message_service.connection_manager.send_to_user') as mock_send:
                mock_send.side_effect = side_effect

                with patch.object(service.repository, 'mark_event_sent'):
                    with patch.object(service.repository, 'mark_event_failed') as mock_mark_failed:
                        result = await service.send_queued_events_to_user(123)

                        assert result["success"] is True
                        assert result["data"]["sent_events"] == 1
                        # Second event should have failed
                        mock_mark_failed.assert_called_once()

    def test_prepare_message_data_complete(self, service):
        """Test preparing complete message data"""
        message = {
            "encoded_uuid": "msg-encoded-123",
            "uuid": "msg-original-123",
            "content": "Test message",
            "created_at": "2024-01-28T10:00:00Z",
            "updated_at": "2024-01-28T10:00:00Z",
            "sender_id": 1,
            "model_name": "GPT-4",
            "message_type": "ai_response",
            "linked_files": ["file-1", "file-2"]
        }

        result = service.prepare_message_data(message)

        assert result["uuid"] == "msg-encoded-123"
        assert result["content"] == "Test message"
        assert result["sender_id"] == 1
        assert result["model_name"] == "GPT-4"

    def test_prepare_message_data_missing_encoded_uuid(self, service):
        """Test preparing message data when encoded_uuid is missing"""
        message = {
            "uuid": "msg-original-123",
            "content": "Test message",
            "created_at": "2024-01-28T10:00:00Z"
        }

        result = service.prepare_message_data(message)

        # Should fall back to uuid field
        assert result["uuid"] == "msg-original-123"
        assert result["content"] == "Test message"

    def test_prepare_message_data_error_handling(self, service):
        """Test error handling in prepare_message_data"""
        message = None

        result = service.prepare_message_data(message)

        assert result == {}

    def test_prepare_conversation_data_complete(self, service):
        """Test preparing complete conversation data"""
        conversation = {
            "encoded_uuid": "conv-encoded-456",
            "uuid": "conv-original-456",
            "name": "Test Conversation",
            "created_at": "2024-01-28T09:00:00Z",
            "updated_at": "2024-01-28T10:00:00Z"
        }

        result = service.prepare_conversation_data(conversation)

        assert result["uuid"] == "conv-encoded-456"
        assert result["name"] == "Test Conversation"
        assert result["created_at"] == "2024-01-28T09:00:00Z"

    def test_prepare_conversation_data_missing_encoded_uuid(self, service):
        """Test preparing conversation data when encoded_uuid is missing"""
        conversation = {
            "uuid": "conv-original-456",
            "name": "Test Conversation",
            "created_at": "2024-01-28T09:00:00Z"
        }

        result = service.prepare_conversation_data(conversation)

        # Should fall back to uuid field
        assert result["uuid"] == "conv-original-456"
        assert result["name"] == "Test Conversation"

    def test_prepare_conversation_data_error_handling(self, service):
        """Test error handling in prepare_conversation_data"""
        conversation = None

        result = service.prepare_conversation_data(conversation)

        assert result == {}


class TestWebSocketMessageEventTypes:
    """Test WebSocket message event types"""

    def test_message_event_type_enum_values(self):
        """Test that MessageEventType enum has correct values"""
        assert MessageEventType.MESSAGE_GENERATE.value == "message_generate"
        assert MessageEventType.MESSAGE_REGENERATE.value == "message_regenerate"

    def test_message_event_type_string_conversion(self):
        """Test converting strings to MessageEventType"""
        event_type = MessageEventType("message_generate")
        assert event_type == MessageEventType.MESSAGE_GENERATE

        event_type = MessageEventType("message_regenerate")
        assert event_type == MessageEventType.MESSAGE_REGENERATE


class TestWebSocketMessageEventRepository:
    """Test cases for WebSocketMessageEventRepository"""

    @pytest.fixture
    def mock_db(self):
        """Create a mock database session"""
        return Mock()

    @pytest.fixture
    def repository(self, mock_db):
        """Create repository instance"""
        from app.repositories.websocket_message_event_repository import WebSocketMessageEventRepository
        return WebSocketMessageEventRepository(mock_db)

    def test_create_event_with_all_fields(self, repository, mock_db):
        """Test creating an event with all fields"""
        mock_db.add = Mock()
        mock_db.commit = Mock()
        mock_db.refresh = Mock()

        mock_event = Mock()
        mock_event.id = 1
        mock_event.event_type = MessageEventType.MESSAGE_GENERATE
        mock_event.user_id = 123
        mock_event.status = "pending"

        mock_db.refresh.side_effect = lambda obj: setattr(obj, 'id', 1)

        message_data = {"uuid": "msg-123", "content": "Test"}
        response_message = {"conversation_uuid": "conv-123"}

        result = repository.create_event(
            event_type=MessageEventType.MESSAGE_GENERATE,
            user_id=123,
            message_data=message_data,
            response_message=response_message
        )

        assert result["success"] is True
        assert "id" in result["data"]
        mock_db.add.assert_called_once()
        mock_db.commit.assert_called_once()

    def test_create_event_error_handling(self, repository, mock_db):
        """Test error handling in create_event"""
        mock_db.add.side_effect = Exception("Database error")
        mock_db.rollback = Mock()

        result = repository.create_event(
            event_type=MessageEventType.MESSAGE_GENERATE,
            user_id=123,
            message_data={"uuid": "msg-123"}
        )

        assert result["success"] is False
        assert "error" in result
        mock_db.rollback.assert_called_once()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

