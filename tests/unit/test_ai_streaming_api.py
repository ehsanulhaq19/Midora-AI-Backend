"""
Unit tests for AI Streaming API
"""

import pytest
import json
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock, AsyncMock
from app.main import app
from app.constants.model_constants import ALL_MODELS

client = TestClient(app)

@pytest.fixture
def mock_auth():
    """Mock authentication for tests"""
    with patch('app.services.auth_service.AuthService.get_current_user') as mock_auth:
        mock_auth.return_value = {
            "id": 1,
            "email": "test@example.com",
            "first_name": "Test",
            "last_name": "User"
        }
        yield mock_auth

@pytest.fixture
def mock_db():
    """Mock database session"""
    with patch('app.core.database.get_db') as mock_db:
        mock_session = MagicMock()
        mock_db.return_value = mock_session
        yield mock_session

@pytest.fixture
def mock_bot_user():
    """Mock bot user"""
    with patch('app.services.bot_user_service.BotUserService.get_bot_user') as mock_bot:
        mock_bot.return_value = {"id": 0, "email": "bot@midora.ai"}
        yield mock_bot

@pytest.fixture
def mock_user_repo():
    """Mock user repository"""
    with patch('app.repositories.user_repository.UserRepository.get_user_by_email') as mock_repo:
        mock_repo.return_value = MagicMock(id=0, email="bot@midora.ai")
        yield mock_repo

