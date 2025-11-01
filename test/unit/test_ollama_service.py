"""
Unit tests for Ollama Service
Tests local model generation functionality using Ollama
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.services.ollama_service import OllamaService
from app.constants.error_types import (
    ERROR_EMPTY_QUERY_PROVIDED,
    ERROR_AI_MODEL_NOT_FOUND
)


@pytest.fixture
def ollama_service():
    """Create OllamaService instance for testing"""
    return OllamaService()


@pytest.fixture
def mock_httpx_response():
    """Mock httpx response"""
    response = MagicMock()
    response.status_code = 200
    response.json.return_value = {
        "message": {
            "content": "Test response",
            "role": "assistant"
        }
    }
    return response


@pytest.fixture
def mock_httpx_stream_response():
    """Mock httpx stream response"""
    response = MagicMock()
    response.status_code = 200
    
    async def aiter_lines():
        lines = [
            '{"message": {"content": "Hello"}, "done": false}',
            '{"message": {"content": " World"}, "done": false}',
            '{"message": {"content": "!"}, "done": true}'
        ]
        for line in lines:
            yield line
    
    response.aiter_lines = aiter_lines
    return response


@pytest.mark.asyncio
async def test_generate_content_success(ollama_service, mock_httpx_response):
    """Test successful content generation"""
    with patch.object(ollama_service, 'check_model_exists', return_value=True):
        with patch('httpx.AsyncClient') as mock_client:
            mock_client_instance = AsyncMock()
            mock_client_instance.post.return_value = mock_httpx_response
            mock_client.return_value.__aenter__.return_value = mock_client_instance
            
            result = await ollama_service.generate_content(
                user_query="Test query",
                model_name="test-model"
            )
            
            assert result.get("error") is None
            assert result.get("content") == "Test response"
            assert result.get("model_used") == "test-model"


@pytest.mark.asyncio
async def test_generate_content_empty_query(ollama_service):
    """Test content generation with empty query"""
    result = await ollama_service.generate_content(
        user_query="",
        model_name="test-model"
    )
    
    assert result.get("error") is not None
    assert result.get("content") is None


@pytest.mark.asyncio
async def test_generate_content_model_not_found(ollama_service):
    """Test content generation with non-existent model"""
    with patch.object(ollama_service, 'check_model_exists', return_value=False):
        result = await ollama_service.generate_content(
            user_query="Test query",
            model_name="non-existent-model"
        )
        
        assert result.get("error") is not None
        assert result.get("content") is None


@pytest.mark.asyncio
async def test_generate_content_stream_success(ollama_service, mock_httpx_stream_response):
    """Test successful streaming content generation"""
    with patch.object(ollama_service, 'check_model_exists', return_value=True):
        with patch('httpx.AsyncClient') as mock_client:
            mock_client_instance = AsyncMock()
            mock_client_instance.stream.return_value.__aenter__.return_value = mock_httpx_stream_response
            mock_client.return_value.__aenter__.return_value = mock_client_instance
            
            result = await ollama_service.generate_content_stream(
                user_query="Test query",
                model_name="test-model"
            )
            
            assert result.get("error") is None
            assert result.get("stream") is not None
            assert result.get("model_used") == "test-model"
            
            chunks = []
            async for chunk in result.get("stream"):
                chunks.append(chunk)
            
            assert len(chunks) > 0
            assert "Hello" in chunks[0] or "Hello" in "".join(chunks)


@pytest.mark.asyncio
async def test_generate_content_stream_empty_query(ollama_service):
    """Test streaming with empty query"""
    result = await ollama_service.generate_content_stream(
        user_query="",
        model_name="test-model"
    )
    
    assert result.get("error") is not None
    assert result.get("stream") is None


@pytest.mark.asyncio
async def test_generate_content_stream_model_not_found(ollama_service):
    """Test streaming with non-existent model"""
    with patch.object(ollama_service, 'check_model_exists', return_value=False):
        result = await ollama_service.generate_content_stream(
            user_query="Test query",
            model_name="non-existent-model"
        )
        
        assert result.get("error") is not None
        assert result.get("stream") is not None
        
        async for chunk in result.get("stream"):
            assert "not found" in chunk.lower() or "error" in chunk.lower()
            break


@pytest.mark.asyncio
async def test_check_model_exists_success(ollama_service):
    """Test successful model existence check"""
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "models": [
            {"name": "test-model", "size": 1000},
            {"name": "other-model", "size": 2000}
        ]
    }
    
    with patch('httpx.AsyncClient') as mock_client:
        mock_client_instance = AsyncMock()
        mock_client_instance.get.return_value = mock_response
        mock_client.return_value.__aenter__.return_value = mock_client_instance
        
        exists = await ollama_service.check_model_exists("test-model")
        assert exists is True
        
        exists = await ollama_service.check_model_exists("non-existent")
        assert exists is False


@pytest.mark.asyncio
async def test_check_model_exists_failure(ollama_service):
    """Test model existence check failure"""
    mock_response = MagicMock()
    mock_response.status_code = 500
    
    with patch('httpx.AsyncClient') as mock_client:
        mock_client_instance = AsyncMock()
        mock_client_instance.get.return_value = mock_response
        mock_client.return_value.__aenter__.return_value = mock_client_instance
        
        exists = await ollama_service.check_model_exists("test-model")
        assert exists is False


@pytest.mark.asyncio
async def test_list_models_success(ollama_service):
    """Test successful model listing"""
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "models": [
            {"name": "model1", "size": 1000},
            {"name": "model2", "size": 2000}
        ]
    }
    
    with patch('httpx.AsyncClient') as mock_client:
        mock_client_instance = AsyncMock()
        mock_client_instance.get.return_value = mock_response
        mock_client.return_value.__aenter__.return_value = mock_client_instance
        
        models = await ollama_service.list_models()
        assert len(models) == 2
        assert models[0]["name"] == "model1"


@pytest.mark.asyncio
async def test_generate_content_with_max_tokens(ollama_service, mock_httpx_response):
    """Test content generation with max_tokens parameter"""
    with patch.object(ollama_service, 'check_model_exists', return_value=True):
        with patch('httpx.AsyncClient') as mock_client:
            mock_client_instance = AsyncMock()
            mock_client_instance.post.return_value = mock_httpx_response
            mock_client.return_value.__aenter__.return_value = mock_client_instance
            
            result = await ollama_service.generate_content(
                user_query="Test query",
                model_name="test-model",
                max_tokens=100
            )
            
            assert result.get("error") is None
            call_args = mock_client_instance.post.call_args
            payload = call_args[1]["json"]
            assert payload["options"]["num_predict"] == 100


@pytest.mark.asyncio
async def test_generate_content_with_temperature(ollama_service, mock_httpx_response):
    """Test content generation with temperature parameter"""
    with patch.object(ollama_service, 'check_model_exists', return_value=True):
        with patch('httpx.AsyncClient') as mock_client:
            mock_client_instance = AsyncMock()
            mock_client_instance.post.return_value = mock_httpx_response
            mock_client.return_value.__aenter__.return_value = mock_client_instance
            
            result = await ollama_service.generate_content(
                user_query="Test query",
                model_name="test-model",
                temperature=0.9
            )
            
            assert result.get("error") is None
            call_args = mock_client_instance.post.call_args
            payload = call_args[1]["json"]
            assert payload["options"]["temperature"] == 0.9


@pytest.mark.asyncio
async def test_generate_content_with_context_messages(ollama_service, mock_httpx_response):
    """Test content generation with context messages"""
    with patch.object(ollama_service, 'check_model_exists', return_value=True):
        with patch('httpx.AsyncClient') as mock_client:
            mock_client_instance = AsyncMock()
            mock_client_instance.post.return_value = mock_httpx_response
            mock_client.return_value.__aenter__.return_value = mock_client_instance
            
            context_messages = [
                {"role": "user", "content": "Previous message"},
                {"role": "assistant", "content": "Previous response"}
            ]
            
            result = await ollama_service.generate_content(
                user_query="New query",
                model_name="test-model",
                context_messages=context_messages
            )
            
            assert result.get("error") is None
            call_args = mock_client_instance.post.call_args
            payload = call_args[1]["json"]
            assert len(payload["messages"]) == 3
            assert payload["messages"][0]["role"] == "user"
            assert payload["messages"][0]["content"] == "Previous message"

