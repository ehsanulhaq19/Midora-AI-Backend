"""
Unit tests for Vector Database Service
"""

import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock
from app.services.vector_database_service import (
    VectorDatabaseService,
    ChromaDBVectorDatabase,
    PineconeVectorDatabase,
    VectorDatabaseInterface
)


class TestVectorDatabaseInterface:
    """Test cases for VectorDatabaseInterface abstract class"""
    
    def test_interface_methods_exist(self):
        """Test that interface defines required methods"""
        # This test ensures the interface has the required abstract methods
        required_methods = [
            'create_collection',
            'add_embeddings', 
            'search_similar',
            'delete_embeddings'
        ]
        
        for method in required_methods:
            assert hasattr(VectorDatabaseInterface, method)


class TestChromaDBVectorDatabase:
    """Test cases for ChromaDBVectorDatabase"""
    
    @pytest.fixture
    def mock_chromadb(self):
        """Mock ChromaDB client"""
        with patch('app.services.vector_database_service.PersistentClient') as mock_client_class:
            mock_client = Mock()
            mock_collection = Mock()
            mock_client.get_or_create_collection.return_value = mock_collection
            mock_client_class.return_value = mock_client
            yield mock_client, mock_collection
    
    @pytest.fixture
    def chromadb_instance(self, mock_chromadb):
        """ChromaDB instance with mocked dependencies"""
        with patch('app.services.vector_database_service.settings') as mock_settings:
            mock_settings.vector_db_path = "/test/path"
            return ChromaDBVectorDatabase()
    
    @pytest.mark.asyncio
    async def test_create_collection_success(self, chromadb_instance, mock_chromadb):
        """Test successful collection creation"""
        mock_client, mock_collection = mock_chromadb
        
        # Act
        result = await chromadb_instance.create_collection("test_collection", 1536)
        
        # Assert
        assert result is True
        mock_client.get_or_create_collection.assert_called_once_with(
            name="test_collection",
            metadata={"dimension": 1536}
        )
    
    @pytest.mark.asyncio
    async def test_create_collection_already_exists(self, chromadb_instance, mock_chromadb):
        """Test collection creation when collection already exists"""
        mock_client, mock_collection = mock_chromadb
        mock_client.get_or_create_collection.return_value = mock_collection  # Collection exists
        
        # Act
        result = await chromadb_instance.create_collection("existing_collection", 1536)
        
        # Assert
        assert result is True
        mock_client.get_or_create_collection.assert_called_once_with(
            name="existing_collection",
            metadata={"dimension": 1536}
        )
    
    @pytest.mark.asyncio
    async def test_add_embeddings_success(self, chromadb_instance, mock_chromadb):
        """Test successful embeddings addition"""
        mock_client, mock_collection = mock_chromadb
        
        embeddings = [
            {
                "id": "embedding-1",
                "vector": [0.1, 0.2, 0.3],
                "metadata": {"type": "test"},
                "document": "Test document"
            }
        ]
        
        # Act
        result = await chromadb_instance.add_embeddings("test_collection", embeddings)
        
        # Assert
        assert result is True
        mock_collection.add.assert_called_once()
        call_args = mock_collection.add.call_args
        assert call_args[1]["ids"] == ["embedding-1"]
        assert call_args[1]["embeddings"] == [[0.1, 0.2, 0.3]]
    
    @pytest.mark.asyncio
    async def test_search_similar_success(self, chromadb_instance, mock_chromadb):
        """Test successful similarity search"""
        mock_client, mock_collection = mock_chromadb
        
        # Mock query results
        mock_collection.query.return_value = {
            "ids": [["embedding-1"]],
            "distances": [[0.8]],
            "metadatas": [[{"type": "test"}]],
            "documents": [["Test document"]]
        }
        
        # Act
        result = await chromadb_instance.search_similar(
            "test_collection",
            [0.1, 0.2, 0.3],
            top_k=5
        )
        
        # Assert
        assert len(result) == 1
        assert result[0]["id"] == "embedding-1"
        assert result[0]["distance"] == 0.8
        assert result[0]["document"] == "Test document"
        mock_collection.query.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_delete_embeddings_success(self, chromadb_instance, mock_chromadb):
        """Test successful embeddings deletion"""
        mock_client, mock_collection = mock_chromadb
        
        # Act
        result = await chromadb_instance.delete_embeddings(
            "test_collection",
            ["embedding-1", "embedding-2"]
        )
        
        # Assert
        assert result is True
        mock_collection.delete.assert_called_once_with(ids=["embedding-1", "embedding-2"])