class TestAIStreamingAPI:
    """Test cases for AI Streaming API endpoints"""

    def test_generate_content_stream_success(self, mock_auth, mock_db, mock_bot_user, mock_user_repo):
        """Test successful streaming content generation"""
        # Mock conversation and message services
        with patch('app.services.conversation_service.ConversationService.create_conversation') as mock_conv:
            with patch('app.services.message_service.MessageService.create_message') as mock_msg:
                with patch('app.services.ai_routing_service.AIRoutingService.generate_content_stream') as mock_ai:
                    
                    # Setup mocks
                    mock_conv.return_value = {
                        "success": True,
                        "data": {"uuid": "test-conv-uuid"}
                    }
                    
                    mock_msg.return_value = {
                        "success": True,
                        "data": {"id": "test-msg-id"}
                    }
                    
                    # Mock streaming response
                    async def mock_stream():
                        yield "Hello"
                        yield " world"
                        yield "!"
                    
                    mock_ai.return_value = {
                        "stream": mock_stream(),
                        "model_used": "GPT-4o",
                        "query_category": "general",
                        "selected_provider": "OpenAI",
                        "selected_model": "GPT-4o"
                    }
                    
                    # Make request
                    response = client.post(
                        "/api/v1/ai/generate-stream",
                        headers={"Authorization": "Bearer test-token"},
                        json={
                            "query": "Hello world",
                            "stream": True
                        }
                    )
                    
                    assert response.status_code == 200
                    assert response.headers["content-type"] == "text/plain; charset=utf-8"
                    
                    # Check that response contains streaming data
                    content = response.text
                    assert "data:" in content
                    assert "metadata" in content
                    assert "content" in content
                    assert "completion" in content

    def test_generate_content_stream_with_existing_conversation(self, mock_auth, mock_db, mock_bot_user, mock_user_repo):
        """Test streaming with existing conversation"""
        with patch('app.services.message_service.MessageService.create_message') as mock_msg:
            with patch('app.services.ai_routing_service.AIRoutingService.generate_content_stream') as mock_ai:
                
                # Setup mocks
                mock_msg.return_value = {
                    "success": True,
                    "data": {"id": "test-msg-id"}
                }
                
                # Mock streaming response
                async def mock_stream():
                    yield "Response"
                
                mock_ai.return_value = {
                    "stream": mock_stream(),
                    "model_used": "GPT-4o",
                    "query_category": "general",
                    "selected_provider": "OpenAI",
                    "selected_model": "GPT-4o"
                }
                
                # Make request with existing conversation
                response = client.post(
                    "/api/v1/ai/generate-stream",
                    headers={"Authorization": "Bearer test-token"},
                    json={
                        "query": "Test message",
                        "conversation_uuid": "existing-conv-uuid",
                        "stream": True
                    }
                )
                
                assert response.status_code == 200
                content = response.text
                assert "data:" in content

    def test_generate_content_stream_unauthorized(self, mock_db):
        """Test unauthorized access to streaming endpoint"""
        with patch('app.services.auth_service.AuthService.get_current_user') as mock_auth:
            mock_auth.return_value = None
            
            response = client.post(
                "/api/v1/ai/generate-stream",
                headers={"Authorization": "Bearer invalid-token"},
                json={
                    "query": "Test message",
                    "stream": True
                }
            )
            
            assert response.status_code == 401

    def test_generate_content_stream_no_token(self, mock_db):
        """Test request without authorization token"""
        response = client.post(
            "/api/v1/ai/generate-stream",
            json={
                "query": "Test message",
                "stream": True
            }
        )
        
        assert response.status_code == 403

    def test_generate_content_stream_empty_query(self, mock_auth, mock_db):
        """Test streaming with empty query"""
        response = client.post(
            "/api/v1/ai/generate-stream",
            headers={"Authorization": "Bearer test-token"},
            json={
                "query": "",
                "stream": True
            }
        )
        
        # Should still return 200 but with error in stream
        assert response.status_code == 200
        content = response.text
        assert "error" in content

    def test_generate_content_stream_ai_error(self, mock_auth, mock_db, mock_bot_user, mock_user_repo):
        """Test streaming when AI service returns error"""
        with patch('app.services.conversation_service.ConversationService.create_conversation') as mock_conv:
            with patch('app.services.message_service.MessageService.create_message') as mock_msg:
                with patch('app.services.ai_routing_service.AIRoutingService.generate_content_stream') as mock_ai:
                    
                    # Setup mocks
                    mock_conv.return_value = {
                        "success": True,
                        "data": {"uuid": "test-conv-uuid"}
                    }
                    
                    mock_msg.return_value = {
                        "success": True,
                        "data": {"id": "test-msg-id"}
                    }
                    
                    # Mock AI service error
                    mock_ai.return_value = {
                        "error": "AI service error",
                        "stream": None
                    }
                    
                    response = client.post(
                        "/api/v1/ai/generate-stream",
                        headers={"Authorization": "Bearer test-token"},
                        json={
                            "query": "Test message",
                            "stream": True
                        }
                    )
                    
                    assert response.status_code == 200
                    content = response.text
                    assert "error" in content
                    assert "AI service error" in content

    def test_generate_content_stream_unethical_content(self, mock_auth, mock_db, mock_bot_user, mock_user_repo):
        """Test streaming when content is flagged as unethical"""
        with patch('app.services.conversation_service.ConversationService.create_conversation') as mock_conv:
            with patch('app.services.message_service.MessageService.create_message') as mock_msg:
                with patch('app.services.ai_routing_service.AIRoutingService.generate_content_stream') as mock_ai:
                    
                    # Setup mocks
                    mock_conv.return_value = {
                        "success": True,
                        "data": {"uuid": "test-conv-uuid"}
                    }
                    
                    mock_msg.return_value = {
                        "success": True,
                        "data": {"id": "test-msg-id"}
                    }
                    
                    # Mock unethical content response
                    mock_ai.return_value = {
                        "is_unethical": True,
                        "stream": None
                    }
                    
                    response = client.post(
                        "/api/v1/ai/generate-stream",
                        headers={"Authorization": "Bearer test-token"},
                        json={
                            "query": "Unethical request",
                            "stream": True
                        }
                    )
                    
                    assert response.status_code == 200
                    content = response.text
                    assert "unethical" in content

    def test_generate_content_stream_conversation_creation_failure(self, mock_auth, mock_db, mock_bot_user, mock_user_repo):
        """Test streaming when conversation creation fails"""
        with patch('app.services.conversation_service.ConversationService.create_conversation') as mock_conv:
            
            # Mock conversation creation failure
            mock_conv.return_value = {
                "success": False,
                "error": "Failed to create conversation"
            }
            
            response = client.post(
                "/api/v1/ai/generate-stream",
                headers={"Authorization": "Bearer test-token"},
                json={
                    "query": "Test message",
                    "stream": True
                }
            )
            
            assert response.status_code == 400

    def test_generate_content_stream_message_creation_failure(self, mock_auth, mock_db, mock_bot_user, mock_user_repo):
        """Test streaming when message creation fails"""
        with patch('app.services.conversation_service.ConversationService.create_conversation') as mock_conv:
            with patch('app.services.message_service.MessageService.create_message') as mock_msg:
                
                # Setup mocks
                mock_conv.return_value = {
                    "success": True,
                    "data": {"uuid": "test-conv-uuid"}
                }
                
                # Mock message creation failure
                mock_msg.return_value = {
                    "success": False,
                    "error": "Failed to create message"
                }
                
                response = client.post(
                    "/api/v1/ai/generate-stream",
                    headers={"Authorization": "Bearer test-token"},
                    json={
                        "query": "Test message",
                        "stream": True
                    }
                )
                
                assert response.status_code == 400

    def test_streaming_response_format(self, mock_auth, mock_db, mock_bot_user, mock_user_repo):
        """Test that streaming response has correct format"""
        with patch('app.services.conversation_service.ConversationService.create_conversation') as mock_conv:
            with patch('app.services.message_service.MessageService.create_message') as mock_msg:
                with patch('app.services.ai_routing_service.AIRoutingService.generate_content_stream') as mock_ai:
                    
                    # Setup mocks
                    mock_conv.return_value = {
                        "success": True,
                        "data": {"uuid": "test-conv-uuid"}
                    }
                    
                    mock_msg.return_value = {
                        "success": True,
                        "data": {"id": "test-msg-id"}
                    }
                    
                    # Mock streaming response
                    async def mock_stream():
                        yield "Hello"
                        yield " world"
                    
                    mock_ai.return_value = {
                        "stream": mock_stream(),
                        "model_used": "GPT-4o",
                        "query_category": "general",
                        "selected_provider": "OpenAI",
                        "selected_model": "GPT-4o"
                    }
                    
                    response = client.post(
                        "/api/v1/ai/generate-stream",
                        headers={"Authorization": "Bearer test-token"},
                        json={
                            "query": "Hello",
                            "stream": True
                        }
                    )
                    
                    assert response.status_code == 200
                    
                    # Parse streaming response
                    lines = response.text.strip().split('\n')
                    data_lines = [line for line in lines if line.startswith('data: ')]
                    
                    assert len(data_lines) > 0
                    
                    # Check first line is metadata
                    first_data = json.loads(data_lines[0][6:])  # Remove 'data: ' prefix
                    assert first_data["type"] == "metadata"
                    assert "conversation_uuid" in first_data
                    assert "message_id" in first_data
                    
                    # Check content lines
                    content_lines = [line for line in data_lines if 'content' in line]
                    assert len(content_lines) > 0
                    
                    # Check completion line
                    completion_lines = [line for line in data_lines if 'completion' in line]
                    assert len(completion_lines) > 0
