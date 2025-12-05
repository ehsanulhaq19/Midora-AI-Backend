"""
Unit tests for Local LLM Service
Tests local LLM service functionality with streaming support
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.services.local_llm_service import LocalLLMService
from app.constants.error_types import ERROR_EMPTY_QUERY_PROVIDED, ERROR_AI_PROVIDER_ERROR
from app.constants.error_messages import ERROR_MESSAGES


@pytest.fixture
def local_llm_service():
    """
    Create LocalLLMService instance for testing
    """
    return LocalLLMService()


@pytest.fixture
def local_llm_service_with_db(mock_db_session):
    """
    Create LocalLLMService instance with database session for testing
    """
    return LocalLLMService(db_session=mock_db_session)


@pytest.fixture
def mock_deepseek_stream_response():
    """
    Mock DeepSeek streaming response
    """
    async def mock_stream():
        chunks = ["Hello", " ", "World", "!"]
        for chunk in chunks:
            yield chunk
    
    return {
        "stream": mock_stream(),
        "model_used": "DeepSeek-Reasoner (R1)",
        "provider": "DeepSeek",
        "error": None
    }


@pytest.mark.asyncio
async def test_generate_stream_response_success(local_llm_service, mock_deepseek_stream_response):
    """
    Test successful stream response generation with DeepSeek
    """
    with patch.object(local_llm_service.deepseek_service, 'generate_content_stream', new_callable=AsyncMock) as mock_generate:
        mock_generate.return_value = mock_deepseek_stream_response
        
        result = await local_llm_service.generate_stream_response(
            query="What is Python?"
        )
        
        assert result.get("error") is None
        assert result.get("stream") is not None
        assert result.get("model_used") == "DeepSeek-Reasoner (R1)"
        assert result.get("provider") == "deepseek"
        mock_generate.assert_called_once()


@pytest.mark.asyncio
async def test_generate_stream_response_empty_query(local_llm_service):
    """
    Test stream response generation with empty query
    """
    result = await local_llm_service.generate_stream_response(query="")
    
    assert result.get("error") is not None
    assert result.get("stream") is None
    assert ERROR_EMPTY_QUERY_PROVIDED in result.get("error", "")


@pytest.mark.asyncio
async def test_generate_stream_response_with_provider(local_llm_service, mock_deepseek_stream_response):
    """
    Test stream response generation with specific provider
    """
    with patch.object(local_llm_service.deepseek_service, 'generate_content_stream', new_callable=AsyncMock) as mock_generate:
        mock_generate.return_value = mock_deepseek_stream_response
        
        result = await local_llm_service.generate_stream_response(
            query="Test query",
            provider="deepseek"
        )
        
        assert result.get("error") is None
        assert result.get("stream") is not None
        mock_generate.assert_called_once()


@pytest.mark.asyncio
async def test_generate_stream_response_with_custom_model(local_llm_service, mock_deepseek_stream_response):
    """
    Test stream response generation with custom model name
    """
    with patch.object(local_llm_service.deepseek_service, 'generate_content_stream', new_callable=AsyncMock) as mock_generate:
        mock_generate.return_value = mock_deepseek_stream_response
        
        result = await local_llm_service.generate_stream_response(
            query="Test query",
            model_name="DeepSeek-Chat (V3)"
        )
        
        assert result.get("error") is None
        assert result.get("stream") is not None
        mock_generate.assert_called_once_with(
            user_query="Test query",
            model_name="DeepSeek-Chat (V3)",
            max_tokens=None,
            temperature=0.7,
            system_prompt=None
        )


@pytest.mark.asyncio
async def test_generate_stream_response_deepseek_error(local_llm_service):
    """
    Test stream response generation when DeepSeek service returns error
    """
    error_response = {
        "error": "API Error",
        "stream": None,
        "model_used": "DeepSeek-Reasoner (R1)",
        "provider": "DeepSeek"
    }
    
    with patch.object(local_llm_service.deepseek_service, 'generate_content_stream', new_callable=AsyncMock) as mock_generate:
        mock_generate.return_value = error_response
        
        result = await local_llm_service.generate_stream_response(
            query="Test query"
        )
        
        assert result.get("error") is not None
        assert result.get("stream") is None


@pytest.mark.asyncio
async def test_generate_stream_response_unsupported_provider(local_llm_service):
    """
    Test stream response generation with unsupported provider
    """
    result = await local_llm_service.generate_stream_response(
        query="Test query",
        provider="unsupported"
    )
    
    assert result.get("error") is not None
    assert "Unsupported provider" in result.get("error", "")


@pytest.mark.asyncio
async def test_generate_stream_response_exception_handling(local_llm_service):
    """
    Test exception handling in stream response generation
    """
    with patch.object(local_llm_service.deepseek_service, 'generate_content_stream', new_callable=AsyncMock) as mock_generate:
        mock_generate.side_effect = Exception("Unexpected error")
        
        result = await local_llm_service.generate_stream_response(
            query="Test query"
        )
        
        assert result.get("error") is not None
        assert result.get("stream") is None


@pytest.mark.asyncio
async def test_generate_stream_response_with_parameters(local_llm_service, mock_deepseek_stream_response):
    """
    Test stream response generation with all parameters
    """
    with patch.object(local_llm_service.deepseek_service, 'generate_content_stream', new_callable=AsyncMock) as mock_generate:
        mock_generate.return_value = mock_deepseek_stream_response
        
        result = await local_llm_service.generate_stream_response(
            query="Test query",
            provider="deepseek",
            model_name="DeepSeek-Reasoner (R1)",
            max_tokens=1000,
            temperature=0.8,
            system_prompt="You are a helpful assistant"
        )
        
        assert result.get("error") is None
        assert result.get("stream") is not None
        mock_generate.assert_called_once_with(
            user_query="Test query",
            model_name="DeepSeek-Reasoner (R1)",
            max_tokens=1000,
            temperature=0.8,
            system_prompt="You are a helpful assistant"
        )

