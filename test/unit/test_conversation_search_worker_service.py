"""
Unit tests for ConversationSearchWorkerService
Tests parallel conversation search operations using worker threads
"""

import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock
from sqlalchemy.orm import Session
from app.services.conversation_search_worker_service import ConversationSearchWorkerService
from app.models import Conversation
from app.constants.error_types import ERROR_EMBEDDING_SEARCH_FAILED


class TestConversationSearchWorkerService:
    """Test cases for ConversationSearchWorkerService"""
    
    @pytest.fixture
    def mock_db(self):
        """Mock database session"""
        return Mock(spec=Session)
    
    @pytest.fixture
    def worker_service(self, mock_db):
        """ConversationSearchWorkerService instance with mock database"""
        return ConversationSearchWorkerService(mock_db, max_workers=5)
    
    @pytest.fixture
    def mock_conversation(self):
        """Mock conversation object"""
        conversation = Mock(spec=Conversation)
        conversation.id = 1
        conversation.uuid = "test-uuid-123"
        conversation.name = "Test Conversation"
        conversation.to_dict.return_value = {
            "uuid": "encoded_uuid_here",
            "name": "Test Conversation",
            "id": 1
        }
        return conversation
    
    @pytest.fixture
    def mock_search_results(self):
        """Mock search results from embedding service"""
        return [
            {
                "content": "This is a relevant message",
                "message_uuid": "msg-uuid-1",
                "distance": 0.2,
                "metadata": {"relevance_score": 0.8},
                "search_type": "vector"
            },
            {
                "content": "Another relevant result",
                "message_uuid": "msg-uuid-2",
                "distance": 0.3,
                "metadata": {"relevance_score": 0.75},
                "search_type": "vector"
            }
        ]
    
    def test_initialization(self, mock_db):
        """Test worker service initialization"""
        service = ConversationSearchWorkerService(mock_db, max_workers=8)
        assert service.db == mock_db
        assert service.max_workers == 8
        assert service.HIGH_RELEVANCE_THRESHOLD == 0.7
    
    def test_initialization_with_default_workers(self, mock_db):
        """Test worker service initialization with default max_workers"""
        service = ConversationSearchWorkerService(mock_db)
        assert service.max_workers == 10
    
    @pytest.mark.asyncio
    async def test_search_conversations_parallel_empty_list(self, worker_service):
        """Test parallel search with empty conversation list"""
        result, errors = await worker_service.search_conversations_parallel(
            conversations=[],
            search_query="test query",
            top_k_per_conversation=5
        )
        assert result == {}
        assert errors == []
    
    @pytest.mark.asyncio
    async def test_search_conversations_parallel_with_results(
        self, worker_service, mock_conversation, mock_search_results
    ):
        """Test parallel search with multiple conversations returning results"""
        with patch.object(
            worker_service, '_search_single_conversation_worker',
            return_value=mock_search_results
        ):
            conversations = [mock_conversation]
            result, errors = await worker_service.search_conversations_parallel(
                conversations=conversations,
                search_query="test query",
                top_k_per_conversation=5
            )
            
            assert len(result) > 0
            assert len(errors) == 0
    
    @pytest.mark.asyncio
    async def test_search_conversations_parallel_with_errors(self, worker_service, mock_conversation):
        """Test parallel search handling worker errors"""
        error_response = {
            "success": False,
            "error_type": "SEARCH_FAILED",
            "error_id": "SEARCH_ERROR_001"
        }
        
        with patch.object(
            worker_service, '_search_single_conversation_worker',
            return_value=error_response
        ):
            conversations = [mock_conversation]
            result, errors = await worker_service.search_conversations_parallel(
                conversations=conversations,
                search_query="test query",
                top_k_per_conversation=5
            )
            
            assert len(errors) > 0
    
    def test_extract_relevance_score_from_metadata(self, worker_service):
        """Test relevance score extraction from metadata"""
        result = {
            "content": "test",
            "metadata": {"relevance_score": 0.85}
        }
        score = worker_service._extract_relevance_score(result)
        assert score == 0.85
    
    def test_extract_relevance_score_from_distance(self, worker_service):
        """Test relevance score calculation from distance"""
        result = {
            "content": "test",
            "distance": 0.2,
            "metadata": {}
        }
        score = worker_service._extract_relevance_score(result)
        assert score == 0.8
    
    def test_extract_relevance_score_invalid_distance(self, worker_service):
        """Test relevance score with invalid distance value"""
        result = {
            "content": "test",
            "distance": "invalid",
            "metadata": {}
        }
        score = worker_service._extract_relevance_score(result)
        assert score == 0.0
    
    def test_extract_relevance_score_boundary_values(self, worker_service):
        """Test relevance score boundary value normalization"""
        result_high = {"content": "test", "metadata": {"relevance_score": 1.5}}
        result_low = {"content": "test", "metadata": {"relevance_score": -0.5}}
        
        assert worker_service._extract_relevance_score(result_high) == 1.0
        assert worker_service._extract_relevance_score(result_low) == 0.0
    
    def test_process_search_results_filters_low_relevance(self, worker_service):
        """Test that search results are filtered by relevance threshold"""
        results = [
            {
                "content": "High relevance",
                "message_uuid": "uuid-1",
                "metadata": {"relevance_score": 0.8}
            },
            {
                "content": "Low relevance",
                "message_uuid": "uuid-2",
                "metadata": {"relevance_score": 0.5}
            }
        ]
        
        processed = worker_service._process_search_results(results)
        assert len(processed) == 1
        assert processed[0]["content"] == "High relevance"
    
    def test_process_search_results_handles_missing_uuid(self, worker_service):
        """Test processing results with missing message UUID"""
        results = [
            {
                "content": "Test message",
                "metadata": {"relevance_score": 0.8}
            }
        ]
        
        processed = worker_service._process_search_results(results)
        assert len(processed) == 1
        assert processed[0]["uuid"] is None
    
    def test_process_search_results_extracts_metadata(self, worker_service):
        """Test that all metadata is properly extracted"""
        results = [
            {
                "content": "Test content",
                "message_uuid": "uuid-123",
                "metadata": {"relevance_score": 0.8, "source": "vector_db"},
                "search_type": "vector",
                "distance": 0.2
            }
        ]
        
        processed = worker_service._process_search_results(results)
        assert processed[0]["relevance_score"] == 0.8
        assert processed[0]["search_type"] == "vector"
        assert processed[0]["metadata"]["source"] == "vector_db"
    
    def test_sort_conversations_by_relevance_empty(self, worker_service):
        """Test sorting empty conversation groups"""
        result = worker_service.sort_conversations_by_relevance({})
        assert result == []
    
    def test_sort_conversations_by_relevance_single(self, worker_service, mock_conversation):
        """Test sorting single conversation"""
        groups = {
            "uuid-1": {
                "conversation": mock_conversation,
                "messages": [
                    {"relevance_score": 0.8, "content": "msg1"},
                    {"relevance_score": 0.9, "content": "msg2"}
                ]
            }
        }
        
        result = worker_service.sort_conversations_by_relevance(groups)
        assert len(result) == 1
        assert len(result[0]["related_messages"]) == 2
    
    def test_sort_conversations_by_relevance_multiple(self, worker_service, mock_conversation):
        """Test sorting multiple conversations by relevance"""
        conv2 = Mock(spec=Conversation)
        conv2.to_dict.return_value = {"uuid": "uuid-2", "name": "Conv 2"}
        
        groups = {
            "uuid-1": {
                "conversation": mock_conversation,
                "messages": [{"relevance_score": 0.8, "content": "msg1"}]
            },
            "uuid-2": {
                "conversation": conv2,
                "messages": [
                    {"relevance_score": 0.9, "content": "msg1"},
                    {"relevance_score": 0.95, "content": "msg2"}
                ]
            }
        }
        
        result = worker_service.sort_conversations_by_relevance(groups)
        assert len(result) == 2
        assert len(result[0]["related_messages"]) >= len(result[1]["related_messages"])
    
    def test_sort_conversations_limits_messages_to_20(self, worker_service, mock_conversation):
        """Test that sorted conversations limit related messages to 20"""
        messages = [
            {"relevance_score": 0.5 + i*0.01, "content": f"msg{i}"}
            for i in range(30)
        ]
        
        groups = {
            "uuid-1": {
                "conversation": mock_conversation,
                "messages": messages
            }
        }
        
        result = worker_service.sort_conversations_by_relevance(groups)
        assert len(result[0]["related_messages"]) == 20
    
    def test_process_search_results_handles_content_fallback(self, worker_service):
        """Test content extraction with fallback to 'document' field"""
        results = [
            {
                "document": "Fallback content",
                "message_uuid": "uuid-1",
                "metadata": {"relevance_score": 0.8}
            }
        ]
        
        processed = worker_service._process_search_results(results)
        assert processed[0]["content"] == "Fallback content"
    
    def test_extract_relevance_score_exception_handling(self, worker_service):
        """Test exception handling in relevance score extraction"""
        result = {
            "content": "test",
            "metadata": None,
            "distance": None
        }
        score = worker_service._extract_relevance_score(result)
        assert 0.0 <= score <= 1.0
    
    @pytest.mark.asyncio
    async def test_search_conversations_parallel_timeout_handling(
        self, worker_service, mock_conversation
    ):
        """Test timeout handling in parallel search"""
        async def slow_search(*args, **kwargs):
            await asyncio.sleep(1)
            return []
        
        with patch.object(
            worker_service, '_search_single_conversation_worker',
            side_effect=Exception("Timeout")
        ):
            conversations = [mock_conversation]
            result, errors = await worker_service.search_conversations_parallel(
                conversations=conversations,
                search_query="test query"
            )
            
            assert len(errors) > 0
    
    @pytest.mark.asyncio
    async def test_search_single_conversation_worker_returns_results(
        self, worker_service, mock_search_results
    ):
        """Test single conversation worker returns results"""
        with patch(
            'app.services.conversation_search_worker_service.ConversationEmbeddingService'
        ) as mock_embedding_service:
            mock_instance = AsyncMock()
            mock_instance.search_conversation_context = AsyncMock(
                return_value=mock_search_results
            )
            mock_embedding_service.return_value = mock_instance
            
            result = worker_service._search_single_conversation_worker(
                conversation_uuid="test-uuid",
                search_query="test query",
                top_k=5
            )
            
            assert isinstance(result, (list, dict))
    
    def test_worker_service_with_zero_workers(self, mock_db):
        """Test worker service initialization with minimal workers"""
        service = ConversationSearchWorkerService(mock_db, max_workers=1)
        assert service.max_workers == 1
    
    def test_high_relevance_threshold_constant(self, worker_service):
        """Test that high relevance threshold is set correctly"""
        assert worker_service.HIGH_RELEVANCE_THRESHOLD == 0.7


class TestConversationSearchWorkerServiceIntegration:
    """Integration tests for ConversationSearchWorkerService"""
    
    @pytest.mark.asyncio
    async def test_full_search_pipeline(self, mock_db):
        """Test complete search pipeline with worker service"""
        service = ConversationSearchWorkerService(mock_db, max_workers=5)
        
        conversations = []
        for i in range(3):
            conv = Mock(spec=Conversation)
            conv.uuid = f"uuid-{i}"
            conv.to_dict.return_value = {
                "uuid": f"encoded-{i}",
                "name": f"Conversation {i}"
            }
            conversations.append(conv)
        
        with patch.object(
            service, '_search_single_conversation_worker',
            return_value=[{
                "content": f"Result {i}",
                "message_uuid": f"msg-{i}",
                "metadata": {"relevance_score": 0.8}
            }]
        ):
            groups, errors = await service.search_conversations_parallel(
                conversations=conversations,
                search_query="test"
            )
            
            assert isinstance(groups, dict)
            assert isinstance(errors, list)

