"""
Unit tests for AI Content Generation with Conversation Management
"""

import pytest
from unittest.mock import Mock, patch, AsyncMock
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app.main import app
from app.models.user import User, USER_TYPE_USER, USER_TYPE_BOT
from app.models.conversation import Conversation
from app.models.message import Message
from app.services.auth_service import AuthService
from app.services.bot_user_service import BotUserService
from app.services.conversation_service import ConversationService
from app.services.message_service import MessageService
from app.services.ai_routing_service import AIRoutingService
from app.constants.error_types import (
    ERROR_INVALID_TOKEN,
    ERROR_BOT_USER_NOT_FOUND,
    ERROR_CONVERSATION_CREATION_FAILED,
    ERROR_MESSAGE_CREATION_FAILED,
    ERROR_INVALID_CONVERSATION_UUID
)

client = TestClient(app)

class TestAIContentGenerationWithConversation:
    """Test cases for AI content generation with conversation management"""
    
    @pytest.fixture
    def mock_db(self):
        """Mock database session"""
        return Mock(spec=Session)
    
    @pytest.fixture
    def mock_user(self):
        """Mock authenticated user"""
        user = Mock(spec=User)
        user.id = 1
        user.email = "test@example.com"
        user.username = "testuser"
        user.first_name = "Test"
        user.last_name = "User"
        user.is_active = True
        user.is_verified = True
        user.user_type = USER_TYPE_USER
        return user
    
    @pytest.fixture
    def mock_bot_user(self):
        """Mock bot user"""
        bot_user = Mock(spec=User)
        bot_user.id = 2
        bot_user.email = "bot@midora.ai"
        bot_user.username = "midora_bot"
        bot_user.first_name = "Midora"
        bot_user.last_name = "Bot"
        bot_user.is_active = True
        bot_user.is_verified = True
        bot_user.user_type = USER_TYPE_BOT
        return bot_user
    
    @pytest.fixture
    def mock_conversation(self):
        """Mock conversation"""
        conversation = Mock(spec=Conversation)
        conversation.id = 1
        conversation.uuid = "test-conversation-uuid"
        conversation.name = "Test Conversation"
        conversation.created_by = 1
        return conversation
    
    @pytest.fixture
    def mock_message(self):
        """Mock message"""
        message = Mock(spec=Message)
        message.id = 1
        message.uuid = "test-message-uuid"
        message.content = "Test message content"
        message.sender_id = 1
        message.conversation_id = 1
        return message
    
    @pytest.fixture
    def valid_token(self):
        """Valid JWT token for testing"""
        return "valid.jwt.token"
    
    @pytest.fixture
    def invalid_token(self):
        """Invalid JWT token for testing"""
        return "invalid.jwt.token"

    @patch('app.routes.v1.ai_content.AuthService')
    @patch('app.routes.v1.ai_content.BotUserService')
    @patch('app.routes.v1.ai_content.ConversationService')
    @patch('app.routes.v1.ai_content.MessageService')
    @patch('app.routes.v1.ai_content.AIRoutingService')
    @patch('app.routes.v1.ai_content.UserRepository')
    async def test_generate_content_new_conversation_success(
        self, 
        mock_user_repo, 
        mock_ai_service, 
        mock_message_service, 
        mock_conversation_service, 
        mock_bot_service, 
        mock_auth_service,
        mock_db,
        mock_user,
        mock_bot_user,
        mock_conversation,
        mock_message,
        valid_token
    ):
        """Test successful content generation with new conversation creation"""
        
        # Setup mocks
        mock_auth_instance = Mock()
        mock_auth_instance.get_current_user.return_value = mock_user
        
        mock_bot_instance = Mock()
        mock_bot_instance.get_bot_user.return_value = mock_bot_user.to_dict()
        
        mock_user_repo_instance = Mock()
        mock_user_repo_instance.get_user_by_email.return_value = mock_bot_user
        
        mock_conversation_instance = Mock()
        mock_conversation_instance.create_conversation.return_value = {
            "success": True,
            "data": mock_conversation.to_dict()
        }
        
        mock_message_instance = Mock()
        mock_message_instance.create_message.return_value = {
            "success": True,
            "data": mock_message.to_dict()
        }
        
        mock_ai_instance = Mock()
        mock_ai_instance.generate_content = AsyncMock(return_value={
            "success": True,
            "content": "Generated AI response",
            "model_used": "gpt-4",
            "query_category": "general",
            "category_confidence": 0.95,
            "selected_provider": "OpenAI",
            "selected_model": "gpt-4"
        })
        
        # Configure mock constructors
        mock_auth_service.return_value = mock_auth_instance
        mock_bot_service.return_value = mock_bot_instance
        mock_user_repo.return_value = mock_user_repo_instance
        mock_conversation_service.return_value = mock_conversation_instance
        mock_message_service.return_value = mock_message_instance
        mock_ai_service.return_value = mock_ai_instance
        
        # Test request
        response = client.post(
            "/api/v1/ai-content/generate",
            headers={"Authorization": f"Bearer {valid_token}"},
            json={"query": "What is AI?"}
        )
        
        # Assertions
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["content"] == "Generated AI response"
        assert data["conversation_uuid"] == mock_conversation.uuid
        assert data["model_used"] == "gpt-4"
        
        # Verify service calls
        mock_auth_instance.get_current_user.assert_called_once_with(valid_token)
        mock_bot_instance.get_bot_user.assert_called_once()
        mock_conversation_instance.create_conversation.assert_called_once()
        mock_message_instance.create_message.assert_called()
        mock_ai_instance.generate_content.assert_called_once()

    @patch('app.routes.v1.ai_content.AuthService')
    async def test_generate_content_invalid_token(
        self, 
        mock_auth_service,
        mock_db,
        invalid_token
    ):
        """Test content generation with invalid token"""
        
        # Setup mock
        mock_auth_instance = Mock()
        mock_auth_instance.get_current_user.return_value = None
        
        mock_auth_service.return_value = mock_auth_instance
        
        # Test request
        response = client.post(
            "/api/v1/ai-content/generate",
            headers={"Authorization": f"Bearer {invalid_token}"},
            json={"query": "What is AI?"}
        )
        
        # Assertions
        assert response.status_code == 401
        data = response.json()
        assert data["error"]["type"] == ERROR_INVALID_TOKEN

    @patch('app.routes.v1.ai_content.AuthService')
    @patch('app.routes.v1.ai_content.BotUserService')
    async def test_generate_content_bot_user_not_found(
        self, 
        mock_bot_service, 
        mock_auth_service,
        mock_db,
        mock_user,
        valid_token
    ):
        """Test content generation when bot user is not found"""
        
        # Setup mocks
        mock_auth_instance = Mock()
        mock_auth_instance.get_current_user.return_value = mock_user
        
        mock_bot_instance = Mock()
        mock_bot_instance.get_bot_user.return_value = None
        
        mock_auth_service.return_value = mock_auth_instance
        mock_bot_service.return_value = mock_bot_instance
        
        # Test request
        response = client.post(
            "/api/v1/ai-content/generate",
            headers={"Authorization": f"Bearer {valid_token}"},
            json={"query": "What is AI?"}
        )
        
        # Assertions
        assert response.status_code == 500
        data = response.json()
        assert data["error"]["type"] == ERROR_BOT_USER_NOT_FOUND

    @patch('app.routes.v1.ai_content.AuthService')
    @patch('app.routes.v1.ai_content.BotUserService')
    @patch('app.routes.v1.ai_content.ConversationService')
    @patch('app.routes.v1.ai_content.UserRepository')
    async def test_generate_content_conversation_creation_failed(
        self, 
        mock_user_repo, 
        mock_conversation_service, 
        mock_bot_service, 
        mock_auth_service,
        mock_db,
        mock_user,
        mock_bot_user,
        valid_token
    ):
        """Test content generation when conversation creation fails"""
        
        # Setup mocks
        mock_auth_instance = Mock()
        mock_auth_instance.get_current_user.return_value = mock_user
        
        mock_bot_instance = Mock()
        mock_bot_instance.get_bot_user.return_value = mock_bot_user.to_dict()
        
        mock_user_repo_instance = Mock()
        mock_user_repo_instance.get_user_by_email.return_value = mock_bot_user
        
        mock_conversation_instance = Mock()
        mock_conversation_instance.create_conversation.return_value = {
            "success": False,
            "error": "Failed to create conversation"
        }
        
        mock_auth_service.return_value = mock_auth_instance
        mock_bot_service.return_value = mock_bot_instance
        mock_user_repo.return_value = mock_user_repo_instance
        mock_conversation_service.return_value = mock_conversation_instance
        
        # Test request
        response = client.post(
            "/api/v1/ai-content/generate",
            headers={"Authorization": f"Bearer {valid_token}"},
            json={"query": "What is AI?"}
        )
        
        # Assertions
        assert response.status_code == 500
        data = response.json()
        assert data["error"]["type"] == ERROR_CONVERSATION_CREATION_FAILED

    @patch('app.routes.v1.ai_content.AuthService')
    @patch('app.routes.v1.ai_content.BotUserService')
    @patch('app.routes.v1.ai_content.ConversationService')
    @patch('app.routes.v1.ai_content.MessageService')
    @patch('app.routes.v1.ai_content.UserRepository')
    @patch('app.routes.v1.ai_content.ConversationRepository')
    @patch('app.routes.v1.ai_content.UUIDService')
    async def test_generate_content_existing_conversation_success(
        self, 
        mock_uuid_service, 
        mock_conv_repo, 
        mock_user_repo, 
        mock_message_service, 
        mock_conversation_service, 
        mock_bot_service, 
        mock_auth_service,
        mock_db,
        mock_user,
        mock_bot_user,
        mock_conversation,
        mock_message,
        valid_token
    ):
        """Test successful content generation with existing conversation"""
        
        conversation_uuid = "encoded-conversation-uuid"
        decoded_uuid = "decoded-conversation-uuid"
        
        # Setup mocks
        mock_auth_instance = Mock()
        mock_auth_instance.get_current_user.return_value = mock_user
        
        mock_bot_instance = Mock()
        mock_bot_instance.get_bot_user.return_value = mock_bot_user.to_dict()
        
        mock_user_repo_instance = Mock()
        mock_user_repo_instance.get_user_by_email.return_value = mock_bot_user
        
        mock_uuid_instance = Mock()
        mock_uuid_instance.decode_uuid.return_value = decoded_uuid
        
        mock_conv_repo_instance = Mock()
        mock_conv_repo_instance.get_conversation_by_uuid.return_value = mock_conversation
        
        mock_message_instance = Mock()
        mock_message_instance.create_message.return_value = {
            "success": True,
            "data": mock_message.to_dict()
        }
        
        mock_auth_service.return_value = mock_auth_instance
        mock_bot_service.return_value = mock_bot_instance
        mock_user_repo.return_value = mock_user_repo_instance
        mock_uuid_service.return_value = mock_uuid_instance
        mock_conv_repo.return_value = mock_conv_repo_instance
        mock_message_service.return_value = mock_message_instance
        
        # Test request
        response = client.post(
            "/api/v1/ai-content/generate",
            headers={"Authorization": f"Bearer {valid_token}"},
            json={
                "query": "What is AI?",
                "conversation_uuid": conversation_uuid
            }
        )
        
        # Assertions
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["conversation_uuid"] == conversation_uuid
        
        # Verify service calls
        mock_uuid_instance.decode_uuid.assert_called_once_with(conversation_uuid)
        mock_conv_repo_instance.get_conversation_by_uuid.assert_called_once_with(decoded_uuid)

    @patch('app.routes.v1.ai_content.AuthService')
    @patch('app.routes.v1.ai_content.BotUserService')
    @patch('app.routes.v1.ai_content.UserRepository')
    @patch('app.routes.v1.ai_content.UUIDService')
    async def test_generate_content_invalid_conversation_uuid(
        self, 
        mock_uuid_service, 
        mock_user_repo, 
        mock_bot_service, 
        mock_auth_service,
        mock_db,
        mock_user,
        mock_bot_user,
        valid_token
    ):
        """Test content generation with invalid conversation UUID"""
        
        conversation_uuid = "invalid-uuid"
        
        # Setup mocks
        mock_auth_instance = Mock()
        mock_auth_instance.get_current_user.return_value = mock_user
        
        mock_bot_instance = Mock()
        mock_bot_instance.get_bot_user.return_value = mock_bot_user.to_dict()
        
        mock_user_repo_instance = Mock()
        mock_user_repo_instance.get_user_by_email.return_value = mock_bot_user
        
        mock_uuid_instance = Mock()
        mock_uuid_instance.decode_uuid.side_effect = ValueError("Invalid UUID")
        
        mock_auth_service.return_value = mock_auth_instance
        mock_bot_service.return_value = mock_bot_instance
        mock_user_repo.return_value = mock_user_repo_instance
        mock_uuid_service.return_value = mock_uuid_instance
        
        # Test request
        response = client.post(
            "/api/v1/ai-content/generate",
            headers={"Authorization": f"Bearer {valid_token}"},
            json={
                "query": "What is AI?",
                "conversation_uuid": conversation_uuid
            }
        )
        
        # Assertions
        assert response.status_code == 400
        data = response.json()
        assert data["error"]["type"] == ERROR_INVALID_CONVERSATION_UUID

    @patch('app.routes.v1.ai_content.AuthService')
    @patch('app.routes.v1.ai_content.BotUserService')
    @patch('app.routes.v1.ai_content.ConversationService')
    @patch('app.routes.v1.ai_content.MessageService')
    @patch('app.routes.v1.ai_content.AIRoutingService')
    @patch('app.routes.v1.ai_content.UserRepository')
    async def test_generate_content_message_creation_failed(
        self, 
        mock_user_repo, 
        mock_ai_service, 
        mock_message_service, 
        mock_conversation_service, 
        mock_bot_service, 
        mock_auth_service,
        mock_db,
        mock_user,
        mock_bot_user,
        mock_conversation,
        valid_token
    ):
        """Test content generation when message creation fails"""
        
        # Setup mocks
        mock_auth_instance = Mock()
        mock_auth_instance.get_current_user.return_value = mock_user
        
        mock_bot_instance = Mock()
        mock_bot_instance.get_bot_user.return_value = mock_bot_user.to_dict()
        
        mock_user_repo_instance = Mock()
        mock_user_repo_instance.get_user_by_email.return_value = mock_bot_user
        
        mock_conversation_instance = Mock()
        mock_conversation_instance.create_conversation.return_value = {
            "success": True,
            "data": mock_conversation.to_dict()
        }
        
        mock_message_instance = Mock()
        mock_message_instance.create_message.return_value = {
            "success": False,
            "error": "Failed to create message"
        }
        
        mock_auth_service.return_value = mock_auth_instance
        mock_bot_service.return_value = mock_bot_instance
        mock_user_repo.return_value = mock_user_repo_instance
        mock_conversation_service.return_value = mock_conversation_instance
        mock_message_service.return_value = mock_message_instance
        
        # Test request
        response = client.post(
            "/api/v1/ai-content/generate",
            headers={"Authorization": f"Bearer {valid_token}"},
            json={"query": "What is AI?"}
        )
        
        # Assertions
        assert response.status_code == 500
        data = response.json()
        assert data["error"]["type"] == ERROR_MESSAGE_CREATION_FAILED