class TestPineconeVectorDatabase:
    """Test cases for PineconeVectorDatabase"""
    
    @pytest.fixture
    def mock_pinecone(self):
        """Mock Pinecone client"""
        with patch('app.services.vector_database_service.pinecone') as mock_pinecone:
            mock_index = Mock()
            mock_pinecone.init.return_value = None
            mock_pinecone.create_index.return_value = None
            mock_pinecone.list_indexes.return_value = ["existing_index"]
            yield mock_pinecone, mock_index
    
    @pytest.fixture
    def pinecone_instance(self, mock_pinecone):
        """Pinecone instance with mocked dependencies"""
        mock_pinecone, mock_index = mock_pinecone
        with patch('app.services.vector_database_service.settings') as mock_settings:
            mock_settings.pinecone_api_key = "test-api-key"
            mock_settings.pinecone_environment = "test-env"
            mock_settings.pinecone_index_name = "test-index"
            
            instance = PineconeVectorDatabase()
            instance.index = mock_index
            return instance
    
    @pytest.mark.asyncio
    async def test_create_collection_success(self, pinecone_instance, mock_pinecone):
        """Test successful index creation"""
        mock_pinecone, mock_index = mock_pinecone
        mock_pinecone.list_indexes.return_value = []  # Index doesn't exist
        
        # Act
        result = await pinecone_instance.create_collection("new_index", 1536)
        
        # Assert
        assert result is True
        mock_pinecone.create_index.assert_called_once_with(
            name="new_index",
            dimension=1536,
            metric="cosine"
        )
    
    @pytest.mark.asyncio
    async def test_create_collection_already_exists(self, pinecone_instance, mock_pinecone):
        """Test index creation when index already exists"""
        mock_pinecone, mock_index = mock_pinecone
        mock_pinecone.list_indexes.return_value = ["existing_index"]
        
        # Act
        result = await pinecone_instance.create_collection("existing_index", 1536)
        
        # Assert
        assert result is True
        mock_pinecone.create_index.assert_not_called()
    
    @pytest.mark.asyncio
    async def test_add_embeddings_success(self, pinecone_instance, mock_pinecone):
        """Test successful embeddings addition"""
        mock_pinecone, mock_index = mock_pinecone
        
        embeddings = [
            {
                "id": "embedding-1",
                "vector": [0.1, 0.2, 0.3],
                "metadata": {"type": "test"}
            }
        ]
        
        # Act
        result = await pinecone_instance.add_embeddings("test_index", embeddings)
        
        # Assert
        assert result is True
        mock_index.upsert.assert_called_once()
        call_args = mock_index.upsert.call_args
        vectors = call_args[1]["vectors"]
        assert len(vectors) == 1
        assert vectors[0]["id"] == "embedding-1"
        assert vectors[0]["values"] == [0.1, 0.2, 0.3]
    
    @pytest.mark.asyncio
    async def test_search_similar_success(self, pinecone_instance, mock_pinecone):
        """Test successful similarity search"""
        mock_pinecone, mock_index = mock_pinecone
        
        # Mock query results
        mock_match = Mock()
        mock_match.id = "embedding-1"
        mock_match.score = 0.8
        mock_match.metadata = {"type": "test"}
        
        mock_results = Mock()
        mock_results.matches = [mock_match]
        mock_index.query.return_value = mock_results
        
        # Act
        result = await pinecone_instance.search_similar(
            "test_index",
            [0.1, 0.2, 0.3],
            top_k=5
        )
        
        # Assert
        assert len(result) == 1
        assert result[0]["id"] == "embedding-1"
        assert result[0]["distance"] == 0.8
        assert result[0]["metadata"] == {"type": "test"}
        mock_index.query.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_delete_embeddings_success(self, pinecone_instance, mock_pinecone):
        """Test successful embeddings deletion"""
        mock_pinecone, mock_index = mock_pinecone
        
        # Act
        result = await pinecone_instance.delete_embeddings(
            "test_index",
            ["embedding-1", "embedding-2"]
        )
        
        # Assert
        assert result is True
        mock_index.delete.assert_called_once_with(ids=["embedding-1", "embedding-2"])


