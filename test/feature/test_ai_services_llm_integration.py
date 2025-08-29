"""
Integration tests for AI Services with LLM Service
Tests the integration between AI services and the new LLM service
"""

import pytest
from unittest.mock import Mock, patch, AsyncMock
from typing import Dict, Any, List

from app.services.claude_service import ClaudeService
from app.services.openai_service import OpenAIService
from app.services.deepseek_service import DeepSeekService
from app.services.gemini_service import GeminiService
from app.services.llm_service import LLMService
from app.constants.token_constants import DEFAULT_TEMPERATURE
from app.constants.error_types import (
    ERROR_INVALID_MODEL,
    ERROR_AI_API_KEY_NOT_CONFIGURED,
    ERROR_EMPTY_QUERY_PROVIDED,
    ERROR_AI_REQUEST_FAILED
)
from app.constants.error_messages import ERROR_MESSAGES


class TestAIServicesLLMIntegration:
    """Integration tests for AI services with LLM service"""

    @pytest.fixture
    def mock_settings(self):
        """Mock settings with API keys"""
        with patch('app.services.llm_service.settings') as mock_settings:
            mock_settings.openai_api_key = "test_openai_key"
            mock_settings.anthropic_api_key = "test_anthropic_key"
            mock_settings.google_api_key = "test_gemini_key"
            mock_settings.deepseek_api_key = "test_deepseek_key"
            yield mock_settings

    @pytest.fixture
    def mock_llm(self):
        """Mock llm package"""
        with patch('app.services.llm_service.llm') as mock_llm:
            yield mock_llm

    @pytest.fixture
    def claude_service(self, mock_settings, mock_llm):
        """Create Claude service instance"""
        return ClaudeService()

    @pytest.fixture
    def openai_service(self, mock_settings, mock_llm):
        """Create OpenAI service instance"""
        return OpenAIService()

    @pytest.fixture
    def deepseek_service(self, mock_settings, mock_llm):
        """Create DeepSeek service instance"""
        return DeepSeekService()

    @pytest.fixture
    def gemini_service(self, mock_settings, mock_llm):
        """Create Gemini service instance"""
        return GeminiService()

    def test_services_use_llm_service(self, claude_service, openai_service, 
                                    deepseek_service, gemini_service):
        """Test that all services use LLM service"""
        assert hasattr(claude_service, 'llm_service')
        assert isinstance(claude_service.llm_service, LLMService)
        assert claude_service.provider == "Claude"
        
        assert hasattr(openai_service, 'llm_service')
        assert isinstance(openai_service.llm_service, LLMService)
        assert openai_service.provider == "OpenAI"
        
        assert hasattr(deepseek_service, 'llm_service')
        assert isinstance(deepseek_service.llm_service, LLMService)
        assert deepseek_service.provider == "DeepSeek"
        
        assert hasattr(gemini_service, 'llm_service')
        assert isinstance(gemini_service.llm_service, LLMService)
        assert gemini_service.provider == "Gemini"

    @pytest.mark.asyncio
    async def test_claude_service_generate_content(self, claude_service, mock_llm):
        """Test Claude service content generation with LLM service"""
        # Mock the LLM response
        mock_response = Mock()
        mock_response.response = "Claude generated content"
        mock_response.usage = Mock()
        mock_response.usage.input_tokens = 15
        mock_response.usage.output_tokens = 8
        
        mock_model = AsyncMock()
        mock_model.acomplete.return_value = mock_response
        mock_llm.get_model.return_value = mock_model
        
        result = await claude_service.generate_content(
            user_query="Test query for Claude",
            model_name="Claude Sonnet 4"
        )
        
        assert "error" not in result
        assert result["content"] == "Claude generated content"
        assert result["model_used"] == "Claude Sonnet 4"
        assert result["input_tokens"] == 15
        assert result["output_tokens"] == 8
        assert result["total_tokens"] == 23

    @pytest.mark.asyncio
    async def test_openai_service_generate_content(self, openai_service, mock_llm):
        """Test OpenAI service content generation with LLM service"""
        # Mock the LLM response
        mock_response = Mock()
        mock_response.response = "OpenAI generated content"
        mock_response.usage = Mock()
        mock_response.usage.prompt_tokens = 12
        mock_response.usage.completion_tokens = 6
        mock_response.usage.total_tokens = 18
        
        mock_model = AsyncMock()
        mock_model.acomplete.return_value = mock_response
        mock_llm.get_model.return_value = mock_model
        
        result = await openai_service.generate_content(
            user_query="Test query for OpenAI",
            model_name="GPT-4o"
        )
        
        assert "error" not in result
        assert result["content"] == "OpenAI generated content"
        assert result["model_used"] == "GPT-4o"
        assert result["input_tokens"] == 12
        assert result["output_tokens"] == 6
        assert result["total_tokens"] == 18

    @pytest.mark.asyncio
    async def test_deepseek_service_generate_content(self, deepseek_service, mock_llm):
        """Test DeepSeek service content generation with LLM service"""
        # Mock the LLM response
        mock_response = Mock()
        mock_response.response = "DeepSeek generated content"
        mock_response.usage = Mock()
        mock_response.usage.prompt_tokens = 10
        mock_response.usage.completion_tokens = 5
        mock_response.usage.total_tokens = 15
        
        mock_model = AsyncMock()
        mock_model.acomplete.return_value = mock_response
        mock_llm.get_model.return_value = mock_model
        
        result = await deepseek_service.generate_content(
            user_query="Test query for DeepSeek",
            model_name="DeepSeek-Chat (V3-0324)"
        )
        
        assert "error" not in result
        assert result["content"] == "DeepSeek generated content"
        assert result["model_used"] == "DeepSeek-Chat (V3-0324)"
        assert result["input_tokens"] == 10
        assert result["output_tokens"] == 5
        assert result["total_tokens"] == 15

    @pytest.mark.asyncio
    async def test_gemini_service_generate_content(self, gemini_service, mock_llm):
        """Test Gemini service content generation with LLM service"""
        # Mock the LLM response
        mock_response = Mock()
        mock_response.response = "Gemini generated content"
        mock_response.usage = Mock()
        mock_response.usage.prompt_tokens = 8
        mock_response.usage.completion_tokens = 4
        mock_response.usage.total_tokens = 12
        
        mock_model = AsyncMock()
        mock_model.acomplete.return_value = mock_response
        mock_llm.get_model.return_value = mock_model
        
        result = await gemini_service.generate_content(
            user_query="Test query for Gemini",
            model_name="Gemini 2.5 Pro"
        )
        
        assert "error" not in result
        assert result["content"] == "Gemini generated content"
        assert result["model_used"] == "Gemini 2.5 Pro"
        assert result["input_tokens"] == 8
        assert result["output_tokens"] == 4
        assert result["total_tokens"] == 12

    @pytest.mark.asyncio
    async def test_services_with_context_messages(self, claude_service, mock_llm):
        """Test AI services with context messages"""
        # Mock the LLM response
        mock_response = Mock()
        mock_response.response = "Response with context"
        mock_response.usage = Mock()
        mock_response.usage.input_tokens = 20
        mock_response.usage.output_tokens = 10
        
        mock_model = AsyncMock()
        mock_model.acomplete.return_value = mock_response
        mock_llm.get_model.return_value = mock_model
        
        context_messages = [
            {"role": "user", "content": "Previous question"},
            {"role": "assistant", "content": "Previous answer"}
        ]
        
        result = await claude_service.generate_content(
            user_query="New question",
            model_name="Claude Sonnet 4",
            context_messages=context_messages
        )
        
        assert "error" not in result
        assert result["content"] == "Response with context"
        
        # Verify context was passed to LLM service
        call_args = mock_model.acomplete.call_args
        messages = call_args[1]["messages"]
        assert len(messages) == 3
        assert messages[0]["role"] == "user"
        assert messages[0]["content"] == "Previous question"
        assert messages[1]["role"] == "assistant"
        assert messages[1]["content"] == "Previous answer"
        assert messages[2]["role"] == "user"
        assert messages[2]["content"] == "New question"

    @pytest.mark.asyncio
    async def test_services_with_system_prompt(self, openai_service, mock_llm):
        """Test AI services with system prompt"""
        # Mock the LLM response
        mock_response = Mock()
        mock_response.response = "Response with system prompt"
        mock_response.usage = Mock()
        mock_response.usage.prompt_tokens = 25
        mock_response.usage.completion_tokens = 12
        
        mock_model = AsyncMock()
        mock_model.acomplete.return_value = mock_response
        mock_llm.get_model.return_value = mock_model
        
        result = await openai_service.generate_content(
            user_query="User question",
            model_name="GPT-4o",
            system_prompt="You are a helpful assistant."
        )
        
        assert "error" not in result
        assert result["content"] == "Response with system prompt"
        
        # Verify system prompt was included
        call_args = mock_model.acomplete.call_args
        messages = call_args[1]["messages"]
        assert len(messages) == 2
        assert messages[0]["role"] == "system"
        assert messages[0]["content"] == "You are a helpful assistant."
        assert messages[1]["role"] == "user"
        assert messages[1]["content"] == "User question"

    @pytest.mark.asyncio
    async def test_services_with_custom_max_tokens(self, deepseek_service, mock_llm):
        """Test AI services with custom max tokens"""
        # Mock the LLM response
        mock_response = Mock()
        mock_response.response = "Response with custom tokens"
        mock_response.usage = Mock()
        mock_response.usage.prompt_tokens = 15
        mock_response.usage.completion_tokens = 7
        
        mock_model = AsyncMock()
        mock_model.acomplete.return_value = mock_response
        mock_llm.get_model.return_value = mock_model
        
        result = await deepseek_service.generate_content(
            user_query="Test query",
            model_name="DeepSeek-Chat (V3-0324)",
            max_tokens=2000
        )
        
        assert "error" not in result
        assert result["content"] == "Response with custom tokens"
        
        # Verify custom max tokens was used
        call_args = mock_model.acomplete.call_args
        assert call_args[1]["max_tokens"] == 2000

    @pytest.mark.asyncio
    async def test_services_with_custom_temperature(self, gemini_service, mock_llm):
        """Test AI services with custom temperature"""
        # Mock the LLM response
        mock_response = Mock()
        mock_response.response = "Response with custom temperature"
        mock_response.usage = Mock()
        mock_response.usage.prompt_tokens = 10
        mock_response.usage.completion_tokens = 5
        
        mock_model = AsyncMock()
        mock_model.acomplete.return_value = mock_response
        mock_llm.get_model.return_value = mock_model
        
        result = await gemini_service.generate_content(
            user_query="Test query",
            model_name="Gemini 2.5 Pro",
            temperature=0.9
        )
        
        assert "error" not in result
        assert result["content"] == "Response with custom temperature"
        
        # Verify custom temperature was used
        call_args = mock_model.acomplete.call_args
        assert call_args[1]["temperature"] == 0.9

    @pytest.mark.asyncio
    async def test_services_fallback_functionality(self, claude_service, mock_llm):
        """Test AI services fallback functionality"""
        # Mock first call to fail
        mock_model1 = AsyncMock()
        mock_model1.acomplete.side_effect = Exception("Primary model failed")
        
        # Mock second call to succeed
        mock_response = Mock()
        mock_response.response = "Fallback response"
        mock_response.usage = Mock()
        mock_response.usage.input_tokens = 10
        mock_response.usage.output_tokens = 5
        
        mock_model2 = AsyncMock()
        mock_model2.acomplete.return_value = mock_response
        
        # Configure mock to return different models
        mock_llm.get_model.side_effect = [mock_model1, mock_model2]
        
        result = await claude_service.generate_with_fallback(
            user_query="Test query",
            primary_model="Claude Opus 4",
            fallback_model="Claude Haiku 3.5"
        )
        
        assert "error" not in result
        assert result["content"] == "Fallback response"
        assert result["used_fallback"] is True
        assert result["fallback_model"] == "Claude Haiku 3.5"

    @pytest.mark.asyncio
    async def test_services_error_handling(self, openai_service, mock_llm):
        """Test AI services error handling"""
        # Mock API error
        mock_model = AsyncMock()
        mock_model.acomplete.side_effect = Exception("API Error")
        mock_llm.get_model.return_value = mock_model
        
        result = await openai_service.generate_content(
            user_query="Test query",
            model_name="GPT-4o"
        )
        
        assert "error" in result
        assert result["error"] == ERROR_MESSAGES[ERROR_AI_REQUEST_FAILED]
        assert result["content"] is None
        assert result["model_used"] == "GPT-4o"

    @pytest.mark.asyncio
    async def test_services_empty_query_handling(self, deepseek_service):
        """Test AI services empty query handling"""
        result = await deepseek_service.generate_content(
            user_query="",
            model_name="DeepSeek-Chat (V3-0324)"
        )
        
        assert "error" in result
        assert result["error"] == ERROR_MESSAGES[ERROR_EMPTY_QUERY_PROVIDED]
        assert result["content"] is None

    @pytest.mark.asyncio
    async def test_services_invalid_model_handling(self, gemini_service):
        """Test AI services invalid model handling"""
        result = await gemini_service.generate_content(
            user_query="Test query",
            model_name="Invalid Model"
        )
        
        assert "error" in result
        assert result["error"] == ERROR_MESSAGES[ERROR_INVALID_MODEL]
        assert result["content"] is None

    def test_services_model_validation(self, claude_service, openai_service, 
                                     deepseek_service, gemini_service):
        """Test AI services model validation"""
        # Test valid models
        assert claude_service._validate_model("Claude Sonnet 4") is True
        assert openai_service._validate_model("GPT-4o") is True
        assert deepseek_service._validate_model("DeepSeek-Chat (V3-0324)") is True
        assert gemini_service._validate_model("Gemini 2.5 Pro") is True
        
        # Test invalid models
        assert claude_service._validate_model("Invalid Model") is False
        assert openai_service._validate_model("Invalid Model") is False
        assert deepseek_service._validate_model("Invalid Model") is False
        assert gemini_service._validate_model("Invalid Model") is False

    def test_services_model_mapping(self, claude_service, openai_service, 
                                  deepseek_service, gemini_service):
        """Test AI services model mapping"""
        # Test valid mappings
        assert claude_service._get_model_mapping("Claude Sonnet 4") == "claude-3-5-sonnet-20241022"
        assert openai_service._get_model_mapping("GPT-4o") == "gpt-4o"
        assert deepseek_service._get_model_mapping("DeepSeek-Chat (V3-0324)") == "deepseek-chat"
        assert gemini_service._get_model_mapping("Gemini 2.5 Pro") == "gemini-2.5-pro"
        
        # Test default mappings for invalid models
        assert claude_service._get_model_mapping("Invalid Model") == "Claude Sonnet 4"
        assert openai_service._get_model_mapping("Invalid Model") == "GPT-4o"
        assert deepseek_service._get_model_mapping("Invalid Model") == "DeepSeek-Chat (V3-0324)"
        assert gemini_service._get_model_mapping("Invalid Model") == "Gemini 2.5 Pro"

    def test_services_get_available_models(self, claude_service, openai_service, 
                                         deepseek_service, gemini_service):
        """Test AI services get available models"""
        # Test that all services return model lists
        claude_models = claude_service.get_available_models()
        openai_models = openai_service.get_available_models()
        deepseek_models = deepseek_service.get_available_models()
        gemini_models = gemini_service.get_available_models()
        
        assert len(claude_models) > 0
        assert len(openai_models) > 0
        assert len(deepseek_models) > 0
        assert len(gemini_models) > 0
        
        # Test that models contain expected fields
        for model in claude_models + openai_models + deepseek_models + gemini_models:
            assert "model_name" in model
            assert "api_model_name" in model
            assert "provider" in model
            assert "capability" in model

    def test_services_get_model_info(self, claude_service, openai_service, 
                                   deepseek_service, gemini_service):
        """Test AI services get model info"""
        # Test valid model info
        claude_info = claude_service.get_model_info("Claude Sonnet 4")
        openai_info = openai_service.get_model_info("GPT-4o")
        deepseek_info = deepseek_service.get_model_info("DeepSeek-Chat (V3-0324)")
        gemini_info = gemini_service.get_model_info("Gemini 2.5 Pro")
        
        assert claude_info is not None
        assert openai_info is not None
        assert deepseek_info is not None
        assert gemini_info is not None
        
        assert claude_info["model_name"] == "Claude Sonnet 4"
        assert openai_info["model_name"] == "GPT-4o"
        assert deepseek_info["model_name"] == "DeepSeek-Chat (V3-0324)"
        assert gemini_info["model_name"] == "Gemini 2.5 Pro"
        
        # Test invalid model info
        assert claude_service.get_model_info("Invalid Model") is None
        assert openai_service.get_model_info("Invalid Model") is None
        assert deepseek_service.get_model_info("Invalid Model") is None
        assert gemini_service.get_model_info("Invalid Model") is None

    @pytest.mark.asyncio
    async def test_services_backward_compatibility(self, claude_service, mock_llm):
        """Test AI services backward compatibility"""
        # Mock the LLM response
        mock_response = Mock()
        mock_response.response = "Backward compatible response"
        mock_response.usage = Mock()
        mock_response.usage.input_tokens = 10
        mock_response.usage.output_tokens = 5
        
        mock_model = AsyncMock()
        mock_model.acomplete.return_value = mock_response
        mock_llm.get_model.return_value = mock_model
        
        # Test old method signature still works
        result = await claude_service.generate_content(
            user_query="Test query",
            model_name="Claude Sonnet 4",
            max_tokens=4000,  # Old default
            temperature=0.7   # Old default
        )
        
        assert "error" not in result
        assert result["content"] == "Backward compatible response"
        
        # Verify old defaults were used
        call_args = mock_model.acomplete.call_args
        assert call_args[1]["max_tokens"] == 4000
        assert call_args[1]["temperature"] == 0.7
