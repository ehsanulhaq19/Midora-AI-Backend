"""
Unit tests for AI Content Streaming Service
Tests manual mode and auto mode streaming logic
"""

import pytest
from unittest.mock import Mock, MagicMock, patch, AsyncMock
from sqlalchemy.orm import Session
from app.services.ai_content_streaming_service import AIContentStreamingService


@pytest.fixture
def mock_db():
    """
    Create a mock database session.
    """
    return Mock(spec=Session)


@pytest.fixture
def streaming_service(mock_db):
    """
    Create AIContentStreamingService instance with mocked dependencies.
    """
    return AIContentStreamingService(mock_db)


class TestAIContentStreamingService:
    """
    Test cases for AIContentStreamingService.
    """

    def test_initialization(self, mock_db):
        """
        Test service initialization with all dependencies.
        """
        service = AIContentStreamingService(mock_db)
        
        assert service.db == mock_db
        assert hasattr(service, 'ai_routing_service')
        assert hasattr(service, 'conversation_service')
        assert hasattr(service, 'message_service')
        assert hasattr(service, 'bot_service')
        assert hasattr(service, 'uuid_service')
        assert hasattr(service, 'query_usage_service')
        assert hasattr(service, 'status_message_service')
        assert hasattr(service, 'query_categorization_service')
        assert hasattr(service, 'user_repo')

    @pytest.mark.asyncio
    async def test_manual_mode_ethical_query(self, streaming_service):
        """
        Test manual mode with ethical query.
        Should check ethics and use specified model.
        """
        with patch.object(streaming_service.uuid_service, 'decode_uuid', return_value='decoded-uuid'):
            with patch.object(streaming_service.query_categorization_service, 'categorize_and_rank_query', new_callable=AsyncMock, return_value={
                "type": "success",
                "query_category": "code_generation",
                "rank": 50
            }):
                with patch.object(streaming_service.ai_routing_service, 'generate_content_stream', new_callable=AsyncMock, return_value={
                    "stream": AsyncMock(),
                    "query_category": "code_generation",
                    "selected_provider": "Claude",
                    "selected_model": "Claude 4",
                    "rank": 50
                }):
                    chunks = []
                    async for chunk in streaming_service._handle_manual_mode(
                        user_query="test query",
                        user_id=1,
                        conversation_uuid="conv-uuid",
                        conversation_original_uuid="original-uuid",
                        user_message_id=1,
                        ai_model_uuid="encoded-model-uuid"
                    ):
                        chunks.append(chunk)
                    
                    assert len(chunks) > 0
                    assert any("model_selection" in chunk for chunk in chunks)

    @pytest.mark.asyncio
    async def test_manual_mode_unethical_query(self, streaming_service):
        """
        Test manual mode with unethical query.
        Should return error without using specified model.
        """
        with patch.object(streaming_service.uuid_service, 'decode_uuid', return_value='decoded-uuid'):
            with patch.object(streaming_service.query_categorization_service, 'categorize_and_rank_query', new_callable=AsyncMock, return_value={
                "type": "error",
                "query_category": "unethical",
                "rank": 0,
                "ai_message": "Cannot assist with this."
            }):
                with patch.object(streaming_service.query_categorization_service, 'get_default_deepseek_model', return_value={
                    "provider_name": "DeepSeek",
                    "model_name": "deepseek-chat"
                }):
                    chunks = []
                    async for chunk in streaming_service._handle_manual_mode(
                        user_query="unethical query",
                        user_id=1,
                        conversation_uuid="conv-uuid",
                        conversation_original_uuid="original-uuid",
                        user_message_id=1,
                        ai_model_uuid="encoded-model-uuid"
                    ):
                        chunks.append(chunk)
                    
                    assert len(chunks) > 0
                    assert any("unethical" in chunk for chunk in chunks)

    @pytest.mark.asyncio
    async def test_manual_mode_invalid_uuid(self, streaming_service):
        """
        Test manual mode with invalid UUID format.
        """
        with patch.object(streaming_service.uuid_service, 'decode_uuid', side_effect=ValueError("Invalid UUID")):
            chunks = []
            async for chunk in streaming_service._handle_manual_mode(
                user_query="test query",
                user_id=1,
                conversation_uuid="conv-uuid",
                conversation_original_uuid="original-uuid",
                user_message_id=1,
                ai_model_uuid="invalid-uuid"
            ):
                chunks.append(chunk)
            
            assert len(chunks) > 0
            assert any("error" in chunk for chunk in chunks)
            assert any("Invalid" in chunk for chunk in chunks)

    @pytest.mark.asyncio
    async def test_handle_unethical_query(self, streaming_service):
        """
        Test handling unethical query response.
        """
        result = {
            "error": "Cannot assist with unethical requests.",
            "query_category": "unethical"
        }
        
        chunks = []
        async for chunk in streaming_service._handle_unethical_query(
            result=result,
            user_id=1,
            conversation_uuid="uuid",
            user_message_id=1,
            selected_provider="DeepSeek",
            selected_model="deepseek-chat",
            query_category="unethical"
        ):
            chunks.append(chunk)
        
        assert len(chunks) > 0
        assert any("unethical" in chunk for chunk in chunks)

    @pytest.mark.asyncio
    async def test_handle_low_rank_query(self, streaming_service):
        """
        Test handling low rank query (≤ 30).
        """
        result = {
            "content": "This is a simple answer.",
            "query_category": "general",
            "rank": 20
        }
        
        with patch.object(streaming_service.user_repo, 'get_user_by_email', return_value=Mock(id=2)):
            with patch.object(streaming_service.message_service, 'create_message', return_value={
                "success": True,
                "data": {"message": {"id": 123}}
            }):
                chunks = []
                async for chunk in streaming_service._handle_low_rank_query(
                    result=result,
                    user_id=1,
                    conversation_uuid="uuid",
                    conversation_original_uuid="original-uuid",
                    user_message_id=1,
                    selected_provider="DeepSeek",
                    selected_model="deepseek-chat",
                    query_category="general",
                    rank=20
                ):
                    chunks.append(chunk)
                
                assert len(chunks) > 0
                assert any("model_selection" in chunk for chunk in chunks)
                assert any("content" in chunk for chunk in chunks)
                assert any("completion" in chunk for chunk in chunks)

    @pytest.mark.asyncio
    async def test_handle_fallback_query(self, streaming_service):
        """
        Test handling fallback scenario.
        """
        result = {
            "content": "Fallback answer provided.",
            "query_category": "general",
            "rank": 50
        }
        
        with patch.object(streaming_service.user_repo, 'get_user_by_email', return_value=Mock(id=2)):
            with patch.object(streaming_service.message_service, 'create_message', return_value={
                "success": True,
                "data": {"message": {"id": 123}}
            }):
                chunks = []
                async for chunk in streaming_service._handle_fallback_query(
                    result=result,
                    user_id=1,
                    conversation_uuid="uuid",
                    conversation_original_uuid="original-uuid",
                    user_message_id=1,
                    selected_provider="DeepSeek",
                    selected_model="deepseek-chat",
                    query_category="general",
                    rank=50
                ):
                    chunks.append(chunk)
                
                assert len(chunks) > 0
                assert any("model_selection" in chunk for chunk in chunks)
                assert any("completion" in chunk for chunk in chunks)