class TestVectorDatabaseService:
    """Test cases for VectorDatabaseService"""
    
    @pytest.fixture
    def mock_openai_client(self):
        """Mock OpenAI client"""
        with patch('app.services.vector_database_service.OpenAI') as mock_openai_class:
            mock_client = Mock()
            mock_response = Mock()
            mock_response.data = [Mock(embedding=[0.1, 0.2, 0.3])]
            mock_client.embeddings.create.return_value = mock_response
            mock_openai_class.return_value = mock_client
            yield mock_client
    
    @pytest.fixture
    def vector_db_service(self, mock_openai_client):
        """Vector database service with mocked dependencies"""
        with patch('app.services.vector_database_service.settings') as mock_settings:
            with patch('app.services.vector_database_service.ChromaDBVectorDatabase') as mock_chromadb_class:
                mock_settings.embedding_model = "text-embedding-3-small"
                mock_settings.embedding_dimension = 1536
                mock_settings.vector_search_top_k = 5
                mock_settings.openai_api_key = "test-api-key"
                mock_settings.vector_db_type = "local"
                
                mock_chromadb = Mock()
                mock_chromadb_class.return_value = mock_chromadb
                
                service = VectorDatabaseService()
                service.vector_db = mock_chromadb
                return service
    
    @pytest.mark.asyncio
    async def test_generate_embedding_success(self, vector_db_service, mock_openai_client):
        """Test successful embedding generation for single text"""
        # Arrange
        mock_response = Mock()
        mock_response.data = [Mock(embedding=[0.1, 0.2, 0.3])]
        mock_openai_client.embeddings.create.return_value = mock_response
        
        # Act
        result = await vector_db_service.generate_embedding("Test text")
        
        # Assert
        assert result == [0.1, 0.2, 0.3]
        mock_openai_client.embeddings.create.assert_called_once_with(
            model="text-embedding-3-small",
            input=["Test text"]
        )
    
    @pytest.mark.asyncio
    async def test_generate_embedding_bulk_success(self, vector_db_service, mock_openai_client):
        """Test successful bulk embedding generation for multiple texts"""
        # Arrange
        mock_response = Mock()
        mock_response.data = [
            Mock(embedding=[0.1, 0.2, 0.3]),
            Mock(embedding=[0.4, 0.5, 0.6]),
            Mock(embedding=[0.7, 0.8, 0.9])
        ]
        mock_openai_client.embeddings.create.return_value = mock_response
        
        texts = ["Text 1", "Text 2", "Text 3"]
        
        # Act
        result = await vector_db_service.generate_embedding(texts)
        
        # Assert
        assert len(result) == 3
        assert result[0] == [0.1, 0.2, 0.3]
        assert result[1] == [0.4, 0.5, 0.6]
        assert result[2] == [0.7, 0.8, 0.9]
        mock_openai_client.embeddings.create.assert_called_once_with(
            model="text-embedding-3-small",
            input=texts
        )
    
    @pytest.mark.asyncio
    async def test_store_conversation_embedding_success(self, vector_db_service):
        """Test successful conversation embedding storage"""
        # Arrange
        vector_db_service.generate_embedding = AsyncMock(return_value=[0.1, 0.2, 0.3])
        vector_db_service.vector_db.add_embeddings = AsyncMock(return_value=True)
        
        # Act
        result = await vector_db_service.store_conversation_embedding(
            conversation_uuid="conv-123",
            message_uuid="msg-123",
            content="Test content",
            content_type="user_message",
            metadata={"test": "metadata"}
        )
        
        # Assert
        assert result is True
        vector_db_service.vector_db.add_embeddings.assert_called_once()
        call_args = vector_db_service.vector_db.add_embeddings.call_args
        assert call_args[0][0] == "conv-123"  # collection_name
        embeddings = call_args[0][1]
        assert len(embeddings) == 1
        assert embeddings[0]["id"] == "conv-123_msg-123"
        assert embeddings[0]["vector"] == [0.1, 0.2, 0.3]
    
    @pytest.mark.asyncio
    async def test_search_conversation_context_success(self, vector_db_service):
        """Test successful conversation context search"""
        # Arrange
        vector_db_service.generate_embedding = AsyncMock(return_value=[0.1, 0.2, 0.3])
        mock_results = [
            {
                "id": "embedding-1",
                "distance": 0.8,
                "document": "Relevant content",
                "metadata": {"type": "user_message"}
            }
        ]
        vector_db_service.vector_db.search_similar = AsyncMock(return_value=mock_results)
        
        # Act
        result = await vector_db_service.search_conversation_context(
            conversation_uuid="conv-123",
            query="test query",
            top_k=5
        )
        
        # Assert
        assert len(result) == 1
        assert result[0]["document"] == "Relevant content"
        vector_db_service.vector_db.search_similar.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_ensure_conversation_collection_success(self, vector_db_service):
        """Test successful conversation collection creation"""
        # Arrange
        vector_db_service.vector_db.create_collection = AsyncMock(return_value=True)
        
        # Act
        result = await vector_db_service.ensure_conversation_collection("conv-123")
        
        # Assert
        assert result is True
        vector_db_service.vector_db.create_collection.assert_called_once_with(
            collection_name="conv-123",
            dimension=1536
        )
    
    @pytest.mark.asyncio
    async def test_delete_conversation_embeddings_success(self, vector_db_service):
        """Test successful conversation embeddings deletion"""
        # Arrange
        vector_db_service.vector_db.delete_embeddings = AsyncMock(return_value=True)
        
        # Act
        result = await vector_db_service.delete_conversation_embeddings(
            conversation_uuid="conv-123",
            message_uuids=["msg-1", "msg-2"]
        )
        
        # Assert
        assert result is True
        vector_db_service.vector_db.delete_embeddings.assert_called_once_with(
            collection_name="conv-123",
            ids=["conv-123_msg-1", "conv-123_msg-2"]
        )
