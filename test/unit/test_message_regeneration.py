"""
Unit tests for Message Regeneration functionality
Tests the new regeneration features in MessageService and related components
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
    ERROR_CONVERSATION_NOT_FOUND,
    ERROR_CONVERSATION_ACCESS_DENIED
)

class TestMessageRegeneration:
    """Test cases for Message Regeneration functionality"""
    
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
        """Mock message object with parent_message_id"""
        message = Mock(spec=Message)
        message.id = 1
        message.uuid = "test-message-uuid-123"
        message.content = "Test message content"
        message.sender_id = 1
        message.conversation_id = 1
        message.parent_message_id = 2
        message.created_at = "2024-01-15T10:30:00Z"
        message.updated_at = "2024-01-15T10:30:00Z"
        message.to_dict.return_value = {
            "id": 1,
            "uuid": "test-message-uuid-123",
            "content": "Test message content",
            "sender_id": 1,
            "conversation_id": 1,
            "parent_message_id": 2,
            "created_at": "2024-01-15T10:30:00Z",
            "updated_at": "2024-01-15T10:30:00Z"
        }
        return message
    
    @pytest.fixture
    def mock_parent_message(self):
        """Mock parent message object"""
        parent_message = Mock(spec=Message)
        parent_message.id = 2
        parent_message.uuid = "test-parent-message-uuid-456"
        parent_message.content = "Parent message content"
        parent_message.sender_id = 1
        parent_message.conversation_id = 1
        parent_message.parent_message_id = None
        parent_message.created_at = "2024-01-15T10:25:00Z"
        parent_message.updated_at = "2024-01-15T10:25:00Z"
        parent_message.to_dict.return_value = {
            "id": 2,
            "uuid": "test-parent-message-uuid-456",
            "content": "Parent message content",
            "sender_id": 1,
            "conversation_id": 1,
            "parent_message_id": None,
            "created_at": "2024-01-15T10:25:00Z",
            "updated_at": "2024-01-15T10:25:00Z"
        }
        return parent_message
    
    @pytest.fixture
    def mock_conversation(self):
        """Mock conversation object"""
        conversation = Mock(spec=Conversation)
        conversation.id = 1
        conversation.uuid = "test-conversation-uuid-123"
        conversation.name = "Test Conversation"
        conversation.created_by = 1
        return conversation

    def test_create_message_with_parent_id_success(self, message_service, mock_db, mock_conversation):
        """Test successful message creation with parent_message_id"""
        # Arrange
        content = "Test message content"
        sender_id = 1
        conversation_uuid = "test-conversation-uuid-123"  # Decoded UUID
        parent_message_id = 2
        
        mock_db.add = Mock()
        mock_db.flush = Mock()
        mock_db.commit = Mock()
        
        message_service.conversation_repository.get_conversation_by_uuid.return_value = mock_conversation
        message_service.conversation_repository.check_user_access_to_conversation.return_value = True
        message_service.conversation_repository.get_conversation_participants.return_value = [1, 2, 3]
        
        with patch('app.models.Message') as mock_message_class:
            mock_message = Mock()
            mock_message.id = 1
            mock_message.uuid = "new-message-uuid"
            mock_message.content = content
            mock_message.sender_id = sender_id
            mock_message.conversation_id = mock_conversation.id
            mock_message.parent_message_id = parent_message_id
            mock_message.to_dict.return_value = {
                "id": 1,
                "uuid": "new-message-uuid",
                "content": content,
                "sender_id": sender_id,
                "conversation_id": mock_conversation.id,
                "parent_message_id": parent_message_id
            }
            mock_message_class.return_value = mock_message
            
            with patch('app.models.MessageUser') as mock_msg_user_class:
                mock_msg_user_class.return_value = Mock()
                
                # Act
                result = message_service.create_message(content, sender_id, conversation_uuid, parent_message_id)
                
                # Assert
                assert result["success"] is True
                assert "data" in result
                assert result["data"]["parent_message_id"] == parent_message_id
                
                # Verify Message was created with parent_message_id
                mock_message_class.assert_called_once()
                call_args = mock_message_class.call_args
                assert call_args[1]["parent_message_id"] == parent_message_id

    def test_get_message_for_regeneration_success(self, message_service, mock_db, mock_message, mock_parent_message):
        """Test successful retrieval of message for regeneration"""
        # Arrange
        message_uuid = "test-message-uuid-123"
        user_id = 1
        
        message_service.message_repository.get_message_by_uuid.return_value = mock_message
        message_service.conversation_repository.check_user_access_to_conversation.return_value = True
        message_service.message_repository.get_message_by_id.return_value = mock_parent_message
        
        # Act
        result = message_service.get_message_for_regeneration(message_uuid, user_id)
        
        # Assert
        assert result["success"] is True
        assert "data" in result
        assert "parent_message" in result["data"]
        assert "current_message" in result["data"]
        
        # Verify parent message data
        parent_data = result["data"]["parent_message"]
        assert parent_data["id"] == 2
        assert parent_data["content"] == "Parent message content"
        
        # Verify current message data
        current_data = result["data"]["current_message"]
        assert current_data["id"] == 1
        assert current_data["parent_message_id"] == 2

    def test_get_message_for_regeneration_message_not_found(self, message_service, mock_db):
        """Test regeneration when message is not found"""
        # Arrange
        message_uuid = "non-existent-message-uuid"
        user_id = 1
        
        message_service.message_repository.get_message_by_uuid.return_value = None
        
        # Act
        result = message_service.get_message_for_regeneration(message_uuid, user_id)
        
        # Assert
        assert result["success"] is False
        assert result["error_type"] == ERROR_MESSAGE_NOT_FOUND
        assert result["error_id"] == "MSG_REGENERATE_001"

    def test_get_message_for_regeneration_access_denied(self, message_service, mock_db, mock_message):
        """Test regeneration when user doesn't have access to conversation"""
        # Arrange
        message_uuid = "test-message-uuid-123"
        user_id = 2  # Different user
        
        message_service.message_repository.get_message_by_uuid.return_value = mock_message
        message_service.conversation_repository.check_user_access_to_conversation.return_value = False
        
        # Act
        result = message_service.get_message_for_regeneration(message_uuid, user_id)
        
        # Assert
        assert result["success"] is False
        assert result["error_type"] == ERROR_MESSAGE_ACCESS_DENIED
        assert result["error_id"] == "MSG_REGENERATE_002"

    def test_get_message_for_regeneration_no_parent_message(self, message_service, mock_db, mock_message):
        """Test regeneration when message has no parent message"""
        # Arrange
        message_uuid = "test-message-uuid-123"
        user_id = 1
        
        # Create message without parent_message_id
        mock_message.parent_message_id = None
        
        message_service.message_repository.get_message_by_uuid.return_value = mock_message
        message_service.conversation_repository.check_user_access_to_conversation.return_value = True
        
        # Act
        result = message_service.get_message_for_regeneration(message_uuid, user_id)
        
        # Assert
        assert result["success"] is False
        assert result["error_type"] == ERROR_MESSAGE_NOT_FOUND
        assert result["error_id"] == "MSG_REGENERATE_004"
        assert "no parent message for regeneration" in result["error_message"]

    def test_get_message_for_regeneration_parent_not_found(self, message_service, mock_db, mock_message):
        """Test regeneration when parent message is not found"""
        # Arrange
        message_uuid = "test-message-uuid-123"
        user_id = 1
        
        message_service.message_repository.get_message_by_uuid.return_value = mock_message
        message_service.conversation_repository.check_user_access_to_conversation.return_value = True
        message_service.message_repository.get_message_by_id.return_value = None
        
        # Act
        result = message_service.get_message_for_regeneration(message_uuid, user_id)
        
        # Assert
        assert result["success"] is False
        assert result["error_type"] == ERROR_MESSAGE_NOT_FOUND
        assert result["error_id"] == "MSG_REGENERATE_003"

    def test_create_message_with_parent_id_validation(self, message_service, mock_db, mock_conversation):
        """Test message creation validation with parent_message_id"""
        # Arrange
        content = "Test message content"
        sender_id = 1
        conversation_uuid = "test-conversation-uuid-123"
        parent_message_id = 999  # Non-existent parent
        
        message_service.conversation_repository.get_conversation_by_uuid.return_value = mock_conversation
        message_service.conversation_repository.check_user_access_to_conversation.return_value = True
        
        # Act - should still succeed as parent_message_id validation is not enforced at creation
        # The foreign key constraint would be handled at database level
        result = message_service.create_message(content, sender_id, conversation_uuid, parent_message_id)
        
        # Assert
        assert result["success"] is True
        assert "data" in result

    def test_message_to_dict_includes_parent_message_id(self, mock_message):
        """Test that message to_dict includes parent_message_id"""
        # Act
        result = mock_message.to_dict()
        
        # Assert
        assert "parent_message_id" in result
        assert result["parent_message_id"] == 2

    def test_message_repository_create_with_parent_id(self):
        """Test MessageRepository create_message with parent_message_id"""
        from app.repositories.message_repository import MessageRepository
        
        # Arrange
        mock_db = Mock(spec=Session)
        mock_db.add = Mock()
        mock_db.flush = Mock()
        
        repository = MessageRepository(mock_db)
        
        with patch('app.models.Message') as mock_message_class:
            mock_message = Mock()
            mock_message_class.return_value = mock_message
            
            # Act
            result = repository.create_message(
                content="Test content",
                sender_id=1,
                conversation_id=1,
                parent_message_id=2
            )
            
            # Assert
            mock_message_class.assert_called_once_with(
                content="Test content",
                sender_id=1,
                conversation_id=1,
                parent_message_id=2
            )
            mock_db.add.assert_called_once_with(mock_message)
            mock_db.flush.assert_called_once()

    def test_message_repository_get_message_by_id(self):
        """Test MessageRepository get_message_by_id method"""
        from app.repositories.message_repository import MessageRepository
        
        # Arrange
        mock_db = Mock(spec=Session)
        mock_message = Mock(spec=Message)
        mock_db.query.return_value.filter.return_value.first.return_value = mock_message
        
        repository = MessageRepository(mock_db)
        
        # Act
        result = repository.get_message_by_id(1)
        
        # Assert
        assert result == mock_message
        mock_db.query.assert_called_once()

    def test_message_repository_get_messages_by_parent_id(self):
        """Test MessageRepository get_messages_by_parent_id method"""
        from app.repositories.message_repository import MessageRepository
        
        # Arrange
        mock_db = Mock(spec=Session)
        mock_messages = [Mock(spec=Message), Mock(spec=Message)]
        mock_db.query.return_value.filter.return_value.all.return_value = mock_messages
        
        repository = MessageRepository(mock_db)
        
        # Act
        result = repository.get_messages_by_parent_id(1)
        
        # Assert
        assert result == mock_messages
        assert len(result) == 2
        mock_db.query.assert_called_once()

    def test_regeneration_flow_integration(self, message_service, mock_db, mock_message, mock_parent_message, mock_conversation):
        """Test the complete regeneration flow integration"""
        # Arrange
        message_uuid = "test-message-uuid-123"
        user_id = 1
        
        # Mock all repository calls
        message_service.message_repository.get_message_by_uuid.return_value = mock_message
        message_service.conversation_repository.check_user_access_to_conversation.return_value = True
        message_service.message_repository.get_message_by_id.return_value = mock_parent_message
        
        # Act - Get message for regeneration
        regeneration_result = message_service.get_message_for_regeneration(message_uuid, user_id)
        
        # Assert regeneration retrieval
        assert regeneration_result["success"] is True
        
        # Arrange for message creation
        mock_db.add = Mock()
        mock_db.flush = Mock()
        mock_db.commit = Mock()
        message_service.conversation_repository.get_conversation_by_uuid.return_value = mock_conversation
        message_service.conversation_repository.get_conversation_participants.return_value = [1, 2, 3]
        
        parent_data = regeneration_result["data"]["parent_message"]
        
        with patch('app.models.Message') as mock_message_class:
            mock_new_message = Mock()
            mock_new_message.id = 3
            mock_new_message.uuid = "new-regenerated-message-uuid"
            mock_new_message.content = "Regenerated content"
            mock_new_message.sender_id = 1
            mock_new_message.conversation_id = 1
            mock_new_message.parent_message_id = parent_data["id"]
            mock_new_message.to_dict.return_value = {
                "id": 3,
                "uuid": "new-regenerated-message-uuid",
                "content": "Regenerated content",
                "sender_id": 1,
                "conversation_id": 1,
                "parent_message_id": parent_data["id"]
            }
            mock_message_class.return_value = mock_new_message
            
            with patch('app.models.MessageUser') as mock_msg_user_class:
                mock_msg_user_class.return_value = Mock()
                
                # Act - Create new message with parent relationship
                creation_result = message_service.create_message(
                    content=parent_data["content"],
                    sender_id=user_id,
                    conversation_uuid="test-conversation-uuid-123",
                    parent_message_id=parent_data["id"]
                )
                
                # Assert message creation
                assert creation_result["success"] is True
                assert creation_result["data"]["parent_message_id"] == parent_data["id"]
                
                # Verify the complete flow worked
                mock_message_class.assert_called_once()
                call_args = mock_message_class.call_args
                assert call_args[1]["parent_message_id"] == parent_data["id"]
                assert call_args[1]["content"] == parent_data["content"]




















