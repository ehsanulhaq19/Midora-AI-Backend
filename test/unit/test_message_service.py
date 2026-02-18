"""
Unit tests for MessageService
Tests all message service methods and error scenarios
"""

import pytest
from unittest.mock import Mock, patch
from sqlalchemy.orm import Session
from app.services.message_service import MessageService
from app.models import Message, MessageUser, Conversation, User
from app.constants.error_types import (
    ERROR_MESSAGE_NOT_FOUND,
    ERROR_MESSAGE_ACCESS_DENIED,
    ERROR_MESSAGE_CREATION_FAILED,
    ERROR_MESSAGE_DELETION_FAILED,
    ERROR_MESSAGE_UPDATE_FAILED,
    ERROR_EMPTY_MESSAGE_CONTENT,
    ERROR_MESSAGE_CONTENT_TOO_LONG,
    ERROR_CONVERSATION_NOT_FOUND,
    ERROR_CONVERSATION_ACCESS_DENIED
)

class TestMessageService:
    """Test cases for MessageService"""
    
    @pytest.fixture
    def mock_db(self):
        """Mock database session"""
        return Mock(spec=Session)
    
    @pytest.fixture
    def message_service(self, mock_db):
        """MessageService instance with mock database"""
        return MessageService(mock_db)
    
    @pytest.fixture
    def mock_message(self):
        """Mock message object"""
        message = Mock(spec=Message)
        message.id = 1
        message.uuid = "test-message-uuid-123"
        message.content = "Test message content"
        message.sender_id = 1
        message.conversation_id = 1
        message.created_at = "2024-01-15T10:30:00Z"
        message.updated_at = "2024-01-15T10:30:00Z"
        message.to_dict.return_value = {
            "uuid": "encoded_message_uuid",
            "content": "Test message content",
            "sender_id": 1,
            "conversation_id": 1,
            "created_at": "2024-01-15T10:30:00Z",
            "updated_at": "2024-01-15T10:30:00Z"
        }
        return message
    
    @pytest.fixture
    def mock_conversation(self):
        """Mock conversation object"""
        conversation = Mock(spec=Conversation)
        conversation.id = 1
        conversation.uuid = "test-conversation-uuid-123"
        conversation.name = "Test Conversation"
        conversation.created_by = 1
        return conversation
    
    @pytest.fixture
    def mock_message_user(self):
        """Mock message user object"""
        msg_user = Mock(spec=MessageUser)
        msg_user.message_id = 1
        msg_user.user_id = 1
        return msg_user

    def test_create_message_success(self, message_service, mock_db, mock_message, mock_conversation):
        """Test successful message creation"""
        # Arrange
        content = "Test message content"
        sender_id = 1
        conversation_uuid = "test-conversation-uuid-123"  # Decoded UUID
        
        mock_db.add = Mock()
        mock_db.flush = Mock()
        mock_db.commit = Mock()
        
        message_service.conversation_repository.get_conversation_by_uuid.return_value = mock_conversation
        message_service.conversation_repository.check_user_access_to_conversation.return_value = True
        message_service.conversation_repository.get_conversation_participants.return_value = [1, 2, 3]
        
        with patch('app.models.Message') as mock_message_class:
            mock_message_class.return_value = mock_message
            
            with patch('app.models.MessageUser') as mock_msg_user_class:
                mock_msg_user_class.return_value = Mock()
                
                # Act
                result = message_service.create_message(content, sender_id, conversation_uuid)
                
                # Assert
                assert result["success"] is True
                assert result["data"] == mock_message.to_dict()
                mock_db.add.assert_called()
                mock_db.flush.assert_called()
                mock_db.commit.assert_called()
                message_service.conversation_repository.get_conversation_by_uuid.assert_called_once_with(conversation_uuid)
                message_service.conversation_repository.check_user_access_to_conversation.assert_called_once_with(mock_conversation.id, sender_id)

    def test_create_message_empty_content(self, message_service):
        """Test message creation with empty content"""
        # Arrange
        content = ""
        sender_id = 1
        conversation_uuid = "test-conversation-uuid-123"  # Decoded UUID
        
        # Act
        result = message_service.create_message(content, sender_id, conversation_uuid)
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_EMPTY_MESSAGE_CONTENT
        assert result["error"]["error_id"] == "MSG_CREATE_001"

    def test_create_message_content_too_long(self, message_service):
        """Test message creation with content too long"""
        # Arrange
        content = "a" * 10001  # Exceeds 10,000 character limit
        sender_id = 1
        conversation_uuid = "test-conversation-uuid-123"  # Decoded UUID
        
        # Act
        result = message_service.create_message(content, sender_id, conversation_uuid)
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_MESSAGE_CONTENT_TOO_LONG
        assert result["error"]["error_id"] == "MSG_CREATE_002"

    def test_create_message_conversation_not_found(self, message_service):
        """Test message creation when conversation not found"""
        # Arrange
        content = "Test message content"
        sender_id = 1
        conversation_uuid = "test-conversation-uuid-123"  # Decoded UUID
        
        message_service.conversation_repository.get_conversation_by_uuid.return_value = None
        
        # Act
        result = message_service.create_message(content, sender_id, conversation_uuid)
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_CONVERSATION_NOT_FOUND
        assert result["error"]["error_id"] == "MSG_CREATE_003"

    def test_create_message_access_denied(self, message_service, mock_conversation):
        """Test message creation when user has no access to conversation"""
        # Arrange
        content = "Test message content"
        sender_id = 1
        conversation_uuid = "test-conversation-uuid-123"  # Decoded UUID
        
        message_service.conversation_repository.get_conversation_by_uuid.return_value = mock_conversation
        message_service.conversation_repository.check_user_access_to_conversation.return_value = False
        
        # Act
        result = message_service.create_message(content, sender_id, conversation_uuid)
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_CONVERSATION_ACCESS_DENIED
        assert result["error"]["error_id"] == "MSG_CREATE_004"

    def test_get_messages_for_conversation_success(self, message_service, mock_conversation, mock_message):
        """Test successful retrieval of messages for conversation"""
        # Arrange
        conversation_uuid = "test-conversation-uuid-123"  # Decoded UUID
        user_id = 1
        page = 1
        per_page = 20
        
        mock_repository_result = {
            "messages": [mock_message],
            "total": 1,
            "page": 1,
            "per_page": 20,
            "total_pages": 1
        }
        
        message_service.conversation_repository.get_conversation_by_uuid.return_value = mock_conversation
        message_service.conversation_repository.check_user_access_to_conversation.return_value = True
        message_service.message_repository.get_messages_for_conversation.return_value = mock_repository_result
        
        # Act
        result = message_service.get_messages_for_conversation(conversation_uuid, user_id, page, per_page)
        
        # Assert
        assert result["success"] is True
        assert result["data"]["messages"] == [mock_message.to_dict()]
        assert result["data"]["total"] == 1
        message_service.conversation_repository.get_conversation_by_uuid.assert_called_once_with(conversation_uuid)
        message_service.conversation_repository.check_user_access_to_conversation.assert_called_once_with(mock_conversation.id, user_id)
        message_service.message_repository.get_messages_for_conversation.assert_called_once_with(mock_conversation.id, user_id, page, per_page)

    def test_get_messages_conversation_not_found(self, message_service):
        """Test get messages when conversation not found"""
        # Arrange
        conversation_uuid = "test-conversation-uuid-123"  # Decoded UUID
        user_id = 1
        page = 1
        per_page = 20
        
        message_service.conversation_repository.get_conversation_by_uuid.return_value = None
        
        # Act
        result = message_service.get_messages_for_conversation(conversation_uuid, user_id, page, per_page)
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_CONVERSATION_NOT_FOUND
        assert result["error"]["error_id"] == "MSG_GET_001"

    def test_get_messages_access_denied(self, message_service, mock_conversation):
        """Test get messages when user has no access to conversation"""
        # Arrange
        conversation_uuid = "test-conversation-uuid-123"  # Decoded UUID
        user_id = 1
        page = 1
        per_page = 20
        
        message_service.conversation_repository.get_conversation_by_uuid.return_value = mock_conversation
        message_service.conversation_repository.check_user_access_to_conversation.return_value = False
        
        # Act
        result = message_service.get_messages_for_conversation(conversation_uuid, user_id, page, per_page)
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_CONVERSATION_ACCESS_DENIED
        assert result["error"]["error_id"] == "MSG_GET_002"

    def test_update_message_success(self, message_service, mock_message, mock_db):
        """Test successful message update"""
        # Arrange
        message_uuid = "test-message-uuid-123"  # Decoded UUID
        content = "Updated message content"
        user_id = 1
        
        message_service.message_repository.get_message_by_uuid.return_value = mock_message
        message_service.message_repository.check_user_is_sender.return_value = True
        message_service.message_repository.update_message_content.return_value = True
        mock_db.commit = Mock()
        
        # Act
        result = message_service.update_message(message_uuid, content, user_id)
        
        # Assert
        assert result["success"] is True
        assert result["data"] == mock_message.to_dict()
        message_service.message_repository.get_message_by_uuid.assert_called_once_with(message_uuid)
        message_service.message_repository.check_user_is_sender.assert_called_once_with(mock_message.id, user_id)
        message_service.message_repository.update_message_content.assert_called_once_with(mock_message.id, content)
        mock_db.commit.assert_called_once()

    def test_update_message_empty_content(self, message_service):
        """Test message update with empty content"""
        # Arrange
        message_uuid = "test-message-uuid-123"  # Decoded UUID
        content = ""
        user_id = 1
        
        # Act
        result = message_service.update_message(message_uuid, content, user_id)
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_EMPTY_MESSAGE_CONTENT
        assert result["error"]["error_id"] == "MSG_UPDATE_001"

    def test_update_message_content_too_long(self, message_service):
        """Test message update with content too long"""
        # Arrange
        message_uuid = "test-message-uuid-123"  # Decoded UUID
        content = "a" * 10001  # Exceeds 10,000 character limit
        user_id = 1
        
        # Act
        result = message_service.update_message(message_uuid, content, user_id)
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_MESSAGE_CONTENT_TOO_LONG
        assert result["error"]["error_id"] == "MSG_UPDATE_002"

    def test_update_message_not_found(self, message_service):
        """Test message update when message not found"""
        # Arrange
        message_uuid = "test-message-uuid-123"  # Decoded UUID
        content = "Updated message content"
        user_id = 1
        
        message_service.message_repository.get_message_by_uuid.return_value = None
        
        # Act
        result = message_service.update_message(message_uuid, content, user_id)
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_MESSAGE_NOT_FOUND
        assert result["error"]["error_id"] == "MSG_UPDATE_003"

    def test_update_message_access_denied(self, message_service, mock_message):
        """Test message update when user is not the sender"""
        # Arrange
        message_uuid = "test-message-uuid-123"  # Decoded UUID
        content = "Updated message content"
        user_id = 1
        
        message_service.message_repository.get_message_by_uuid.return_value = mock_message
        message_service.message_repository.check_user_is_sender.return_value = False
        
        # Act
        result = message_service.update_message(message_uuid, content, user_id)
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_MESSAGE_ACCESS_DENIED
        assert result["error"]["error_id"] == "MSG_UPDATE_004"

    def test_update_message_update_failed(self, message_service, mock_message, mock_db):
        """Test message update when update operation fails"""
        # Arrange
        message_uuid = "test-message-uuid-123"  # Decoded UUID
        content = "Updated message content"
        user_id = 1
        
        message_service.message_repository.get_message_by_uuid.return_value = mock_message
        message_service.message_repository.check_user_is_sender.return_value = True
        message_service.message_repository.update_message_content.return_value = False
        
        # Act
        result = message_service.update_message(message_uuid, content, user_id)
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_MESSAGE_UPDATE_FAILED
        assert result["error"]["error_id"] == "MSG_UPDATE_006"

    def test_delete_message_success(self, message_service, mock_message, mock_db):
        """Test successful message deletion"""
        # Arrange
        message_uuid = "test-message-uuid-123"  # Decoded UUID
        user_id = 1
        
        message_service.message_repository.get_message_by_uuid.return_value = mock_message
        message_service.message_repository.check_user_is_sender.return_value = True
        message_service.message_repository.delete_message.return_value = True
        mock_db.commit = Mock()
        
        # Act
        result = message_service.delete_message(message_uuid, user_id)
        
        # Assert
        assert result["success"] is True
        assert result["message"] == "Message deleted successfully"
        message_service.message_repository.get_message_by_uuid.assert_called_once_with(message_uuid)
        message_service.message_repository.check_user_is_sender.assert_called_once_with(mock_message.id, user_id)
        message_service.message_repository.delete_message.assert_called_once_with(mock_message.id)
        mock_db.commit.assert_called_once()

    def test_delete_message_not_found(self, message_service):
        """Test message deletion when message not found"""
        # Arrange
        message_uuid = "test-message-uuid-123"  # Decoded UUID
        user_id = 1
        
        message_service.message_repository.get_message_by_uuid.return_value = None
        
        # Act
        result = message_service.delete_message(message_uuid, user_id)
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_MESSAGE_NOT_FOUND
        assert result["error"]["error_id"] == "MSG_DELETE_001"

    def test_delete_message_access_denied(self, message_service, mock_message):
        """Test message deletion when user is not the sender"""
        # Arrange
        message_uuid = "test-message-uuid-123"  # Decoded UUID
        user_id = 1
        
        message_service.message_repository.get_message_by_uuid.return_value = mock_message
        message_service.message_repository.check_user_is_sender.return_value = False
        
        # Act
        result = message_service.delete_message(message_uuid, user_id)
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_MESSAGE_ACCESS_DENIED
        assert result["error"]["error_id"] == "MSG_DELETE_002"

    def test_delete_message_deletion_failed(self, message_service, mock_message, mock_db):
        """Test message deletion when deletion operation fails"""
        # Arrange
        message_uuid = "test-message-uuid-123"  # Decoded UUID
        user_id = 1
        
        message_service.message_repository.get_message_by_uuid.return_value = mock_message
        message_service.message_repository.check_user_is_sender.return_value = True
        message_service.message_repository.delete_message.return_value = False
        
        # Act
        result = message_service.delete_message(message_uuid, user_id)
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_MESSAGE_DELETION_FAILED
        assert result["error"]["error_id"] == "MSG_DELETE_004"

    def test_create_message_database_error(self, message_service, mock_conversation, mock_db):
        """Test message creation when database error occurs"""
        # Arrange
        content = "Test message content"
        sender_id = 1
        conversation_uuid = "test-conversation-uuid-123"  # Decoded UUID
        
        message_service.conversation_repository.get_conversation_by_uuid.return_value = mock_conversation
        message_service.conversation_repository.check_user_access_to_conversation.return_value = True
        message_service.conversation_repository.get_conversation_participants.return_value = [1, 2, 3]
        
        mock_db.add = Mock()
        mock_db.flush = Mock()
        mock_db.commit = Mock(side_effect=Exception("Database error"))
        mock_db.rollback = Mock()
        
        with patch('app.models.Message') as mock_message_class:
            mock_message_class.return_value = Mock()
            
            with patch('app.models.MessageUser') as mock_msg_user_class:
                mock_msg_user_class.return_value = Mock()
                
                # Act
                result = message_service.create_message(content, sender_id, conversation_uuid)
                
                # Assert
                assert result["success"] is False
                assert result["error"]["type"] == ERROR_MESSAGE_CREATION_FAILED
                assert result["error"]["error_id"] == "MSG_CREATE_006"
                mock_db.rollback.assert_called_once()

    def test_get_messages_database_error(self, message_service, mock_conversation):
        """Test get messages when database error occurs"""
        # Arrange
        conversation_uuid = "test-conversation-uuid-123"  # Decoded UUID
        user_id = 1
        page = 1
        per_page = 20
        
        message_service.conversation_repository.get_conversation_by_uuid.return_value = mock_conversation
        message_service.conversation_repository.check_user_access_to_conversation.return_value = True
        message_service.message_repository.get_messages_for_conversation.side_effect = Exception("Database error")
        
        # Act
        result = message_service.get_messages_for_conversation(conversation_uuid, user_id, page, per_page)
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_MESSAGE_CREATION_FAILED
        assert result["error"]["error_id"] == "MSG_GET_004"

    def test_update_message_database_error(self, message_service, mock_message, mock_db):
        """Test message update when database error occurs"""
        # Arrange
        message_uuid = "test-message-uuid-123"  # Decoded UUID
        content = "Updated message content"
        user_id = 1
        
        message_service.message_repository.get_message_by_uuid.return_value = mock_message
        message_service.message_repository.check_user_is_sender.return_value = True
        message_service.message_repository.update_message_content.side_effect = Exception("Database error")
        mock_db.rollback = Mock()
        
        # Act
        result = message_service.update_message(message_uuid, content, user_id)
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_MESSAGE_UPDATE_FAILED
        assert result["error"]["error_id"] == "MSG_UPDATE_006"
        mock_db.rollback.assert_called_once()

    def test_delete_message_database_error(self, message_service, mock_message, mock_db):
        """Test message deletion when database error occurs"""
        # Arrange
        message_uuid = "test-message-uuid-123"  # Decoded UUID
        user_id = 1
        
        message_service.message_repository.get_message_by_uuid.return_value = mock_message
        message_service.message_repository.check_user_is_sender.return_value = True
        message_service.message_repository.delete_message.side_effect = Exception("Database error")
        mock_db.rollback = Mock()
        
        # Act
        result = message_service.delete_message(message_uuid, user_id)
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_MESSAGE_DELETION_FAILED
        assert result["error"]["error_id"] == "MSG_DELETE_004"
        mock_db.rollback.assert_called_once()

    def test_get_messages_for_conversation_with_order_by_success(self, message_service, mock_conversation, mock_message):
        """Test successful retrieval of messages for conversation with custom ordering"""
        # Arrange
        conversation_uuid = "test-conversation-uuid-123"  # Decoded UUID
        user_id = 1
        page = 1
        per_page = 20
        order_by = "id"
        
        mock_repository_result = {
            "messages": [mock_message],
            "total": 1,
            "page": 1,
            "per_page": 20,
            "total_pages": 1
        }
        
        message_service.conversation_repository.get_conversation_by_uuid.return_value = mock_conversation
        message_service.conversation_repository.check_user_access_to_conversation.return_value = True
        message_service.message_repository.get_messages_for_conversation.return_value = mock_repository_result
        
        # Act
        result = message_service.get_messages_for_conversation(conversation_uuid, user_id, page, per_page, order_by)
        
        # Assert
        assert result["success"] is True
        assert result["data"]["messages"] == [mock_message.to_dict()]
        assert result["data"]["total"] == 1
        message_service.conversation_repository.get_conversation_by_uuid.assert_called_once_with(conversation_uuid)
        message_service.conversation_repository.check_user_access_to_conversation.assert_called_once_with(mock_conversation.id, user_id)
        message_service.message_repository.get_messages_for_conversation.assert_called_once_with(mock_conversation.id, user_id, page, per_page, order_by)

    def test_get_messages_for_conversation_with_default_order_by(self, message_service, mock_conversation, mock_message):
        """Test successful retrieval of messages for conversation with default ordering"""
        # Arrange
        conversation_uuid = "test-conversation-uuid-123"  # Decoded UUID
        user_id = 1
        page = 1
        per_page = 20
        
        mock_repository_result = {
            "messages": [mock_message],
            "total": 1,
            "page": 1,
            "per_page": 20,
            "total_pages": 1
        }
        
        message_service.conversation_repository.get_conversation_by_uuid.return_value = mock_conversation
        message_service.conversation_repository.check_user_access_to_conversation.return_value = True
        message_service.message_repository.get_messages_for_conversation.return_value = mock_repository_result
        
        # Act
        result = message_service.get_messages_for_conversation(conversation_uuid, user_id, page, per_page)
        
        # Assert
        assert result["success"] is True
        assert result["data"]["messages"] == [mock_message.to_dict()]
        assert result["data"]["total"] == 1
        message_service.conversation_repository.get_conversation_by_uuid.assert_called_once_with(conversation_uuid)
        message_service.conversation_repository.check_user_access_to_conversation.assert_called_once_with(mock_conversation.id, user_id)
        message_service.message_repository.get_messages_for_conversation.assert_called_once_with(mock_conversation.id, user_id, page, per_page, "-created_at")

    def test_get_messages_for_conversation_with_descending_order_by(self, message_service, mock_conversation, mock_message):
        """Test successful retrieval of messages for conversation with descending ordering"""
        # Arrange
        conversation_uuid = "test-conversation-uuid-123"  # Decoded UUID
        user_id = 1
        page = 1
        per_page = 20
        order_by = "-created_at"
        
        mock_repository_result = {
            "messages": [mock_message],
            "total": 1,
            "page": 1,
            "per_page": 20,
            "total_pages": 1
        }
        
        message_service.conversation_repository.get_conversation_by_uuid.return_value = mock_conversation
        message_service.conversation_repository.check_user_access_to_conversation.return_value = True
        message_service.message_repository.get_messages_for_conversation.return_value = mock_repository_result
        
        # Act
        result = message_service.get_messages_for_conversation(conversation_uuid, user_id, page, per_page, order_by)
        
        # Assert
        assert result["success"] is True
        assert result["data"]["messages"] == [mock_message.to_dict()]
        assert result["data"]["total"] == 1
        message_service.conversation_repository.get_conversation_by_uuid.assert_called_once_with(conversation_uuid)
        message_service.conversation_repository.check_user_access_to_conversation.assert_called_once_with(mock_conversation.id, user_id)
        message_service.message_repository.get_messages_for_conversation.assert_called_once_with(mock_conversation.id, user_id, page, per_page, order_by) 