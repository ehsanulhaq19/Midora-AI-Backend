"""
Unit tests for grouped message service functionality.
"""

import pytest
from unittest.mock import Mock, patch
from sqlalchemy.orm import Session
from app.services.message_service import MessageService
from app.repositories.message_repository import MessageRepository
from app.repositories.conversation_repository import ConversationRepository
from app.models.message import Message
from app.models.user import User
from app.models.conversation import Conversation
from app.constants.error_types import (
    ERROR_CONVERSATION_NOT_FOUND,
    ERROR_CONVERSATION_ACCESS_DENIED,
    ERROR_MESSAGE_CREATION_FAILED
)


class TestGroupedMessageService:
    """
    Test cases for grouped message service functionality.
    """
    
    @pytest.fixture
    def mock_db(self):
        """
        Mock database session.
        """
        return Mock(spec=Session)
    
    @pytest.fixture
    def message_service(self, mock_db):
        """
        Message service instance with mocked dependencies.
        """
        return MessageService(mock_db)
    
    @pytest.fixture
    def mock_conversation(self):
        """
        Mock conversation object.
        """
        conversation = Mock(spec=Conversation)
        conversation.id = 1
        conversation.uuid = "test-conversation-uuid"
        return conversation
    
    @pytest.fixture
    def mock_user(self):
        """
        Mock user object.
        """
        user = Mock(spec=User)
        user.id = 1
        user.uuid = "test-user-uuid"
        user.email = "test@example.com"
        user.first_name = "Test"
        user.last_name = "User"
        return user
    
    @pytest.fixture
    def mock_messages(self, mock_user):
        """
        Mock message objects for testing.
        """
        # Parent message
        parent_message = Mock(spec=Message)
        parent_message.id = 1
        parent_message.uuid = "parent-message-uuid"
        parent_message.content = "Parent message"
        parent_message.sender_id = 1
        parent_message.conversation_id = 1
        parent_message.parent_message_id = None
        parent_message.created_at = "2023-01-01T10:00:00Z"
        parent_message.updated_at = "2023-01-01T10:00:00Z"
        parent_message.sender = mock_user
        parent_message.output_query_usages = []
        parent_message.to_dict.return_value = {
            "uuid": "parent-message-uuid",
            "encoded_uuid": "encoded-parent-uuid",
            "id": 1,
            "content": "Parent message",
            "sender_id": 1,
            "sender": mock_user.to_dict(),
            "conversation_id": 1,
            "parent_message_id": None,
            "created_at": "2023-01-01T10:00:00Z",
            "updated_at": "2023-01-01T10:00:00Z"
        }
        
        # Child message 1
        child_message_1 = Mock(spec=Message)
        child_message_1.id = 2
        child_message_1.uuid = "child-message-1-uuid"
        child_message_1.content = "Child message 1"
        child_message_1.sender_id = 1
        child_message_1.conversation_id = 1
        child_message_1.parent_message_id = 1
        child_message_1.created_at = "2023-01-01T10:01:00Z"
        child_message_1.updated_at = "2023-01-01T10:01:00Z"
        child_message_1.sender = mock_user
        child_message_1.output_query_usages = []
        child_message_1.to_dict.return_value = {
            "uuid": "child-message-1-uuid",
            "encoded_uuid": "encoded-child-1-uuid",
            "id": 2,
            "content": "Child message 1",
            "sender_id": 1,
            "sender": mock_user.to_dict(),
            "conversation_id": 1,
            "parent_message_id": 1,
            "created_at": "2023-01-01T10:01:00Z",
            "updated_at": "2023-01-01T10:01:00Z"
        }
        
        # Child message 2
        child_message_2 = Mock(spec=Message)
        child_message_2.id = 3
        child_message_2.uuid = "child-message-2-uuid"
        child_message_2.content = "Child message 2"
        child_message_2.sender_id = 1
        child_message_2.conversation_id = 1
        child_message_2.parent_message_id = 1
        child_message_2.created_at = "2023-01-01T10:02:00Z"
        child_message_2.updated_at = "2023-01-01T10:02:00Z"
        child_message_2.sender = mock_user
        child_message_2.output_query_usages = []
        child_message_2.to_dict.return_value = {
            "uuid": "child-message-2-uuid",
            "encoded_uuid": "encoded-child-2-uuid",
            "id": 3,
            "content": "Child message 2",
            "sender_id": 1,
            "sender": mock_user.to_dict(),
            "conversation_id": 1,
            "parent_message_id": 1,
            "created_at": "2023-01-01T10:02:00Z",
            "updated_at": "2023-01-01T10:02:00Z"
        }
        
        # Standalone message
        standalone_message = Mock(spec=Message)
        standalone_message.id = 4
        standalone_message.uuid = "standalone-message-uuid"
        standalone_message.content = "Standalone message"
        standalone_message.sender_id = 1
        standalone_message.conversation_id = 1
        standalone_message.parent_message_id = None
        standalone_message.created_at = "2023-01-01T11:00:00Z"
        standalone_message.updated_at = "2023-01-01T11:00:00Z"
        standalone_message.sender = mock_user
        standalone_message.output_query_usages = []
        standalone_message.to_dict.return_value = {
            "uuid": "standalone-message-uuid",
            "encoded_uuid": "encoded-standalone-uuid",
            "id": 4,
            "content": "Standalone message",
            "sender_id": 1,
            "sender": mock_user.to_dict(),
            "conversation_id": 1,
            "parent_message_id": None,
            "created_at": "2023-01-01T11:00:00Z",
            "updated_at": "2023-01-01T11:00:00Z"
        }
        
        return [parent_message, child_message_1, child_message_2, standalone_message]
    
    def test_get_grouped_messages_success(self, message_service, mock_conversation, mock_messages):
        """
        Test successful retrieval of grouped messages.
        """
        # Mock repository responses
        message_service.conversation_repository.get_conversation_by_uuid.return_value = mock_conversation
        message_service.conversation_repository.check_user_access_to_conversation.return_value = True
        
        # Mock grouped messages repository response
        grouped_result = {
            "grouped_items": [
                {
                    "type": "multi_message",
                    "messages": [mock_messages[1], mock_messages[2]],  # Child messages
                    "parent_message_id": 1
                },
                {
                    "type": "single_message",
                    "messages": [mock_messages[3]],  # Standalone message
                    "parent_message_id": None
                }
            ],
            "total": 2,
            "page": 1,
            "per_page": 20,
            "total_pages": 1
        }
        
        message_service.message_repository.get_grouped_messages_for_conversation.return_value = grouped_result
        message_service.message_repository.get_message_by_id.return_value = mock_messages[0]  # Parent message
        
        # Call the service method
        result = message_service.get_grouped_messages_for_conversation(
            conversation_uuid="test-conversation-uuid",
            user_id=1,
            page=1,
            per_page=20,
            order_by="-created_at"
        )
        
        # Assertions
        assert result["success"] is True
        assert "data" in result
        assert "items" in result["data"]
        assert len(result["data"]["items"]) == 2
        
        # Check first item (multi_message)
        first_item = result["data"]["items"][0]
        assert first_item["type"] == "multi_message"
        assert len(first_item["messages"]) == 2
        assert first_item["parent_message_id"] == "encoded-parent-uuid"
        
        # Check second item (single_message)
        second_item = result["data"]["items"][1]
        assert second_item["type"] == "single_message"
        assert len(second_item["messages"]) == 1
        assert second_item["parent_message_id"] is None
        
        # Verify repository calls
        message_service.conversation_repository.get_conversation_by_uuid.assert_called_once_with("test-conversation-uuid")
        message_service.conversation_repository.check_user_access_to_conversation.assert_called_once_with(1, 1)
        message_service.message_repository.get_grouped_messages_for_conversation.assert_called_once_with(1, 1, 1, 20, "-created_at")
    
    def test_get_grouped_messages_conversation_not_found(self, message_service):
        """
        Test error handling when conversation is not found.
        """
        # Mock repository response
        message_service.conversation_repository.get_conversation_by_uuid.return_value = None
        
        # Call the service method
        result = message_service.get_grouped_messages_for_conversation(
            conversation_uuid="non-existent-uuid",
            user_id=1
        )
        
        # Assertions
        assert result["success"] is False
        assert result["error_type"] == ERROR_CONVERSATION_NOT_FOUND
        assert result["error_id"] == "MSG_GET_GROUPED_001"
    
    def test_get_grouped_messages_access_denied(self, message_service, mock_conversation):
        """
        Test error handling when user doesn't have access to conversation.
        """
        # Mock repository responses
        message_service.conversation_repository.get_conversation_by_uuid.return_value = mock_conversation
        message_service.conversation_repository.check_user_access_to_conversation.return_value = False
        
        # Call the service method
        result = message_service.get_grouped_messages_for_conversation(
            conversation_uuid="test-conversation-uuid",
            user_id=1
        )
        
        # Assertions
        assert result["success"] is False
        assert result["error_type"] == ERROR_CONVERSATION_ACCESS_DENIED
        assert result["error_id"] == "MSG_GET_GROUPED_002"
    
    def test_get_grouped_messages_exception_handling(self, message_service, mock_conversation):
        """
        Test exception handling in grouped messages retrieval.
        """
        # Mock repository responses
        message_service.conversation_repository.get_conversation_by_uuid.return_value = mock_conversation
        message_service.conversation_repository.check_user_access_to_conversation.return_value = True
        message_service.message_repository.get_grouped_messages_for_conversation.side_effect = Exception("Database error")
        
        # Call the service method
        result = message_service.get_grouped_messages_for_conversation(
            conversation_uuid="test-conversation-uuid",
            user_id=1
        )
        
        # Assertions
        assert result["success"] is False
        assert result["error_type"] == ERROR_MESSAGE_CREATION_FAILED
        assert result["error_id"] == "MSG_GET_GROUPED_004"
    
    def test_get_grouped_messages_pagination(self, message_service, mock_conversation, mock_messages):
        """
        Test pagination functionality for grouped messages.
        """
        # Mock repository responses
        message_service.conversation_repository.get_conversation_by_uuid.return_value = mock_conversation
        message_service.conversation_repository.check_user_access_to_conversation.return_value = True
        
        # Mock paginated grouped messages repository response
        grouped_result = {
            "grouped_items": [
                {
                    "type": "single_message",
                    "messages": [mock_messages[3]],  # Standalone message
                    "parent_message_id": None
                }
            ],
            "total": 5,
            "page": 2,
            "per_page": 2,
            "total_pages": 3
        }
        
        message_service.message_repository.get_grouped_messages_for_conversation.return_value = grouped_result
        
        # Call the service method with pagination
        result = message_service.get_grouped_messages_for_conversation(
            conversation_uuid="test-conversation-uuid",
            user_id=1,
            page=2,
            per_page=2
        )
        
        # Assertions
        assert result["success"] is True
        assert result["data"]["total"] == 5
        assert result["data"]["page"] == 2
        assert result["data"]["per_page"] == 2
        assert result["data"]["total_pages"] == 3
        assert len(result["data"]["items"]) == 1
        
        # Verify repository call with correct pagination parameters
        message_service.message_repository.get_grouped_messages_for_conversation.assert_called_once_with(1, 1, 2, 2, "-created_at")