class TestManualVsAutoMode:
    """
    Test cases differentiating manual and auto modes.
    """

    @pytest.mark.asyncio
    async def test_manual_mode_only_checks_ethics(self, streaming_service):
        """
        Test that manual mode only checks ethics, not categorization for routing.
        """
        with patch.object(streaming_service.uuid_service, 'decode_uuid', return_value='decoded-uuid'):
            with patch.object(streaming_service.query_categorization_service, 'categorize_and_rank_query', new_callable=AsyncMock) as mock_categorize:
                mock_categorize.return_value = {
                    "type": "success",
                    "query_category": "code_generation",
                    "rank": 75
                }
                
                with patch.object(streaming_service.ai_routing_service, 'generate_content_stream', new_callable=AsyncMock, return_value={
                    "stream": AsyncMock(),
                    "query_category": "code_generation",
                    "selected_provider": "Claude",
                    "selected_model": "Claude 4",
                    "rank": 75
                }):
                    async for chunk in streaming_service._handle_manual_mode(
                        user_query="test",
                        user_id=1,
                        conversation_uuid="uuid",
                        conversation_original_uuid="orig-uuid",
                        user_message_id=1,
                        ai_model_uuid="model-uuid"
                    ):
                        pass
                    
                    mock_categorize.assert_called_once()
                    
                    routing_call_args = streaming_service.ai_routing_service.generate_content_stream.call_args
                    assert routing_call_args[1]['ai_model_uuid'] == 'model-uuid'

    @pytest.mark.asyncio
    async def test_auto_mode_uses_categorization_for_routing(self, streaming_service):
        """
        Test that auto mode uses categorization for model selection.
        """
        with patch.object(streaming_service.ai_routing_service, 'generate_content_stream', new_callable=AsyncMock) as mock_generate:
            mock_generate.return_value = {
                "type": "low_rank_direct_answer",
                "content": "Answer",
                "query_category": "general",
                "selected_provider": "DeepSeek",
                "selected_model": "deepseek-chat",
                "rank": 25
            }
            
            with patch.object(streaming_service.query_categorization_service, 'get_default_deepseek_model', return_value={
                "provider_name": "DeepSeek",
                "model_name": "deepseek-chat"
            }):
                with patch.object(streaming_service, '_handle_low_rank_query', new_callable=AsyncMock):
                    async for chunk in streaming_service._handle_auto_mode(
                        user_query="test",
                        user_id=1,
                        conversation_uuid="uuid",
                        conversation_original_uuid="orig-uuid",
                        user_message_id=1
                    ):
                        pass
                    
                    routing_call_args = mock_generate.call_args
                    assert routing_call_args[1]['ai_model_uuid'] is None

    @pytest.mark.asyncio
    async def test_manual_mode_passes_file_system_prompt(self, streaming_service):
        """
        Ensure manual mode forwards file-specific system prompt to routing service.
        """
        with patch.object(streaming_service.uuid_service, 'decode_uuid', return_value='decoded-uuid'):
            categorization_payload = {
                "type": "success",
                "query_category": "general",
                "rank": 45,
                "output_file_format": "pdf",
                "input_tokens": 10,
                "output_tokens": 5
            }
            with patch('app.services.ai_content_streaming_service.build_file_export_system_prompt', return_value="FILE PROMPT") as mock_prompt:
                with patch.object(streaming_service.query_categorization_service, 'categorize_and_rank_query', new_callable=AsyncMock, return_value=categorization_payload):
                    with patch.object(streaming_service, '_retrieve_conversation_context', new_callable=AsyncMock, return_value=[]):
                        streaming_service.message_service.get_messages_by_conversation_uuid = Mock(return_value={"success": True, "data": []})
                        with patch.object(streaming_service.ai_routing_service, 'generate_content_stream', new_callable=AsyncMock, return_value={"error": "failed"}):
                            chunks = []
                            async for chunk in streaming_service._handle_manual_mode(
                                user_query="Create a report",
                                user_id=1,
                                conversation_uuid="conv-uuid",
                                conversation_original_uuid="orig-uuid",
                                user_message_uuid="user-msg-uuid",
                                user_message_data={"uuid": "user-msg-uuid"},
                                ai_model_uuid="encoded-model-uuid"
                            ):
                                chunks.append(chunk)
                            assert chunks, "Expected at least one streamed chunk"
                            routing_kwargs = streaming_service.ai_routing_service.generate_content_stream.call_args.kwargs
                            assert routing_kwargs["system_prompt"] == "FILE PROMPT"
                            assert routing_kwargs["categorization_result"] == categorization_payload
                            mock_prompt.assert_called_once_with("pdf")

    @pytest.mark.asyncio
    async def test_auto_mode_passes_file_system_prompt(self, streaming_service):
        """
        Ensure auto mode forwards file-specific system prompt to routing service.
        """
        with patch.object(streaming_service, '_retrieve_conversation_context', new_callable=AsyncMock, return_value=[]):
            streaming_service.message_service.get_messages_by_conversation_uuid = Mock(return_value={"success": True, "data": []})
            with patch.object(streaming_service, '_build_context_prompt', new_callable=AsyncMock, return_value="context prompt"):
                categorization_payload = {
                    "type": "success_high_rank",
                    "query_category": "general",
                    "rank": 60,
                    "output_file_format": "docx",
                    "input_tokens": 15,
                    "output_tokens": 6
                }
                with patch('app.services.ai_content_streaming_service.build_file_export_system_prompt', return_value="DOC PROMPT") as mock_prompt:
                    with patch.object(streaming_service.query_categorization_service, 'categorize_and_rank_query', new_callable=AsyncMock, return_value=categorization_payload):
                        with patch.object(streaming_service.ai_routing_service, 'generate_content_stream', new_callable=AsyncMock, return_value={"error": "failed"}):
                            chunks = []
                            async for chunk in streaming_service._handle_auto_mode(
                                user_query="Create a project overview",
                                user_id=1,
                                conversation_uuid="conv",
                                conversation_original_uuid="orig",
                                user_message_uuid="user-msg",
                                user_message_data={"uuid": "user-msg"}
                            ):
                                chunks.append(chunk)
                            assert chunks, "Expected at least one streamed chunk"
                            routing_kwargs = streaming_service.ai_routing_service.generate_content_stream.call_args.kwargs
                            assert routing_kwargs["system_prompt"] == "DOC PROMPT"
                            assert routing_kwargs["categorization_result"] == categorization_payload
                            mock_prompt.assert_called_once_with("docx")


