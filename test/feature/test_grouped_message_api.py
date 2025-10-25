"""
Feature tests for grouped message API endpoints.
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch
from app.main import app
from app.models.user import User
from app.models.conversation import Conversation
from app.models.message import Message
from app.core.database import get_db


class TestGroupedMessageAPI:
    """
    Test cases for grouped message API endpoints.
    """
    
    @pytest.fixture
    def client(self):
        """
        Test client for FastAPI app.
        """
        return TestClient(app)
    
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
        user.user_type = "user"
        user.is_active = True
        user.is_onboarded = True
        return user
    
    @pytest.fixture
    def mock_conversation(self):
        """
        Mock conversation object.
        """
        conversation = Mock(spec=Conversation)
        conversation.id = 1
        conversation.uuid = "test-conversation-uuid"
        conversation.encoded_uuid = "encoded-conversation-uuid"
        return conversation
    
    @pytest.fixture
    def mock_messages(self, mock_user):
        """
        Mock message objects for testing.
        """
        # Parent message
        parent_message = Mock(spec=Message)
        parent_message.id = 1
        parent_message.uuid = "parent-message-uuid"
        parent_message.encoded_uuid = "encoded-parent-uuid"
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
            "sender": {
                "uuid": "test-user-uuid",
                "email": "test@example.com",
                "first_name": "Test",
                "last_name": "User"
            },
            "conversation_id": 1,
            "parent_message_id": None,
            "created_at": "2023-01-01T10:00:00Z",
            "updated_at": "2023-01-01T10:00:00Z"
        }
        
        # Child message 1
        child_message_1 = Mock(spec=Message)
        child_message_1.id = 2
        child_message_1.uuid = "child-message-1-uuid"
        child_message_1.encoded_uuid = "encoded-child-1-uuid"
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
            "sender": {
                "uuid": "test-user-uuid",
                "email": "test@example.com",
                "first_name": "Test",
                "last_name": "User"
            },
            "conversation_id": 1,
            "parent_message_id": 1,
            "created_at": "2023-01-01T10:01:00Z",
            "updated_at": "2023-01-01T10:01:00Z"
        }
        
        # Child message 2
        child_message_2 = Mock(spec=Message)
        child_message_2.id = 3
        child_message_2.uuid = "child-message-2-uuid"
        child_message_2.encoded_uuid = "encoded-child-2-uuid"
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
            "sender": {
                "uuid": "test-user-uuid",
                "email": "test@example.com",
                "first_name": "Test",
                "last_name": "User"
            },
            "conversation_id": 1,
            "parent_message_id": 1,
            "created_at": "2023-01-01T10:02:00Z",
            "updated_at": "2023-01-01T10:02:00Z"
        }
        
        # Standalone message
        standalone_message = Mock(spec=Message)
        standalone_message.id = 4
        standalone_message.uuid = "standalone-message-uuid"
        standalone_message.encoded_uuid = "encoded-standalone-uuid"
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
            "sender": {
                "uuid": "test-user-uuid",
                "email": "test@example.com",
                "first_name": "Test",
                "last_name": "User"
            },
            "conversation_id": 1,
            "parent_message_id": None,
            "created_at": "2023-01-01T11:00:00Z",
            "updated_at": "2023-01-01T11:00:00Z"
        }
        
        return [parent_message, child_message_1, child_message_2, standalone_message]
    
    @patch('app.services.auth_service.AuthService.get_current_user_with_roles')
    @patch('app.services.uuid_service.uuid_service.decode_uuid')
    @patch('app.services.message_service.MessageService.get_grouped_messages_for_conversation')
    def test_get_grouped_messages_success(
        self, 
        mock_get_grouped_messages, 
        mock_decode_uuid, 
        mock_auth, 
        client, 
        mock_user, 
        mock_conversation, 
        mock_messages
    ):
        """
        Test successful retrieval of grouped messages via API.
        """
        # Mock authentication
        mock_auth.return_value = {"id": 1, "user_type": "user"}
        
        # Mock UUID decoding
        mock_decode_uuid.return_value = "test-conversation-uuid"
        
        # Mock service response
        mock_get_grouped_messages.return_value = {
            "success": True,
            "data": {
                "items": [
                    {
                        "type": "multi_message",
                        "messages": [
                            {
                                "uuid": "encoded-child-2-uuid",
                                "content": "Child message 2",
                                "sender": {
                                    "uuid": "test-user-uuid",
                                    "email": "test@example.com",
                                    "first_name": "Test",
                                    "last_name": "User"
                                },
                                "model_name": None,
                                "created_at": "2023-01-01T10:02:00Z",
                                "updated_at": "2023-01-01T10:02:00Z"
                            },
                            {
                                "uuid": "encoded-child-1-uuid",
                                "content": "Child message 1",
                                "sender": {
                                    "uuid": "test-user-uuid",
                                    "email": "test@example.com",
                                    "first_name": "Test",
                                    "last_name": "User"
                                },
                                "model_name": None,
                                "created_at": "2023-01-01T10:01:00Z",
                                "updated_at": "2023-01-01T10:01:00Z"
                            }
                        ],
                        "parent_message_id": "encoded-parent-uuid"
                    },
                    {
                        "type": "single_message",
                        "messages": [
                            {
                                "uuid": "encoded-standalone-uuid",
                                "content": "Standalone message",
                                "sender": {
                                    "uuid": "test-user-uuid",
                                    "email": "test@example.com",
                                    "first_name": "Test",
                                    "last_name": "User"
                                },
                                "model_name": None,
                                "created_at": "2023-01-01T11:00:00Z",
                                "updated_at": "2023-01-01T11:00:00Z"
                            }
                        ],
                        "parent_message_id": None
                    }
                ],
                "total": 2,
                "page": 1,
                "per_page": 20,
                "total_pages": 1
            }
        }
        
        # Make API request
        response = client.get(
            "/api/v1/messages/conversations/encoded-conversation-uuid",
            headers={"Authorization": "Bearer test-token"}
        )
        
        # Assertions
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] is True
        assert "data" in data
        assert "items" in data["data"]
        assert len(data["data"]["items"]) == 2
        
        # Check first item (multi_message)
        first_item = data["data"]["items"][0]
        assert first_item["type"] == "multi_message"
        assert len(first_item["messages"]) == 2
        assert first_item["parent_message_id"] == "encoded-parent-uuid"
        
        # Check second item (single_message)
        second_item = data["data"]["items"][1]
        assert second_item["type"] == "single_message"
        assert len(second_item["messages"]) == 1
        assert second_item["parent_message_id"] is None
        
        # Check pagination info
        assert data["data"]["total"] == 2
        assert data["data"]["page"] == 1
        assert data["data"]["per_page"] == 20
        assert data["data"]["total_pages"] == 1
    
    @patch('app.services.auth_service.AuthService.get_current_user_with_roles')
    def test_get_grouped_messages_invalid_token(self, mock_auth, client):
        """
        Test API error handling for invalid token.
        """
        # Mock authentication failure
        mock_auth.return_value = None
        
        # Make API request
        response = client.get(
            "/api/v1/messages/conversations/encoded-conversation-uuid",
            headers={"Authorization": "Bearer invalid-token"}
        )
        
        # Assertions
        assert response.status_code == 401
        data = response.json()
        assert data["success"] is False
        assert data["error_type"] == "INVALID_TOKEN"
        assert data["error_id"] == "MSG_GET_001"
    
    @patch('app.services.auth_service.AuthService.get_current_user_with_roles')
    @patch('app.services.uuid_service.uuid_service.decode_uuid')
    def test_get_grouped_messages_invalid_uuid(self, mock_decode_uuid, mock_auth, client):
        """
        Test API error handling for invalid UUID.
        """
        # Mock authentication
        mock_auth.return_value = {"id": 1, "user_type": "user"}
        
        # Mock UUID decoding failure
        mock_decode_uuid.side_effect = ValueError("Invalid UUID")
        
        # Make API request
        response = client.get(
            "/api/v1/messages/conversations/invalid-uuid",
            headers={"Authorization": "Bearer test-token"}
        )
        
        # Assertions
        assert response.status_code == 400
        data = response.json()
        assert data["success"] is False
        assert data["error_type"] == "INVALID_ENCODED_UUID"
        assert data["error_id"] == "MSG_GET_002"
    
    @patch('app.services.auth_service.AuthService.get_current_user_with_roles')
    @patch('app.services.uuid_service.uuid_service.decode_uuid')
    @patch('app.services.message_service.MessageService.get_grouped_messages_for_conversation')
    def test_get_grouped_messages_pagination(
        self, 
        mock_get_grouped_messages, 
        mock_decode_uuid, 
        mock_auth, 
        client
    ):
        """
        Test pagination functionality for grouped messages API.
        """
        # Mock authentication
        mock_auth.return_value = {"id": 1, "user_type": "user"}
        
        # Mock UUID decoding
        mock_decode_uuid.return_value = "test-conversation-uuid"
        
        # Mock service response with pagination
        mock_get_grouped_messages.return_value = {
            "success": True,
            "data": {
                "items": [
                    {
                        "type": "single_message",
                        "messages": [
                            {
                                "uuid": "encoded-message-uuid",
                                "content": "Test message",
                                "sender": {
                                    "uuid": "test-user-uuid",
                                    "email": "test@example.com",
                                    "first_name": "Test",
                                    "last_name": "User"
                                },
                                "model_name": None,
                                "created_at": "2023-01-01T11:00:00Z",
                                "updated_at": "2023-01-01T11:00:00Z"
                            }
                        ],
                        "parent_message_id": None
                    }
                ],
                "total": 5,
                "page": 2,
                "per_page": 2,
                "total_pages": 3
            }
        }
        
        # Make API request with pagination parameters
        response = client.get(
            "/api/v1/messages/conversations/encoded-conversation-uuid?page=2&per_page=2",
            headers={"Authorization": "Bearer test-token"}
        )
        
        # Assertions
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] is True
        assert data["data"]["total"] == 5
        assert data["data"]["page"] == 2
        assert data["data"]["per_page"] == 2
        assert data["data"]["total_pages"] == 3
        
        # Verify service was called with correct pagination parameters
        mock_get_grouped_messages.assert_called_once_with(
            conversation_uuid="test-conversation-uuid",
            user_id=1,
            page=2,
            per_page=2,
            order_by="-created_at"
        )
