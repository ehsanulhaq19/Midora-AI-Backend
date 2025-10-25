"""
Unit tests for Conversation Embedding Service
"""

import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock
from sqlalchemy.orm import Session
from app.services.conversation_embedding_service import ConversationEmbeddingService
from app.models.conversation_embedding import ConversationEmbedding
from app.models.conversation import Conversation
from app.models.message import Message


class TestConversationEmbeddingService:
    """Test cases for ConversationEmbeddingService"""
    
    @pytest.fixture
    def mock_db(self):
        """Mock database session"""
        return Mock(spec=Session)
    
    @pytest.fixture
    def mock_repository(self):
        """Mock conversation embedding repository"""
        return Mock()
    
    @pytest.fixture
    def mock_vector_db_service(self):
        """Mock vector database service"""
        return Mock()
    
    @pytest.fixture
    def embedding_service(self, mock_db):
        """Conversation embedding service instance"""
        with patch('app.services.conversation_embedding_service.ConversationEmbeddingRepository') as mock_repo_class:
            with patch('app.services.conversation_embedding_service.vector_db_service') as mock_vector_service:
                mock_repo_class.return_value = Mock()
                mock_vector_service.generate_embedding = AsyncMock(return_value=[0.1, 0.2, 0.3])
                service = ConversationEmbeddingService(mock_db)
                service.repository = mock_repo_class.return_value
                return service
    
    @pytest.fixture
    def sample_embedding(self):
        """Sample conversation embedding"""
        embedding = Mock(spec=ConversationEmbedding)
        embedding.id = 1
        embedding.uuid = "test-uuid-123"
        embedding.content = "Test content"
        embedding.content_type = "user_message"
        embedding.message_id = 1
        embedding.conversation_id = 1
        embedding.embedding_model = "text-embedding-3-small"
        embedding.metadata = '{"test": "metadata"}'
        embedding.created_at = "2025-01-27T12:00:00Z"
        embedding.updated_at = None
        return embedding
    
    @pytest.fixture
    def sample_conversation(self):
        """Sample conversation"""
        conversation = Mock(spec=Conversation)
        conversation.id = 1
        conversation.uuid = "conversation-uuid-123"
        conversation.name = "Test Conversation"
        conversation.created_by = 1
        return conversation
    
    @pytest.fixture
    def sample_message(self):
        """Sample message"""
        message = Mock(spec=Message)
        message.id = 1
        message.uuid = "message-uuid-123"
        message.content = "Test message content"
        message.sender_id = 1
        message.conversation_id = 1
        return message

    @pytest.mark.asyncio
    async def test_create_message_embedding_success(self, embedding_service, sample_embedding):
        """Test successful message embedding creation"""
        # Arrange
        embedding_service.repository.create_embedding.return_value = sample_embedding
        
        with patch('app.services.conversation_embedding_service.ConversationRepository') as mock_conv_repo_class:
            with patch('app.services.conversation_embedding_service.MessageRepository') as mock_msg_repo_class:
                mock_conv_repo = Mock()
                mock_msg_repo = Mock()
                mock_conv_repo_class.return_value = mock_conv_repo
                mock_msg_repo_class.return_value = mock_msg_repo
                
                mock_conversation = Mock()
                mock_conversation.id = 1
                mock_conversation.uuid = "conversation-uuid-123"
                mock_conv_repo.get_conversation_by_uuid.return_value = mock_conversation
                
                mock_message = Mock()
                mock_message.id = 1
                mock_message.uuid = "message-uuid-123"
                mock_msg_repo.get_message_by_uuid.return_value = mock_message
                
                embedding_service.vector_db_service.ensure_conversation_collection = AsyncMock(return_value=True)
                embedding_service.vector_db_service.store_conversation_embedding = AsyncMock(return_value=True)
                
                # Act
                result = await embedding_service.create_message_embedding(
                    message_uuid="message-uuid-123",
                    conversation_uuid="conversation-uuid-123",
                    content="Test content",
                    content_type="user_message",
                    metadata={"test": "metadata"}
                )
                
                # Assert
                assert result is not None
                assert result.id == 1
                embedding_service.repository.create_embedding.assert_called_once()
                embedding_service.vector_db_service.store_conversation_embedding.assert_called_once()
                mock_conv_repo.get_conversation_by_uuid.assert_called_once_with("conversation-uuid-123")
                mock_msg_repo.get_message_by_uuid.assert_called_once_with("message-uuid-123")

    @pytest.mark.asyncio
    async def test_create_message_embedding_database_failure(self, embedding_service):
        """Test message embedding creation with database failure"""
        # Arrange
        embedding_service.repository.create_embedding.return_value = None
        
        with patch('app.services.conversation_embedding_service.ConversationRepository') as mock_conv_repo_class:
            with patch('app.services.conversation_embedding_service.MessageRepository') as mock_msg_repo_class:
                mock_conv_repo = Mock()
                mock_msg_repo = Mock()
                mock_conv_repo_class.return_value = mock_conv_repo
                mock_msg_repo_class.return_value = mock_msg_repo
                
                mock_conversation = Mock()
                mock_conversation.id = 1
                mock_conversation.uuid = "conversation-uuid-123"
                mock_conv_repo.get_conversation_by_uuid.return_value = mock_conversation
                
                mock_message = Mock()
                mock_message.id = 1
                mock_message.uuid = "message-uuid-123"
                mock_msg_repo.get_message_by_uuid.return_value = mock_message
        
        # Act
        result = await embedding_service.create_message_embedding(
            message_uuid="message-uuid-123",
            conversation_uuid="conversation-uuid-123",
            content="Test content",
            content_type="user_message"
        )
        
        # Assert
        assert result is None

    @pytest.mark.asyncio
    async def test_create_message_embedding_conversation_not_found(self, embedding_service):
        """Test message embedding creation with conversation not found"""
        # Arrange
        with patch('app.services.conversation_embedding_service.ConversationRepository') as mock_conv_repo_class:
            with patch('app.services.conversation_embedding_service.MessageRepository') as mock_msg_repo_class:
                mock_conv_repo = Mock()
                mock_msg_repo = Mock()
                mock_conv_repo_class.return_value = mock_conv_repo
                mock_msg_repo_class.return_value = mock_msg_repo
                
                # Conversation not found
                mock_conv_repo.get_conversation_by_uuid.return_value = None
                
                mock_message = Mock()
                mock_message.id = 1
                mock_message.uuid = "message-uuid-123"
                mock_msg_repo.get_message_by_uuid.return_value = mock_message
        
        # Act
        result = await embedding_service.create_message_embedding(
            message_uuid="message-uuid-123",
            conversation_uuid="conversation-uuid-123",
            content="Test content",
            content_type="user_message"
        )
        
        # Assert
        assert result is None

    @pytest.mark.asyncio
    async def test_create_message_embedding_message_not_found(self, embedding_service):
        """Test message embedding creation with message not found"""
        # Arrange
        with patch('app.services.conversation_embedding_service.ConversationRepository') as mock_conv_repo_class:
            with patch('app.services.conversation_embedding_service.MessageRepository') as mock_msg_repo_class:
                mock_conv_repo = Mock()
                mock_msg_repo = Mock()
                mock_conv_repo_class.return_value = mock_conv_repo
                mock_msg_repo_class.return_value = mock_msg_repo
                
                mock_conversation = Mock()
                mock_conversation.id = 1
                mock_conversation.uuid = "conversation-uuid-123"
                mock_conv_repo.get_conversation_by_uuid.return_value = mock_conversation
                
                # Message not found
                mock_msg_repo.get_message_by_uuid.return_value = None
        
        # Act
        result = await embedding_service.create_message_embedding(
            message_uuid="message-uuid-123",
            conversation_uuid="conversation-uuid-123",
            content="Test content",
            content_type="user_message"
        )
        
        # Assert
        assert result is None

    @pytest.mark.asyncio
    async def test_search_conversation_context_success(self, embedding_service):
        """Test successful conversation context search"""
        # Arrange
        with patch('app.services.conversation_embedding_service.ConversationRepository') as mock_conv_repo_class:
            mock_conv_repo = Mock()
            mock_conv_repo_class.return_value = mock_conv_repo
            
            mock_conversation = Mock()
            mock_conversation.id = 1
            mock_conversation.uuid = "conversation-uuid-123"
            mock_conv_repo.get_conversation_by_uuid.return_value = mock_conversation
        
        mock_contexts = [
            {
                "id": "embedding-1",
                "distance": 0.8,
                "content": "Relevant context 1",
                "content_type": "user_message",
                "message_id": 1,
                "conversation_id": 1,
                "created_at": "2025-01-27T12:00:00Z",
                "metadata": {"test": "metadata"}
            }
        ]
        
        embedding_service.vector_db_service.search_conversation_context = AsyncMock(return_value=mock_contexts)
        embedding_service.repository.get_embedding_by_id.return_value = Mock()
        embedding_service._keyword_search_context = AsyncMock(return_value=[])
        
        # Act
        result = await embedding_service.search_conversation_context(
            conversation_uuid="conversation-uuid-123",
            query="test query",
            top_k=5
        )
        
        # Assert
        assert len(result) == 1
        assert result[0]["content"] == "Relevant context 1"
        embedding_service.vector_db_service.search_conversation_context.assert_called_once_with(
            conversation_uuid="conversation-uuid-123",
            query="test query",
            top_k=5
        )

    @pytest.mark.asyncio
    async def test_search_conversation_context_conversation_not_found(self, embedding_service):
        """Test conversation context search with conversation not found"""
        # Arrange
        with patch('app.services.conversation_embedding_service.ConversationRepository') as mock_conv_repo_class:
            mock_conv_repo = Mock()
            mock_conv_repo_class.return_value = mock_conv_repo
            
            # Conversation not found
            mock_conv_repo.get_conversation_by_uuid.return_value = None
        
        # Act
        result = await embedding_service.search_conversation_context(
            conversation_uuid="non-existent-uuid",
            query="test query"
        )
        
        # Assert
        assert result == []

    def test_get_conversation_embeddings_with_content_type(self, embedding_service):
        """Test getting conversation embeddings with content type filter"""
        # Arrange
        mock_embeddings = [Mock(), Mock()]
        embedding_service.repository.get_embeddings_by_content_type.return_value = mock_embeddings
        
        # Act
        result = embedding_service.get_conversation_embeddings(
            conversation_id=1,
            content_type="user_message"
        )
        
        # Assert
        assert result == mock_embeddings
        embedding_service.repository.get_embeddings_by_content_type.assert_called_once_with(1, "user_message")

    def test_get_conversation_embeddings_without_content_type(self, embedding_service):
        """Test getting conversation embeddings without content type filter"""
        # Arrange
        mock_embeddings = [Mock(), Mock(), Mock()]
        embedding_service.repository.get_embeddings_by_conversation_id.return_value = mock_embeddings
        
        # Act
        result = embedding_service.get_conversation_embeddings(conversation_id=1)
        
        # Assert
        assert result == mock_embeddings
        embedding_service.repository.get_embeddings_by_conversation_id.assert_called_once_with(1)

    def test_get_message_embeddings(self, embedding_service):
        """Test getting message embeddings"""
        # Arrange
        mock_embeddings = [Mock()]
        embedding_service.repository.get_embeddings_by_message_id.return_value = mock_embeddings
        
        # Act
        result = embedding_service.get_message_embeddings(message_id=1)
        
        # Assert
        assert result == mock_embeddings
        embedding_service.repository.get_embeddings_by_message_id.assert_called_once_with(1)

    @pytest.mark.asyncio
    async def test_delete_message_embeddings_success(self, embedding_service):
        """Test successful message embeddings deletion"""
        # Arrange
        mock_embedding = Mock()
        mock_embedding.message_id = 1
        embedding_service.repository.get_embeddings_by_message_id.return_value = [mock_embedding]
        
        embedding_service.message_service = Mock()
        embedding_service.message_service.get_message_by_uuid.return_value = {
            "success": True,
            "data": {"id": 1, "uuid": "message-uuid-123", "conversation_id": 1}
        }
        
        with patch('app.services.conversation_embedding_service.ConversationRepository') as mock_conv_repo_class:
            with patch('app.services.conversation_embedding_service.MessageRepository') as mock_msg_repo_class:
                mock_conv_repo = Mock()
                mock_msg_repo = Mock()
                mock_conv_repo_class.return_value = mock_conv_repo
                mock_msg_repo_class.return_value = mock_msg_repo
                
                mock_conversation = Mock()
                mock_conversation.uuid = "conversation-uuid-123"
                mock_conv_repo.get_conversation_by_id.return_value = mock_conversation
                
                mock_message = Mock()
                mock_message.uuid = "message-uuid-123"
                mock_msg_repo.get_message_by_id.return_value = mock_message
                
                embedding_service.vector_db_service.delete_conversation_embeddings = AsyncMock(return_value=True)
                embedding_service.repository.delete_embeddings_by_message_id.return_value = True
        
        # Act
        result = await embedding_service.delete_message_embeddings(message_id=1)
        
        # Assert
        assert result is True
        embedding_service.repository.delete_embeddings_by_message_id.assert_called_once_with(1)

    @pytest.mark.asyncio
    async def test_delete_message_embeddings_no_embeddings(self, embedding_service):
        """Test message embeddings deletion with no embeddings found"""
        # Arrange
        embedding_service.repository.get_embeddings_by_message_id.return_value = []
        
        # Act
        result = await embedding_service.delete_message_embeddings(message_id=1)
        
        # Assert
        assert result is True  # Should return True when no embeddings to delete

    def test_get_embedding_by_uuid(self, embedding_service, sample_embedding):
        """Test getting embedding by UUID"""
        # Arrange
        embedding_service.repository.get_embedding_by_uuid.return_value = sample_embedding
        
        # Act
        result = embedding_service.get_embedding_by_uuid("encoded-uuid-123")
        
        # Assert
        assert result == sample_embedding
        embedding_service.repository.get_embedding_by_uuid.assert_called_once_with("encoded-uuid-123")

    def test_get_embeddings_statistics(self, embedding_service):
        """Test getting embeddings statistics"""
        # Arrange
        all_embeddings = [Mock(), Mock(), Mock()]
        user_embeddings = [Mock(), Mock()]
        ai_embeddings = [Mock()]
        
        embedding_service.repository.get_embeddings_by_conversation_id.return_value = all_embeddings
        embedding_service.repository.get_embeddings_by_content_type.side_effect = [user_embeddings, ai_embeddings]
        
        # Act
        result = embedding_service.get_embeddings_statistics(conversation_id=1)
        
        # Assert
        assert result["total_embeddings"] == 3
        assert result["user_message_embeddings"] == 2
        assert result["ai_response_embeddings"] == 1
        assert result["conversation_id"] == 1

    @pytest.mark.asyncio
    async def test_rebuild_conversation_embeddings_success(self, embedding_service):
        """Test successful conversation embeddings rebuild"""
        # Arrange
        mock_messages = [
            Mock(id=1, uuid="message-uuid-1", content="Message 1", sender_id=1),
            Mock(id=2, uuid="message-uuid-2", content="Message 2", sender_id=2)  # Bot user
        ]
        
        with patch('app.services.conversation_embedding_service.MessageRepository') as mock_msg_repo_class:
            with patch('app.services.conversation_embedding_service.ConversationRepository') as mock_conv_repo_class:
                mock_msg_repo = Mock()
                mock_conv_repo = Mock()
                mock_msg_repo_class.return_value = mock_msg_repo
                mock_conv_repo_class.return_value = mock_conv_repo
                
                mock_msg_repo.get_messages_by_conversation_id.return_value = mock_messages
                
                mock_conversation = Mock()
                mock_conversation.id = 1
                mock_conversation.uuid = "conversation-uuid-123"
                mock_conv_repo.get_conversation_by_id.return_value = mock_conversation
                
                # Mock the delete and create methods
                embedding_service.delete_conversation_embeddings = AsyncMock(return_value=True)
                embedding_service.create_message_embedding = AsyncMock(return_value=Mock())
        
        # Act
        result = await embedding_service.rebuild_conversation_embeddings(conversation_id=1)
        
        # Assert
        assert result is True
        embedding_service.delete_conversation_embeddings.assert_called_once_with(1)
        assert embedding_service.create_message_embedding.call_count == 2
        # Verify the calls were made with UUIDs
        embedding_service.create_message_embedding.assert_any_call(
            message_uuid="message-uuid-1",
            conversation_uuid="conversation-uuid-123",
            content="Message 1",
            content_type="user_message"
        )
        embedding_service.create_message_embedding.assert_any_call(
            message_uuid="message-uuid-2",
            conversation_uuid="conversation-uuid-123",
            content="Message 2",
            content_type="ai_response"
        )

    @pytest.mark.asyncio
    async def test_rebuild_conversation_embeddings_no_messages(self, embedding_service):
        """Test conversation embeddings rebuild with no messages"""
        # Arrange
        with patch('app.services.conversation_embedding_service.MessageRepository') as mock_msg_repo_class:
            mock_msg_repo = Mock()
            mock_msg_repo_class.return_value = mock_msg_repo
            mock_msg_repo.get_messages_by_conversation_id.return_value = []
        
        # Act
        result = await embedding_service.rebuild_conversation_embeddings(conversation_id=1)
        
        # Assert
        assert result is True  # Should return True when no messages to process
