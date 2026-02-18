"""
Unit tests for AI Content Streaming Service parent message functionality
Tests that parent_message_id is correctly set when saving AI responses
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch
from sqlalchemy.orm import Session
from app.services.ai_content_streaming_service import AIContentStreamingService
from app.services.message_service import MessageService
from app.repositories.user_repository import UserRepository


class TestAIContentStreamingParentMessage:
    """
    Test class for AI Content Streaming Service parent message functionality
    """

    @pytest.fixture
    def mock_db(self):
        """Mock database session"""
        return Mock(spec=Session)

    @pytest.fixture
    def mock_message_service(self):
        """Mock message service"""
        return Mock(spec=MessageService)

    @pytest.fixture
    def mock_user_repo(self):
        """Mock user repository"""
        return Mock(spec=UserRepository)

    @pytest.fixture
    def streaming_service(self, mock_db, mock_message_service, mock_user_repo):
        """Create streaming service with mocked dependencies"""
        with patch('app.services.ai_content_streaming_service.MessageService', return_value=mock_message_service), \
             patch('app.services.ai_content_streaming_service.UserRepository', return_value=mock_user_repo):
            service = AIContentStreamingService(mock_db)
            service.message_service = mock_message_service
            service.user_repo = mock_user_repo
            return service

    @pytest.mark.asyncio
    async def test_manual_mode_saves_parent_message_id(self, streaming_service, mock_message_service, mock_user_repo):
        """
        Test that manual mode correctly saves parent_message_id when creating AI message
        """
        # Setup mocks
        mock_bot_user = Mock()
        mock_bot_user.id = 2
        mock_user_repo.get_user_by_email.return_value = mock_bot_user
        
        mock_message_result = {
            "success": True,
            "data": {
                "id": 123,
                "uuid": "test-uuid",
                "encoded_uuid": "encoded-test-uuid"
            }
        }
        mock_message_service.create_message.return_value = mock_message_result
        
        # Mock AI routing service response
        mock_stream = AsyncMock()
        mock_stream.__aiter__ = AsyncMock(return_value=iter(["chunk1", "chunk2"]))
        
        with patch.object(streaming_service.ai_routing_service, 'generate_content_stream') as mock_generate:
            mock_generate.return_value = {
                "success": True,
                "stream": mock_stream,
                "selected_model": "test-model",
                "selected_provider": "test-provider",
                "query_category": "test-category"
            }
            
            with patch.object(streaming_service.query_categorization_service, 'categorize_and_rank_query') as mock_categorize:
                mock_categorize.return_value = {
                    "query_category": "test-category",
                    "rank": 50,
                    "input_tokens": 10,
                    "output_tokens": 5
                }
                
                # Test parameters
                user_query = "Test query"
                user_id = 1
                conversation_uuid = "encoded-conv-uuid"
                conversation_original_uuid = "original-conv-uuid"
                user_message_uuid = "encoded-message-uuid"
                user_message_data = {"id": 100, "uuid": "encoded-message-uuid"}
                ai_model_uuid = "encoded-model-uuid"
                parent_message_id = 100
                
                # Collect all chunks
                chunks = []
                async for chunk in streaming_service._handle_manual_mode(
                    user_query, user_id, conversation_uuid, conversation_original_uuid,
                    user_message_uuid, user_message_data, ai_model_uuid, parent_message_id
                ):
                    chunks.append(chunk)
                
                # Verify that create_message was called with parent_message_id
                mock_message_service.create_message.assert_called_once()
                call_args = mock_message_service.create_message.call_args
                
                assert call_args[1]['content'] == "chunk1chunk2"
                assert call_args[1]['sender_id'] == 2
                assert call_args[1]['conversation_uuid'] == conversation_original_uuid
                assert call_args[1]['parent_message_id'] == parent_message_id

    @pytest.mark.asyncio
    async def test_low_rank_query_saves_parent_message_id(self, streaming_service, mock_message_service, mock_user_repo):
        """
        Test that low rank query correctly saves parent_message_id when creating AI message
        """
        # Setup mocks
        mock_bot_user = Mock()
        mock_bot_user.id = 2
        mock_user_repo.get_user_by_email.return_value = mock_bot_user
        
        mock_message_result = {
            "success": True,
            "data": {
                "id": 123,
                "uuid": "test-uuid",
                "encoded_uuid": "encoded-test-uuid"
            }
        }
        mock_message_service.create_message.return_value = mock_message_result
        
        # Test parameters
        result = {"content": "Test response"}
        user_id = 1
        conversation_uuid = "encoded-conv-uuid"
        conversation_original_uuid = "original-conv-uuid"
        user_message_uuid = "encoded-message-uuid"
        user_message_data = {"id": 100, "uuid": "encoded-message-uuid"}
        selected_provider = "DeepSeek"
        selected_model = "deepseek-chat"
        query_category = "test-category"
        rank = 20
        categorization_input_tokens = 10
        categorization_output_tokens = 5
        parent_message_id = 100
        
        # Collect all chunks
        chunks = []
        async for chunk in streaming_service._handle_low_rank_query(
            result, user_id, conversation_uuid, conversation_original_uuid,
            user_message_uuid, user_message_data, selected_provider, selected_model, query_category, rank,
            categorization_input_tokens, categorization_output_tokens, parent_message_id
        ):
            chunks.append(chunk)
        
        # Verify that create_message was called with parent_message_id
        mock_message_service.create_message.assert_called_once()
        call_args = mock_message_service.create_message.call_args
        
        assert call_args[1]['content'] == "Test response"
        assert call_args[1]['sender_id'] == 2
        assert call_args[1]['conversation_uuid'] == conversation_original_uuid
        assert call_args[1]['parent_message_id'] == parent_message_id

    @pytest.mark.asyncio
    async def test_high_rank_query_saves_parent_message_id(self, streaming_service, mock_message_service, mock_user_repo):
        """
        Test that high rank query correctly saves parent_message_id when creating AI message
        """
        # Setup mocks
        mock_bot_user = Mock()
        mock_bot_user.id = 2
        mock_user_repo.get_user_by_email.return_value = mock_bot_user
        
        mock_message_result = {
            "success": True,
            "data": {
                "id": 123,
                "uuid": "test-uuid",
                "encoded_uuid": "encoded-test-uuid"
            }
        }
        mock_message_service.create_message.return_value = mock_message_result
        
        # Mock AI routing service
        mock_stream = AsyncMock()
        mock_stream.__aiter__ = AsyncMock(return_value=iter(["chunk1", "chunk2"]))
        
        with patch.object(streaming_service.ai_routing_service, 'try_generate_with_model') as mock_try_generate:
            mock_try_generate.return_value = {
                "success": True,
                "stream": mock_stream,
                "provider_name": "test-provider",
                "model_name": "test-model"
            }
            
            # Test parameters
            result = {
                "models": [{"model_name": "test-model", "provider_name": "test-provider"}],
                "user_query": "Test query",
                "max_output_tokens": 1000
            }
            user_id = 1
            conversation_uuid = "encoded-conv-uuid"
            conversation_original_uuid = "original-conv-uuid"
            user_message_uuid = "encoded-message-uuid"
            user_message_data = {"id": 100, "uuid": "encoded-message-uuid"}
            query_category = "test-category"
            rank = 80
            categorization_input_tokens = 10
            categorization_output_tokens = 5
            parent_message_id = 100
            
            # Collect all chunks
            chunks = []
            async for chunk in streaming_service._handle_high_rank_query(
                result, user_id, conversation_uuid, conversation_original_uuid,
                user_message_uuid, user_message_data, query_category, rank,
                categorization_input_tokens, categorization_output_tokens, parent_message_id
            ):
                chunks.append(chunk)
            
            # Verify that create_message was called with parent_message_id
            mock_message_service.create_message.assert_called_once()
            call_args = mock_message_service.create_message.call_args
            
            assert call_args[1]['content'] == "chunk1chunk2"
            assert call_args[1]['sender_id'] == 2
            assert call_args[1]['conversation_uuid'] == conversation_original_uuid
            assert call_args[1]['parent_message_id'] == parent_message_id

    @pytest.mark.asyncio
    async def test_fallback_query_saves_parent_message_id(self, streaming_service, mock_message_service, mock_user_repo):
        """
        Test that fallback query correctly saves parent_message_id when creating AI message
        """
        # Setup mocks
        mock_bot_user = Mock()
        mock_bot_user.id = 2
        mock_user_repo.get_user_by_email.return_value = mock_bot_user
        
        mock_message_result = {
            "success": True,
            "data": {
                "id": 123,
                "uuid": "test-uuid",
                "encoded_uuid": "encoded-test-uuid"
            }
        }
        mock_message_service.create_message.return_value = mock_message_result
        
        # Test parameters
        result = {"content": "Fallback response"}
        user_id = 1
        conversation_uuid = "encoded-conv-uuid"
        conversation_original_uuid = "original-conv-uuid"
        user_message_uuid = "encoded-message-uuid"
        user_message_data = {"id": 100, "uuid": "encoded-message-uuid"}
        selected_provider = "DeepSeek"
        selected_model = "deepseek-chat"
        query_category = "test-category"
        rank = 50
        categorization_input_tokens = 10
        categorization_output_tokens = 5
        parent_message_id = 100
        
        # Collect all chunks
        chunks = []
        async for chunk in streaming_service._handle_fallback_query(
            result, user_id, conversation_uuid, conversation_original_uuid,
            user_message_uuid, user_message_data, selected_provider, selected_model, query_category, rank,
            categorization_input_tokens, categorization_output_tokens, parent_message_id
        ):
            chunks.append(chunk)
        
        # Verify that create_message was called with parent_message_id
        mock_message_service.create_message.assert_called_once()
        call_args = mock_message_service.create_message.call_args
        
        assert call_args[1]['content'] == "Fallback response"
        assert call_args[1]['sender_id'] == 2
        assert call_args[1]['conversation_uuid'] == conversation_original_uuid
        assert call_args[1]['parent_message_id'] == parent_message_id

    @pytest.mark.asyncio
    async def test_parent_message_id_none_when_not_provided(self, streaming_service, mock_message_service, mock_user_repo):
        """
        Test that parent_message_id is None when not provided
        """
        # Setup mocks
        mock_bot_user = Mock()
        mock_bot_user.id = 2
        mock_user_repo.get_user_by_email.return_value = mock_bot_user
        
        mock_message_result = {
            "success": True,
            "data": {
                "id": 123,
                "uuid": "test-uuid",
                "encoded_uuid": "encoded-test-uuid"
            }
        }
        mock_message_service.create_message.return_value = mock_message_result
        
        # Test parameters (parent_message_id not provided, should default to None)
        result = {"content": "Test response"}
        user_id = 1
        conversation_uuid = "encoded-conv-uuid"
        conversation_original_uuid = "original-conv-uuid"
        user_message_uuid = "encoded-message-uuid"
        user_message_data = {"id": 100, "uuid": "encoded-message-uuid"}
        selected_provider = "DeepSeek"
        selected_model = "deepseek-chat"
        query_category = "test-category"
        rank = 20
        categorization_input_tokens = 10
        categorization_output_tokens = 5
        # parent_message_id not provided
        
        # Collect all chunks
        chunks = []
        async for chunk in streaming_service._handle_low_rank_query(
            result, user_id, conversation_uuid, conversation_original_uuid,
            user_message_uuid, user_message_data, selected_provider, selected_model, query_category, rank,
            categorization_input_tokens, categorization_output_tokens
        ):
            chunks.append(chunk)
        
        # Verify that create_message was called with parent_message_id as None
        mock_message_service.create_message.assert_called_once()
        call_args = mock_message_service.create_message.call_args
        
        assert call_args[1]['content'] == "Test response"
        assert call_args[1]['sender_id'] == 2
        assert call_args[1]['conversation_uuid'] == conversation_original_uuid
        assert call_args[1]['parent_message_id'] is None