class TestModelSelectionType:
    """
    Test that model selection type is correctly set.
    """

    @pytest.mark.asyncio
    async def test_manual_mode_sets_selection_type_1(self, streaming_service):
        """
        Test that manual mode sets model_selection_type to 1.
        """
        with patch.object(streaming_service.uuid_service, 'decode_uuid', return_value='uuid'):
            with patch.object(streaming_service.query_categorization_service, 'categorize_and_rank_query', new_callable=AsyncMock, return_value={
                "type": "success",
                "query_category": "general",
                "rank": 50
            }):
                with patch.object(streaming_service.ai_routing_service, 'generate_content_stream', new_callable=AsyncMock, return_value={
                    "stream": AsyncMock(),
                    "query_category": "general",
                    "selected_provider": "Claude",
                    "selected_model": "Claude 4",
                    "rank": 50
                }):
                    with patch.object(streaming_service.user_repo, 'get_user_by_email', return_value=Mock(id=2)):
                        with patch.object(streaming_service.message_service, 'create_message', return_value={"success": True, "data": {"message": {"id": 123}}}):
                                with patch.object(streaming_service.query_usage_service, 'create_query_usage_record') as mock_usage:
                                    async for chunk in streaming_service._handle_manual_mode(
                                        user_query="test",
                                        user_id=1,
                                        conversation_uuid="uuid",
                                        conversation_original_uuid="orig-uuid",
                                        user_message_uuid="message-uuid",
                                        user_message_data={"id": 1, "uuid": "message-uuid"},
                                        ai_model_uuid="model-uuid"
                                    ):
                                        pass
                                    
                                    assert mock_usage.called
                                    call_kwargs = mock_usage.call_args[1]
                                    assert call_kwargs['model_selection_type'] == 1
                                    assert 'selected_model_uuid' in call_kwargs

    @pytest.mark.asyncio
    async def test_auto_mode_sets_selection_type_0(self, streaming_service):
        """
        Test that auto mode sets model_selection_type to 0.
        """
        with patch.object(streaming_service.ai_routing_service, 'generate_content_stream', new_callable=AsyncMock, return_value={
            "type": "low_rank_direct_answer",
            "content": "Answer",
            "query_category": "general",
            "selected_provider": "DeepSeek",
            "selected_model": "deepseek-chat",
            "rank": 20
        }):
            with patch.object(streaming_service.query_categorization_service, 'get_default_deepseek_model', return_value={
                "provider_name": "DeepSeek",
                "model_name": "deepseek-chat"
            }):
                with patch.object(streaming_service.user_repo, 'get_user_by_email', return_value=Mock(id=2)):
                    with patch.object(streaming_service.message_service, 'create_message', return_value={"success": True, "data": {"message": {"id": 123}}}):
                        with patch.object(streaming_service.query_usage_service, 'create_query_usage_record') as mock_usage:
                            async for chunk in streaming_service._handle_low_rank_query(
                                result={"content": "Answer", "query_category": "general", "rank": 20},
                                user_id=1,
                                conversation_uuid="uuid",
                                conversation_original_uuid="orig-uuid",
                                user_message_uuid="message-uuid",
                                user_message_data={"id": 1, "uuid": "message-uuid"},
                                selected_provider="DeepSeek",
                                selected_model="deepseek-chat",
                                query_category="general",
                                rank=20
                            ):
                                pass
                            
                            assert mock_usage.called
                            call_kwargs = mock_usage.call_args[1]
                            assert call_kwargs['model_selection_type'] == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

