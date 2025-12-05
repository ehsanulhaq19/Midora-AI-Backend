"""
Feature tests for Local LLM API
Tests the /local-llm-stream endpoint functionality
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi.testclient import TestClient
from app.main import app
from app.services.auth_service import AuthService
from app.services.local_llm_service import LocalLLMService

client = TestClient(app)


@pytest.fixture
def mock_auth_token(mock_user):
    """
    Create mock authentication token
    """
    auth_service = AuthService(None)
    token = auth_service.create_access_token({"sub": str(mock_user["id"]), "email": mock_user["email"]})
    return token


@pytest.fixture
def mock_stream_response():
    """
    Mock streaming response
    """
    async def mock_stream():
        chunks = ["Hello", " ", "World", "!"]
        for chunk in chunks:
            yield chunk
    
    return {
        "stream": mock_stream(),
        "model_used": "DeepSeek-Reasoner (R1)",
        "provider": "deepseek",
        "error": None
    }


@pytest.mark.asyncio
async def test_local_llm_stream_success(mock_auth_token, mock_stream_response):
    """
    Test successful local LLM stream API call
    """
    with patch('app.routes.v1.ai_content.LocalLLMService') as mock_service_class:
        mock_service = MagicMock()
        mock_service.generate_stream_response = AsyncMock(return_value=mock_stream_response)
        mock_service_class.return_value = mock_service
        
        response = client.post(
            "/api/v1/ai-content/local-llm-stream",
            json={"query": "What is Python?"},
            headers={"Authorization": f"Bearer {mock_auth_token}"}
        )
        
        assert response.status_code == 200
        assert response.headers["content-type"] == "text/event-stream; charset=utf-8"


@pytest.mark.asyncio
async def test_local_llm_stream_invalid_token():
    """
    Test local LLM stream API with invalid token
    """
    response = client.post(
        "/api/v1/ai-content/local-llm-stream",
        json={"query": "What is Python?"},
        headers={"Authorization": "Bearer invalid_token"}
    )
    
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_local_llm_stream_empty_query(mock_auth_token):
    """
    Test local LLM stream API with empty query
    """
    response = client.post(
        "/api/v1/ai-content/local-llm-stream",
        json={"query": ""},
        headers={"Authorization": f"Bearer {mock_auth_token}"}
    )
    
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_local_llm_stream_missing_query(mock_auth_token):
    """
    Test local LLM stream API with missing query field
    """
    response = client.post(
        "/api/v1/ai-content/local-llm-stream",
        json={},
        headers={"Authorization": f"Bearer {mock_auth_token}"}
    )
    
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_local_llm_stream_service_error(mock_auth_token):
    """
    Test local LLM stream API when service returns error
    """
    error_response = {
        "error": "API Error",
        "stream": None,
        "model_used": None,
        "provider": None
    }
    
    with patch('app.routes.v1.ai_content.LocalLLMService') as mock_service_class:
        mock_service = MagicMock()
        mock_service.generate_stream_response = AsyncMock(return_value=error_response)
        mock_service_class.return_value = mock_service
        
        response = client.post(
            "/api/v1/ai-content/local-llm-stream",
            json={"query": "Test query"},
            headers={"Authorization": f"Bearer {mock_auth_token}"}
        )
        
        assert response.status_code == 500


@pytest.mark.asyncio
async def test_local_llm_stream_no_stream(mock_auth_token):
    """
    Test local LLM stream API when service returns no stream
    """
    no_stream_response = {
        "error": None,
        "stream": None,
        "model_used": "DeepSeek-Reasoner (R1)",
        "provider": "deepseek"
    }
    
    with patch('app.routes.v1.ai_content.LocalLLMService') as mock_service_class:
        mock_service = MagicMock()
        mock_service.generate_stream_response = AsyncMock(return_value=no_stream_response)
        mock_service_class.return_value = mock_service
        
        response = client.post(
            "/api/v1/ai-content/local-llm-stream",
            json={"query": "Test query"},
            headers={"Authorization": f"Bearer {mock_auth_token}"}
        )
        
        assert response.status_code == 500

