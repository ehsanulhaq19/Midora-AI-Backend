"""
Feature tests for Regenerate AI Stream API
Tests the complete regenerate AI stream endpoint functionality
"""

import pytest
import json
from unittest.mock import Mock, patch, AsyncMock
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app.main import app
from app.models import Message, User, Conversation
from app.services.uuid_service import UUIDService

class TestRegenerateAIStreamAPI:
    """Test cases for Regenerate AI Stream API endpoint"""
    
    @pytest.fixture
    def client(self):
        """FastAPI test client"""
        return TestClient(app)
    
    @pytest.fixture
    def mock_db(self):
        """Mock database session"""
        return Mock(spec=Session)
    
    @pytest.fixture
    def mock_user(self):
        """Mock user object"""
        user = Mock(spec=User)
        user.id = 1
        user.email = "test@example.com"
        user.is_verified = True
        return user
    
    @pytest.fixture
    def mock_message(self):
        """Mock message object with parent_message_id"""
        message = Mock(spec=Message)
        message.id = 1
        message.uuid = "test-message-uuid-123"
        message.content = "Test AI response"
        message.sender_id = 2  # Bot user
        message.conversation_id = 1
        message.parent_message_id = 2
        message.created_at = "2024-01-15T10:30:00Z"
        message.updated_at = "2024-01-15T10:30:00Z"
        return message
    
    @pytest.fixture
    def mock_parent_message(self):
        """Mock parent message object"""
        parent_message = Mock(spec=Message)
        parent_message.id = 2
        parent_message.uuid = "test-parent-message-uuid-456"
        parent_message.content = "What is the capital of France?"
        parent_message.sender_id = 1  # User
        parent_message.conversation_id = 1
        parent_message.parent_message_id = None
        parent_message.created_at = "2024-01-15T10:25:00Z"
        parent_message.updated_at = "2024-01-15T10:25:00Z"
        return parent_message
    
    @pytest.fixture
    def mock_conversation(self):
        """Mock conversation object"""
        conversation = Mock(spec=Conversation)
        conversation.id = 1
        conversation.uuid = "test-conversation-uuid-789"
        conversation.name = "Test Conversation"
        conversation.created_by = 1
        return conversation
    
    @pytest.fixture
    def mock_bot_user(self):
        """Mock bot user object"""
        bot_user = Mock(spec=User)
        bot_user.id = 2
        bot_user.email = "bot@midora.ai"
        bot_user.is_verified = True
        return bot_user
    
    @pytest.fixture
    def valid_token(self):
        """Valid JWT token for testing"""
        return "valid_test_token"
    
    @pytest.fixture
    def encoded_message_uuid(self):
        """Encoded message UUID for testing"""
        uuid_service = UUIDService()
        return uuid_service.encode_uuid("test-message-uuid-123")
    
    @pytest.fixture
    def encoded_conversation_uuid(self):
        """Encoded conversation UUID for testing"""
        uuid_service = UUIDService()
        return uuid_service.encode_uuid("test-conversation-uuid-789")

    @patch('app.routes.v1.ai_content.AuthService')
    @patch('app.routes.v1.ai_content.MessageService')
    @patch('app.routes.v1.ai_content.BotUserService')
    @patch('app.routes.v1.ai_content.ConversationRepository')
    @patch('app.routes.v1.ai_content.AIContentStreamingService')
    def test_regenerate_stream_success(
        self,
        mock_streaming_service,
        mock_conv_repo,
        mock_bot_service,
        mock_message_service,
        mock_auth_service,
        client,
        valid_token,
        encoded_message_uuid,
        encoded_conversation_uuid,
        mock_user,
        mock_message,
        mock_parent_message,
        mock_conversation,
        mock_bot_user
    ):
        """Test successful regenerate stream request"""
        # Arrange
        request_data = {
            "message_uuid": encoded_message_uuid,
            "ai_model_uuid": None
        }
        
        # Mock authentication
        mock_auth_instance = mock_auth_service.return_value
        mock_auth_instance.get_current_user.return_value = {
            "id": 1,
            "email": "test@example.com"
        }
        
        # Mock bot service
        mock_bot_instance = mock_bot_service.return_value
        mock_bot_instance.get_bot_user.return_value = mock_bot_user
        
        # Mock message service
        mock_msg_service_instance = mock_message_service.return_value
        mock_msg_service_instance.get_message_for_regeneration.return_value = {
            "success": True,
            "data": {
                "parent_message": {
                    "id": 2,
                    "uuid": "test-parent-message-uuid-456",
                    "content": "What is the capital of France?",
                    "sender_id": 1,
                    "conversation_id": 1,
                    "parent_message_id": None
                },
                "current_message": {
                    "id": 1,
                    "uuid": "test-message-uuid-123",
                    "content": "Test AI response",
                    "sender_id": 2,
                    "conversation_id": 1,
                    "parent_message_id": 2
                }
            }
        }
        
        mock_msg_service_instance.create_message.return_value = {
            "success": True,
            "data": {
                "message": {
                    "id": 3,
                    "uuid": "new-message-uuid",
                    "content": "What is the capital of France?",
                    "sender_id": 1,
                    "conversation_id": 1,
                    "parent_message_id": 2
                }
            }
        }
        
        # Mock conversation repository
        mock_conv_repo_instance = mock_conv_repo.return_value
        mock_conv_repo_instance.get_conversation_by_uuid.return_value = mock_conversation
        mock_conv_repo_instance.add_conversation_users.return_value = None
        
        # Mock streaming service
        mock_streaming_instance = mock_streaming_service.return_value
        
        async def mock_stream_generator():
            yield 'data: {"type": "initial_metadata", "conversation_uuid": "' + encoded_conversation_uuid + '"}\n\n'
            yield 'data: {"type": "analyzing", "message": "Analyzing your query..."}\n\n'
            yield 'data: {"type": "model_selection", "selected_model": "gpt-4"}\n\n'
            yield 'data: {"type": "generating", "message": "Generating response..."}\n\n'
            yield 'data: {"type": "content", "chunk": "The capital of France is Paris."}\n\n'
            yield 'data: {"type": "completion", "model_used": "gpt-4"}\n\n'
        
        mock_streaming_instance.generate_stream = mock_stream_generator
        
        # Act
        response = client.post(
            "/api/v1/ai-content/regenerate-stream",
            json=request_data,
            headers={"Authorization": f"Bearer {valid_token}"}
        )
        
        # Assert
        assert response.status_code == 200
        assert response.headers["content-type"] == "text/plain; charset=utf-8"
        assert response.headers["cache-control"] == "no-cache"
        assert response.headers["connection"] == "keep-alive"
        
        # Verify streaming content
        content = response.text
        assert "initial_metadata" in content
        assert "analyzing" in content
        assert "model_selection" in content
        assert "generating" in content
        assert "content" in content
        assert "completion" in content
        
        # Verify service calls
        mock_auth_instance.get_current_user.assert_called_once_with(valid_token)
        mock_msg_service_instance.get_message_for_regeneration.assert_called_once()
        mock_msg_service_instance.create_message.assert_called_once()
        mock_streaming_instance.generate_stream.assert_called_once()

    @patch('app.routes.v1.ai_content.AuthService')
    def test_regenerate_stream_invalid_token(
        self,
        mock_auth_service,
        client,
        encoded_message_uuid
    ):
        """Test regenerate stream with invalid token"""
        # Arrange
        request_data = {
            "message_uuid": encoded_message_uuid
        }
        
        # Mock authentication failure
        mock_auth_instance = mock_auth_service.return_value
        mock_auth_instance.get_current_user.return_value = None
        
        # Act
        response = client.post(
            "/api/v1/ai-content/regenerate-stream",
            json=request_data,
            headers={"Authorization": "Bearer invalid_token"}
        )
        
        # Assert
        assert response.status_code == 401
        response_data = response.json()
        assert response_data["success"] is False
        assert response_data["error_type"] == "INVALID_TOKEN"
        assert "Invalid or expired token" in response_data["error_message"]

    @patch('app.routes.v1.ai_content.AuthService')
    @patch('app.routes.v1.ai_content.MessageService')
    def test_regenerate_stream_message_not_found(
        self,
        mock_message_service,
        mock_auth_service,
        client,
        valid_token,
        encoded_message_uuid,
        mock_user
    ):
        """Test regenerate stream when message is not found"""
        # Arrange
        request_data = {
            "message_uuid": encoded_message_uuid
        }
        
        # Mock authentication
        mock_auth_instance = mock_auth_service.return_value
        mock_auth_instance.get_current_user.return_value = {
            "id": 1,
            "email": "test@example.com"
        }
        
        # Mock message service failure
        mock_msg_service_instance = mock_message_service.return_value
        mock_msg_service_instance.get_message_for_regeneration.return_value = {
            "success": False,
            "error_type": "MESSAGE_NOT_FOUND",
            "error_message": "Message not found",
            "error_id": "MSG_REGENERATE_001"
        }
        
        # Act
        response = client.post(
            "/api/v1/ai-content/regenerate-stream",
            json=request_data,
            headers={"Authorization": f"Bearer {valid_token}"}
        )
        
        # Assert
        assert response.status_code == 404
        response_data = response.json()
        assert response_data["success"] is False
        assert response_data["error_type"] == "MESSAGE_NOT_FOUND"
        assert "Message not found" in response_data["error_message"]

    @patch('app.routes.v1.ai_content.AuthService')
    @patch('app.routes.v1.ai_content.BotUserService')
    def test_regenerate_stream_bot_user_not_found(
        self,
        mock_bot_service,
        mock_auth_service,
        client,
        valid_token,
        encoded_message_uuid,
        mock_user
    ):
        """Test regenerate stream when bot user is not found"""
        # Arrange
        request_data = {
            "message_uuid": encoded_message_uuid
        }
        
        # Mock authentication
        mock_auth_instance = mock_auth_service.return_value
        mock_auth_instance.get_current_user.return_value = {
            "id": 1,
            "email": "test@example.com"
        }
        
        # Mock bot service failure
        mock_bot_instance = mock_bot_service.return_value
        mock_bot_instance.get_bot_user.return_value = None
        
        # Act
        response = client.post(
            "/api/v1/ai-content/regenerate-stream",
            json=request_data,
            headers={"Authorization": f"Bearer {valid_token}"}
        )
        
        # Assert
        assert response.status_code == 500
        response_data = response.json()
        assert response_data["success"] is False
        assert response_data["error_type"] == "BOT_USER_NOT_FOUND"
        assert "Bot user not found in the system" in response_data["error_message"]

    def test_regenerate_stream_invalid_uuid_format(
        self,
        client,
        valid_token
    ):
        """Test regenerate stream with invalid UUID format"""
        # Arrange
        request_data = {
            "message_uuid": "invalid-uuid-format"
        }
        
        # Act
        response = client.post(
            "/api/v1/ai-content/regenerate-stream",
            json=request_data,
            headers={"Authorization": f"Bearer {valid_token}"}
        )
        
        # Assert
        assert response.status_code == 400
        response_data = response.json()
        assert response_data["success"] is False
        assert response_data["error_type"] == "INVALID_CONVERSATION_UUID"
        assert "Invalid message UUID format" in response_data["error_message"]

    def test_regenerate_stream_missing_message_uuid(
        self,
        client,
        valid_token
    ):
        """Test regenerate stream with missing message UUID"""
        # Arrange
        request_data = {}
        
        # Act
        response = client.post(
            "/api/v1/ai-content/regenerate-stream",
            json=request_data,
            headers={"Authorization": f"Bearer {valid_token}"}
        )
        
        # Assert
        assert response.status_code == 422  # Validation error

    @patch('app.routes.v1.ai_content.AuthService')
    @patch('app.routes.v1.ai_content.MessageService')
    @patch('app.routes.v1.ai_content.BotUserService')
    @patch('app.routes.v1.ai_content.ConversationRepository')
    def test_regenerate_stream_no_parent_message(
        self,
        mock_conv_repo,
        mock_bot_service,
        mock_message_service,
        mock_auth_service,
        client,
        valid_token,
        encoded_message_uuid,
        mock_user,
        mock_message,
        mock_conversation,
        mock_bot_user
    ):
        """Test regenerate stream when message has no parent message"""
        # Arrange
        request_data = {
            "message_uuid": encoded_message_uuid
        }
        
        # Mock authentication
        mock_auth_instance = mock_auth_service.return_value
        mock_auth_instance.get_current_user.return_value = {
            "id": 1,
            "email": "test@example.com"
        }
        
        # Mock bot service
        mock_bot_instance = mock_bot_service.return_value
        mock_bot_instance.get_bot_user.return_value = mock_bot_user
        
        # Mock message service - no parent message
        mock_msg_service_instance = mock_message_service.return_value
        mock_msg_service_instance.get_message_for_regeneration.return_value = {
            "success": False,
            "error_type": "MESSAGE_NOT_FOUND",
            "error_message": "Message has no parent message for regeneration",
            "error_id": "MSG_REGENERATE_004"
        }
        
        # Act
        response = client.post(
            "/api/v1/ai-content/regenerate-stream",
            json=request_data,
            headers={"Authorization": f"Bearer {valid_token}"}
        )
        
        # Assert
        assert response.status_code == 404
        response_data = response.json()
        assert response_data["success"] is False
        assert response_data["error_type"] == "MESSAGE_NOT_FOUND"
        assert "no parent message for regeneration" in response_data["error_message"]

    @patch('app.routes.v1.ai_content.AuthService')
    @patch('app.routes.v1.ai_content.MessageService')
    @patch('app.routes.v1.ai_content.BotUserService')
    @patch('app.routes.v1.ai_content.ConversationRepository')
    @patch('app.routes.v1.ai_content.AIContentStreamingService')
    def test_regenerate_stream_with_specific_model(
        self,
        mock_streaming_service,
        mock_conv_repo,
        mock_bot_service,
        mock_message_service,
        mock_auth_service,
        client,
        valid_token,
        encoded_message_uuid,
        encoded_conversation_uuid,
        mock_user,
        mock_message,
        mock_parent_message,
        mock_conversation,
        mock_bot_user
    ):
        """Test regenerate stream with specific AI model"""
        # Arrange
        encoded_model_uuid = "encoded-model-uuid-123"
        request_data = {
            "message_uuid": encoded_message_uuid,
            "ai_model_uuid": encoded_model_uuid
        }
        
        # Mock authentication
        mock_auth_instance = mock_auth_service.return_value
        mock_auth_instance.get_current_user.return_value = {
            "id": 1,
            "email": "test@example.com"
        }
        
        # Mock bot service
        mock_bot_instance = mock_bot_service.return_value
        mock_bot_instance.get_bot_user.return_value = mock_bot_user
        
        # Mock message service
        mock_msg_service_instance = mock_message_service.return_value
        mock_msg_service_instance.get_message_for_regeneration.return_value = {
            "success": True,
            "data": {
                "parent_message": {
                    "id": 2,
                    "content": "What is the capital of France?",
                    "sender_id": 1,
                    "conversation_id": 1
                },
                "current_message": {
                    "id": 1,
                    "parent_message_id": 2
                }
            }
        }
        
        mock_msg_service_instance.create_message.return_value = {
            "success": True,
            "data": {
                "message": {
                    "id": 3,
                    "content": "What is the capital of France?",
                    "sender_id": 1,
                    "conversation_id": 1,
                    "parent_message_id": 2
                }
            }
        }
        
        # Mock conversation repository
        mock_conv_repo_instance = mock_conv_repo.return_value
        mock_conv_repo_instance.get_conversation_by_uuid.return_value = mock_conversation
        mock_conv_repo_instance.add_conversation_users.return_value = None
        
        # Mock streaming service
        mock_streaming_instance = mock_streaming_service.return_value
        
        async def mock_stream_generator():
            yield 'data: {"type": "initial_metadata"}\n\n'
            yield 'data: {"type": "content", "chunk": "Paris is the capital of France."}\n\n'
            yield 'data: {"type": "completion", "model_used": "gpt-4"}\n\n'
        
        mock_streaming_instance.generate_stream = mock_stream_generator
        
        # Act
        response = client.post(
            "/api/v1/ai-content/regenerate-stream",
            json=request_data,
            headers={"Authorization": f"Bearer {valid_token}"}
        )
        
        # Assert
        assert response.status_code == 200
        
        # Verify that the streaming service was called with the specific model UUID
        call_args = mock_streaming_instance.generate_stream.call_args
        assert call_args[1]["ai_model_uuid"] == encoded_model_uuid

    def test_regenerate_stream_unauthorized_access(self, client, encoded_message_uuid):
        """Test regenerate stream without authorization header"""
        # Arrange
        request_data = {
            "message_uuid": encoded_message_uuid
        }
        
        # Act
        response = client.post(
            "/api/v1/ai-content/regenerate-stream",
            json=request_data
        )
        
        # Assert
        assert response.status_code == 403  # Forbidden due to missing auth header




















