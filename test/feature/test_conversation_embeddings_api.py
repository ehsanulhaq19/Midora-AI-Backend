"""
Feature tests for Conversation Embeddings API
"""

import pytest
import json
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch, AsyncMock
from app.main import app
from app.core.database import get_db
from app.services.auth_service import AuthService


class TestConversationEmbeddingsAPI:
    """Test cases for Conversation Embeddings API endpoints"""
    
    @pytest.fixture
    def client(self):
        """Test client"""
        return TestClient(app)
    
    @pytest.fixture
    def mock_db(self):
        """Mock database session"""
        return Mock()
    
    @pytest.fixture
    def mock_auth_service(self):
        """Mock auth service"""
        with patch('app.routes.v1.conversation_embeddings.AuthService') as mock_auth_class:
            mock_auth = Mock()
            mock_auth.get_current_user.return_value = {
                "id": 1,
                "email": "test@example.com",
                "is_verified": True
            }
            mock_auth_class.return_value = mock_auth
            yield mock_auth
    
    @pytest.fixture
    def mock_conversation_service(self):
        """Mock conversation service"""
        with patch('app.routes.v1.conversation_embeddings.ConversationService') as mock_conv_class:
            mock_conv = Mock()
            mock_conv.get_conversation_by_uuid.return_value = {
                "success": True,
                "data": {"id": 1, "name": "Test Conversation"}
            }
            mock_conv.check_user_access_to_conversation.return_value = True
            mock_conv_class.return_value = mock_conv
            yield mock_conv
    
    @pytest.fixture
    def mock_embedding_service(self):
        """Mock conversation embedding service"""
        with patch('app.routes.v1.conversation_embeddings.ConversationEmbeddingService') as mock_emb_class:
            mock_emb = Mock()
            mock_emb.get_conversation_embeddings.return_value = []
            mock_emb.get_embeddings_statistics.return_value = {
                "total_embeddings": 0,
                "user_message_embeddings": 0,
                "ai_response_embeddings": 0,
                "conversation_id": 1
            }
            mock_emb.search_conversation_context = AsyncMock(return_value=[])
            mock_emb.get_embedding_by_uuid.return_value = None
            mock_emb.delete_message_embeddings = AsyncMock(return_value=True)
            mock_emb.rebuild_conversation_embeddings = AsyncMock(return_value=True)
            mock_emb_class.return_value = mock_emb
            yield mock_emb
    
    @pytest.fixture
    def valid_token(self):
        """Valid JWT token for testing"""
        return "valid-jwt-token"
    
    def test_get_conversation_embeddings_success(self, client, mock_auth_service, mock_conversation_service, mock_embedding_service):
        """Test successful retrieval of conversation embeddings"""
        # Arrange
        conversation_uuid = "encoded-conversation-uuid"
        headers = {"Authorization": f"Bearer {self.valid_token}"}
        
        # Act
        response = client.get(
            f"/api/v1/embeddings/conversations/{conversation_uuid}/embeddings",
            headers=headers
        )
        
        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "data" in data
        mock_auth_service.get_current_user.assert_called_once()
        mock_conversation_service.get_conversation_by_uuid.assert_called_once()
        mock_embedding_service.get_conversation_embeddings.assert_called_once()
    
    def test_get_conversation_embeddings_with_content_type(self, client, mock_auth_service, mock_conversation_service, mock_embedding_service):
        """Test retrieval of conversation embeddings with content type filter"""
        # Arrange
        conversation_uuid = "encoded-conversation-uuid"
        headers = {"Authorization": f"Bearer {self.valid_token}"}
        
        # Act
        response = client.get(
            f"/api/v1/embeddings/conversations/{conversation_uuid}/embeddings?content_type=user_message",
            headers=headers
        )
        
        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        mock_embedding_service.get_conversation_embeddings.assert_called_once_with(
            conversation_id=1,
            content_type="user_message"
        )
    
    def test_get_conversation_embeddings_unauthorized(self, client):
        """Test retrieval of conversation embeddings without authentication"""
        # Arrange
        conversation_uuid = "encoded-conversation-uuid"
        
        # Act
        response = client.get(f"/api/v1/embeddings/conversations/{conversation_uuid}/embeddings")
        
        # Assert
        assert response.status_code == 403  # Unauthorized
    
    def test_get_conversation_embeddings_invalid_token(self, client):
        """Test retrieval of conversation embeddings with invalid token"""
        # Arrange
        conversation_uuid = "encoded-conversation-uuid"
        headers = {"Authorization": "Bearer invalid-token"}
        
        with patch('app.routes.v1.conversation_embeddings.AuthService') as mock_auth_class:
            mock_auth = Mock()
            mock_auth.get_current_user.return_value = None
            mock_auth_class.return_value = mock_auth
        
        # Act
        response = client.get(
            f"/api/v1/embeddings/conversations/{conversation_uuid}/embeddings",
            headers=headers
        )
        
        # Assert
        assert response.status_code == 401
        data = response.json()
        assert data["success"] is False
        assert data["error_type"] == "INVALID_TOKEN"
    
    def test_get_conversation_embeddings_conversation_not_found(self, client, mock_auth_service):
        """Test retrieval of conversation embeddings when conversation not found"""
        # Arrange
        conversation_uuid = "non-existent-conversation-uuid"
        headers = {"Authorization": f"Bearer {self.valid_token}"}
        
        with patch('app.routes.v1.conversation_embeddings.ConversationService') as mock_conv_class:
            mock_conv = Mock()
            mock_conv.get_conversation_by_uuid.return_value = {"success": False}
            mock_conv_class.return_value = mock_conv
        
        # Act
        response = client.get(
            f"/api/v1/embeddings/conversations/{conversation_uuid}/embeddings",
            headers=headers
        )
        
        # Assert
        assert response.status_code == 404
        data = response.json()
        assert data["success"] is False
        assert data["error_type"] == "CONVERSATION_NOT_FOUND"
    
    def test_get_conversation_embeddings_access_denied(self, client, mock_auth_service):
        """Test retrieval of conversation embeddings when access is denied"""
        # Arrange
        conversation_uuid = "encoded-conversation-uuid"
        headers = {"Authorization": f"Bearer {self.valid_token}"}
        
        with patch('app.routes.v1.conversation_embeddings.ConversationService') as mock_conv_class:
            mock_conv = Mock()
            mock_conv.get_conversation_by_uuid.return_value = {
                "success": True,
                "data": {"id": 1}
            }
            mock_conv.check_user_access_to_conversation.return_value = False
            mock_conv_class.return_value = mock_conv
        
        # Act
        response = client.get(
            f"/api/v1/embeddings/conversations/{conversation_uuid}/embeddings",
            headers=headers
        )
        
        # Assert
        assert response.status_code == 403
        data = response.json()
        assert data["success"] is False
        assert data["error_type"] == "CONVERSATION_ACCESS_DENIED"
    
    def test_get_embedding_statistics_success(self, client, mock_auth_service, mock_conversation_service, mock_embedding_service):
        """Test successful retrieval of embedding statistics"""
        # Arrange
        conversation_uuid = "encoded-conversation-uuid"
        headers = {"Authorization": f"Bearer {self.valid_token}"}
        
        # Act
        response = client.get(
            f"/api/v1/embeddings/conversations/{conversation_uuid}/embeddings/statistics",
            headers=headers
        )
        
        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "data" in data
        mock_embedding_service.get_embeddings_statistics.assert_called_once_with(1)
    
    @pytest.mark.asyncio
    async def test_search_conversation_context_success(self, client, mock_auth_service, mock_conversation_service, mock_embedding_service):
        """Test successful conversation context search"""
        # Arrange
        conversation_uuid = "encoded-conversation-uuid"
        headers = {"Authorization": f"Bearer {self.valid_token}"}
        search_request = {
            "query": "test query",
            "top_k": 5
        }
        
        # Act
        response = client.post(
            f"/api/v1/embeddings/conversations/{conversation_uuid}/embeddings/search",
            headers=headers,
            json=search_request
        )
        
        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "data" in data
        mock_embedding_service.search_conversation_context.assert_called_once_with(
            conversation_id=1,
            query="test query",
            top_k=5
        )
    
    def test_get_embedding_by_uuid_success(self, client, mock_auth_service, mock_conversation_service, mock_embedding_service):
        """Test successful retrieval of embedding by UUID"""
        # Arrange
        embedding_uuid = "encoded-embedding-uuid"
        headers = {"Authorization": f"Bearer {self.valid_token}"}
        
        # Mock embedding data
        mock_embedding = Mock()
        mock_embedding.to_dict.return_value = {
            "id": 1,
            "uuid": "decoded-uuid",
            "content": "Test content",
            "content_type": "user_message",
            "message_id": 1,
            "conversation_id": 1,
            "embedding_model": "text-embedding-3-small",
            "metadata": '{"test": "metadata"}',
            "created_at": "2025-01-27T12:00:00Z",
            "updated_at": None
        }
        mock_embedding.conversation_id = 1
        mock_embedding_service.get_embedding_by_uuid.return_value = mock_embedding
        
        # Act
        response = client.get(
            f"/api/v1/embeddings/embeddings/{embedding_uuid}",
            headers=headers
        )
        
        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "data" in data
        mock_embedding_service.get_embedding_by_uuid.assert_called_once_with(embedding_uuid)
    
    def test_get_embedding_by_uuid_not_found(self, client, mock_auth_service, mock_conversation_service, mock_embedding_service):
        """Test retrieval of embedding by UUID when embedding not found"""
        # Arrange
        embedding_uuid = "non-existent-embedding-uuid"
        headers = {"Authorization": f"Bearer {self.valid_token}"}
        
        # Act
        response = client.get(
            f"/api/v1/embeddings/embeddings/{embedding_uuid}",
            headers=headers
        )
        
        # Assert
        assert response.status_code == 404
        data = response.json()
        assert data["success"] is False
        assert data["error_type"] == "EMBEDDING_NOT_FOUND"
    
    @pytest.mark.asyncio
    async def test_delete_embedding_success(self, client, mock_auth_service, mock_conversation_service, mock_embedding_service):
        """Test successful embedding deletion"""
        # Arrange
        embedding_uuid = "encoded-embedding-uuid"
        headers = {"Authorization": f"Bearer {self.valid_token}"}
        
        # Mock embedding data
        mock_embedding = Mock()
        mock_embedding.conversation_id = 1
        mock_embedding.message_id = 1
        mock_embedding_service.get_embedding_by_uuid.return_value = mock_embedding
        
        # Act
        response = client.delete(
            f"/api/v1/embeddings/embeddings/{embedding_uuid}",
            headers=headers
        )
        
        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["message"] == "Embedding deleted successfully"
        mock_embedding_service.delete_message_embeddings.assert_called_once_with(1)
    
    @pytest.mark.asyncio
    async def test_rebuild_conversation_embeddings_success(self, client, mock_auth_service, mock_conversation_service, mock_embedding_service):
        """Test successful conversation embeddings rebuild"""
        # Arrange
        conversation_uuid = "encoded-conversation-uuid"
        headers = {"Authorization": f"Bearer {self.valid_token}"}
        
        # Act
        response = client.post(
            f"/api/v1/embeddings/conversations/{conversation_uuid}/embeddings/rebuild",
            headers=headers
        )
        
        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["message"] == "Embeddings rebuilt successfully"
        mock_embedding_service.rebuild_conversation_embeddings.assert_called_once_with(1)
    
    @pytest.mark.asyncio
    async def test_rebuild_conversation_embeddings_failure(self, client, mock_auth_service, mock_conversation_service, mock_embedding_service):
        """Test conversation embeddings rebuild failure"""
        # Arrange
        conversation_uuid = "encoded-conversation-uuid"
        headers = {"Authorization": f"Bearer {self.valid_token}"}
        mock_embedding_service.rebuild_conversation_embeddings.return_value = False
        
        # Act
        response = client.post(
            f"/api/v1/embeddings/conversations/{conversation_uuid}/embeddings/rebuild",
            headers=headers
        )
        
        # Assert
        assert response.status_code == 500
        data = response.json()
        assert data["success"] is False
        assert data["error_type"] == "EMBEDDING_CREATION_FAILED"