class TestBotUserService:
    """Test cases for BotUserService"""
    
    @pytest.fixture
    def mock_db(self):
        """Mock database session"""
        return Mock(spec=Session)
    
    @pytest.fixture
    def mock_user_repo(self):
        """Mock user repository"""
        return Mock()
    
    def test_create_bot_user_if_not_exists_success(self, mock_db, mock_user_repo):
        """Test successful bot user creation when it doesn't exist"""
        
        # Setup mock
        mock_user_repo.get_user_by_email.return_value = None
        mock_user_repo.get_password_hash.return_value = "hashed_password"
        
        bot_user_data = {
            "email": "bot@midora.ai",
            "username": "midora_bot",
            "first_name": "Midora",
            "last_name": "Bot",
            "hashed_password": "hashed_password",
            "is_active": True,
            "is_verified": True,
            "user_type": USER_TYPE_BOT
        }
        
        mock_bot_user = Mock()
        mock_bot_user.to_dict.return_value = {"id": 1, "email": "bot@midora.ai"}
        mock_user_repo.create_user_with_data.return_value = mock_bot_user
        
        # Create service instance
        with patch('app.services.bot_user_service.UserRepository', return_value=mock_user_repo):
            bot_service = BotUserService(mock_db)
            result = bot_service.create_bot_user_if_not_exists()
        
        # Assertions
        assert result["success"] is True
        assert result["message"] == "Bot user created successfully"
        mock_user_repo.create_user_with_data.assert_called_once()
        mock_db.commit.assert_called_once()

    def test_create_bot_user_if_not_exists_already_exists(self, mock_db, mock_user_repo):
        """Test bot user creation when it already exists"""
        
        # Setup mock
        existing_bot_user = Mock()
        existing_bot_user.to_dict.return_value = {"id": 1, "email": "bot@midora.ai"}
        mock_user_repo.get_user_by_email.return_value = existing_bot_user
        
        # Create service instance
        with patch('app.services.bot_user_service.UserRepository', return_value=mock_user_repo):
            bot_service = BotUserService(mock_db)
            result = bot_service.create_bot_user_if_not_exists()
        
        # Assertions
        assert result["success"] is True
        assert result["message"] == "Bot user already exists"
        mock_user_repo.create_user_with_data.assert_not_called()

    def test_create_bot_user_if_not_exists_failure(self, mock_db, mock_user_repo):
        """Test bot user creation failure"""
        
        # Setup mock to raise exception
        mock_user_repo.get_user_by_email.side_effect = Exception("Database error")
        
        # Create service instance
        with patch('app.services.bot_user_service.UserRepository', return_value=mock_user_repo):
            bot_service = BotUserService(mock_db)
            result = bot_service.create_bot_user_if_not_exists()
        
        # Assertions
        assert result["success"] is False
        assert "error" in result
        mock_db.rollback.assert_called_once()

    def test_get_bot_user_success(self, mock_db, mock_user_repo):
        """Test successful bot user retrieval"""
        
        # Setup mock
        bot_user = Mock()
        bot_user.to_dict.return_value = {"id": 1, "email": "bot@midora.ai"}
        mock_user_repo.get_user_by_email.return_value = bot_user
        
        # Create service instance
        with patch('app.services.bot_user_service.UserRepository', return_value=mock_user_repo):
            bot_service = BotUserService(mock_db)
            result = bot_service.get_bot_user()
        
        # Assertions
        assert result is not None
        assert result["id"] == 1
        assert result["email"] == "bot@midora.ai"

    def test_get_bot_user_not_found(self, mock_db, mock_user_repo):
        """Test bot user retrieval when not found"""
        
        # Setup mock
        mock_user_repo.get_user_by_email.return_value = None
        
        # Create service instance
        with patch('app.services.bot_user_service.UserRepository', return_value=mock_user_repo):
            bot_service = BotUserService(mock_db)
            result = bot_service.get_bot_user()
        
        # Assertions
        assert result is None 