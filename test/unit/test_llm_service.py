"""
Unit tests for LLM Service
Tests the unified LLM service functionality
"""

import pytest
from unittest.mock import Mock, patch, AsyncMock
from typing import Dict, Any, List

from app.services.llm_service import LLMService
from app.constants.token_constants import DEFAULT_TEMPERATURE
from app.constants.error_types import (
    ERROR_INVALID_MODEL,
    ERROR_AI_API_KEY_NOT_CONFIGURED,
    ERROR_EMPTY_QUERY_PROVIDED,
    ERROR_AI_REQUEST_FAILED
)
from app.constants.error_messages import ERROR_MESSAGES


class TestLLMService:
    """Test cases for LLMService"""

    @pytest.fixture
    def llm_service(self):
        """Create LLM service instance for testing"""
        return LLMService()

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

    def test_init_setup_llm_config(self, mock_settings, mock_llm):
        """Test LLM service initialization sets up configuration correctly"""
        service = LLMService()
        
        # Verify API keys are set
        mock_llm.set_key.assert_any_call("openai", "test_openai_key")
        mock_llm.set_key.assert_any_call("anthropic", "test_anthropic_key")
        mock_llm.set_key.assert_any_call("google", "test_gemini_key")
        mock_llm.set_key.assert_any_call("deepseek", "test_deepseek_key")

    def test_validate_model_valid(self, llm_service):
        """Test model validation with valid model"""
        # Test OpenAI model
        assert llm_service._validate_model("GPT-4o", "OpenAI") is True
        
        # Test Claude model
        assert llm_service._validate_model("Claude Sonnet 4", "Claude") is True
        
        # Test Gemini model
        assert llm_service._validate_model("Gemini 2.5 Pro", "Gemini") is True
        
        # Test DeepSeek model
        assert llm_service._validate_model("DeepSeek-Chat (V3-0324)", "DeepSeek") is True

    def test_validate_model_invalid(self, llm_service):
        """Test model validation with invalid model"""
        assert llm_service._validate_model("Invalid Model", "OpenAI") is False
        assert llm_service._validate_model("GPT-4o", "InvalidProvider") is False

    def test_get_model_mapping(self, llm_service):
        """Test model mapping functionality"""
        # Test OpenAI mapping
        assert llm_service._get_model_mapping("GPT-4o", "OpenAI") == "gpt-4o"
        
        # Test Claude mapping
        assert llm_service._get_model_mapping("Claude Sonnet 4", "Claude") == "claude-3-5-sonnet-20241022"
        
        # Test Gemini mapping
        assert llm_service._get_model_mapping("Gemini 2.5 Pro", "Gemini") == "gemini-2.5-pro"
        
        # Test DeepSeek mapping
        assert llm_service._get_model_mapping("DeepSeek-Chat (V3-0324)", "DeepSeek") == "deepseek-chat"

    def test_get_model_mapping_invalid(self, llm_service):
        """Test model mapping with invalid model"""
        assert llm_service._get_model_mapping("Invalid Model", "OpenAI") == "GPT-4o"  # Default
        assert llm_service._get_model_mapping("GPT-4o", "InvalidProvider") == ""

    def test_get_max_tokens_for_model(self, llm_service):
        """Test getting max tokens for specific models"""
        # Test OpenAI models
        assert llm_service._get_max_tokens_for_model("GPT-4o", "OpenAI") == 128000
        assert llm_service._get_max_tokens_for_model("GPT-4o Mini", "OpenAI") == 128000
        
        # Test Claude models
        assert llm_service._get_max_tokens_for_model("Claude Opus 4", "Claude") == 200000
        assert llm_service._get_max_tokens_for_model("Claude Sonnet 4", "Claude") == 200000
        
        # Test default for unknown model
        assert llm_service._get_max_tokens_for_model("Unknown Model", "OpenAI") == 4000

    def test_calculate_optimal_max_tokens_no_context(self, llm_service):
        """Test optimal token calculation without context"""
        tokens = llm_service._calculate_optimal_max_tokens("GPT-4o", "OpenAI")
        expected = int((128000 - 1000) * 0.8)  # (max_tokens - buffer) * ratio
        assert tokens == expected

    def test_calculate_optimal_max_tokens_with_context(self, llm_service):
        """Test optimal token calculation with context"""
        context_messages = [
            {"role": "user", "content": "This is a test message with some content"},
            {"role": "assistant", "content": "This is a response with some content"}
        ]
        
        tokens = llm_service._calculate_optimal_max_tokens("GPT-4o", "OpenAI", context_messages)
        
        # Calculate expected: (max_tokens - used_tokens - buffer) * ratio
        used_tokens = (len("This is a test message with some content") + 
                      len("This is a response with some content")) // 4
        expected = int((128000 - used_tokens - 1000) * 0.8)
        assert tokens == expected

    def test_calculate_optimal_max_tokens_minimum(self, llm_service):
        """Test optimal token calculation ensures minimum tokens"""
        # Create very long context to force minimum token calculation
        long_content = "x" * 200000  # Very long content
        context_messages = [{"role": "user", "content": long_content}]
        
        tokens = llm_service._calculate_optimal_max_tokens("GPT-4o", "OpenAI", context_messages)
        assert tokens == 1000  # Minimum tokens

    @pytest.mark.asyncio
    async def test_generate_content_success_openai(self, llm_service, mock_llm):
        """Test successful content generation with OpenAI"""
        # Mock the LLM response
        mock_response = Mock()
        mock_response.response = "Generated content"
        mock_response.usage = Mock()
        mock_response.usage.prompt_tokens = 10
        mock_response.usage.completion_tokens = 5
        mock_response.usage.total_tokens = 15
        
        mock_model = AsyncMock()
        mock_model.acomplete.return_value = mock_response
        mock_llm.get_model.return_value = mock_model
        
        result = await llm_service.generate_content(
            prompt="Test prompt",
            model_name="GPT-4o",
            provider="OpenAI"
        )
        
        assert "error" not in result
        assert result["choices"][0]["message"]["content"] == "Generated content"
        assert result["usage"]["prompt_tokens"] == 10
        assert result["usage"]["completion_tokens"] == 5
        assert result["usage"]["total_tokens"] == 15

    @pytest.mark.asyncio
    async def test_generate_content_success_claude(self, llm_service, mock_llm):
        """Test successful content generation with Claude"""
        # Mock the LLM response
        mock_response = Mock()
        mock_response.response = "Generated content"
        mock_response.usage = Mock()
        mock_response.usage.input_tokens = 10
        mock_response.usage.output_tokens = 5
        
        mock_model = AsyncMock()
        mock_model.acomplete.return_value = mock_response
        mock_llm.get_model.return_value = mock_model
        
        result = await llm_service.generate_content(
            prompt="Test prompt",
            model_name="Claude Sonnet 4",
            provider="Claude"
        )
        
        assert "error" not in result
        assert result["content"][0]["text"] == "Generated content"
        assert result["usage"]["input_tokens"] == 10
        assert result["usage"]["output_tokens"] == 5

    @pytest.mark.asyncio
    async def test_generate_content_success_gemini(self, llm_service, mock_llm):
        """Test successful content generation with Gemini"""
        # Mock the LLM response
        mock_response = Mock()
        mock_response.response = "Generated content"
        mock_response.usage = Mock()
        mock_response.usage.prompt_tokens = 10
        mock_response.usage.completion_tokens = 5
        mock_response.usage.total_tokens = 15
        
        mock_model = AsyncMock()
        mock_model.acomplete.return_value = mock_response
        mock_llm.get_model.return_value = mock_model
        
        result = await llm_service.generate_content(
            prompt="Test prompt",
            model_name="Gemini 2.5 Pro",
            provider="Gemini"
        )
        
        assert "error" not in result
        assert result["candidates"][0]["content"]["parts"][0]["text"] == "Generated content"
        assert result["usageMetadata"]["promptTokenCount"] == 10
        assert result["usageMetadata"]["candidatesTokenCount"] == 5
        assert result["usageMetadata"]["totalTokenCount"] == 15

    @pytest.mark.asyncio
    async def test_generate_content_empty_prompt(self, llm_service):
        """Test content generation with empty prompt"""
        result = await llm_service.generate_content(
            prompt="",
            model_name="GPT-4o",
            provider="OpenAI"
        )
        
        assert "error" in result
        assert result["error"] == ERROR_MESSAGES[ERROR_EMPTY_QUERY_PROVIDED]

    @pytest.mark.asyncio
    async def test_generate_content_invalid_model(self, llm_service):
        """Test content generation with invalid model"""
        result = await llm_service.generate_content(
            prompt="Test prompt",
            model_name="Invalid Model",
            provider="OpenAI"
        )
        
        assert "error" in result
        assert result["error"] == ERROR_MESSAGES[ERROR_INVALID_MODEL]

    @pytest.mark.asyncio
    async def test_generate_content_no_api_key(self, llm_service, mock_settings):
        """Test content generation without API key"""
        mock_settings.openai_api_key = None
        
        result = await llm_service.generate_content(
            prompt="Test prompt",
            model_name="GPT-4o",
            provider="OpenAI"
        )
        
        assert "error" in result
        assert result["error"] == ERROR_MESSAGES[ERROR_AI_API_KEY_NOT_CONFIGURED]

    @pytest.mark.asyncio
    async def test_generate_content_with_context(self, llm_service, mock_llm):
        """Test content generation with context messages"""
        # Mock the LLM response
        mock_response = Mock()
        mock_response.response = "Generated content"
        mock_response.usage = Mock()
        mock_response.usage.prompt_tokens = 20
        mock_response.usage.completion_tokens = 10
        mock_response.usage.total_tokens = 30
        
        mock_model = AsyncMock()
        mock_model.acomplete.return_value = mock_response
        mock_llm.get_model.return_value = mock_model
        
        context_messages = [
            {"role": "user", "content": "Previous question"},
            {"role": "assistant", "content": "Previous answer"}
        ]
        
        result = await llm_service.generate_content(
            prompt="New question",
            model_name="GPT-4o",
            provider="OpenAI",
            context_messages=context_messages
        )
        
        assert "error" not in result
        assert result["choices"][0]["message"]["content"] == "Generated content"
        
        # Verify context messages were passed to the model
        call_args = mock_model.acomplete.call_args
        messages = call_args[1]["messages"]
        assert len(messages) == 3  # context + new prompt
        assert messages[0]["role"] == "user"
        assert messages[0]["content"] == "Previous question"
        assert messages[1]["role"] == "assistant"
        assert messages[1]["content"] == "Previous answer"
        assert messages[2]["role"] == "user"
        assert messages[2]["content"] == "New question"

    @pytest.mark.asyncio
    async def test_generate_content_api_error(self, llm_service, mock_llm):
        """Test content generation with API error"""
        mock_model = AsyncMock()
        mock_model.acomplete.side_effect = Exception("API Error")
        mock_llm.get_model.return_value = mock_model
        
        result = await llm_service.generate_content(
            prompt="Test prompt",
            model_name="GPT-4o",
            provider="OpenAI"
        )
        
        assert "error" in result
        assert result["error"] == ERROR_MESSAGES[ERROR_AI_REQUEST_FAILED]

    def test_get_available_models(self, llm_service):
        """Test getting available models for providers"""
        openai_models = llm_service.get_available_models("OpenAI")
        assert len(openai_models) > 0
        assert any(model["model_name"] == "GPT-4o" for model in openai_models)
        
        claude_models = llm_service.get_available_models("Claude")
        assert len(claude_models) > 0
        assert any(model["model_name"] == "Claude Sonnet 4" for model in claude_models)
        
        gemini_models = llm_service.get_available_models("Gemini")
        assert len(gemini_models) > 0
        assert any(model["model_name"] == "Gemini 2.5 Pro" for model in gemini_models)
        
        deepseek_models = llm_service.get_available_models("DeepSeek")
        assert len(deepseek_models) > 0
        assert any(model["model_name"] == "DeepSeek-Chat (V3-0324)" for model in deepseek_models)

    def test_get_provider_info(self, llm_service):
        """Test getting provider information"""
        info = llm_service.get_provider_info()
        
        assert "providers" in info
        assert "models" in info
        assert "OpenAI" in info["providers"]
        assert "Claude" in info["providers"]
        assert "Gemini" in info["providers"]
        assert "DeepSeek" in info["providers"]
        
        assert "OpenAI" in info["models"]
        assert "Claude" in info["models"]
        assert "Gemini" in info["models"]
        assert "DeepSeek" in info["models"]

    def test_format_response_openai(self, llm_service):
        """Test response formatting for OpenAI"""
        mock_response = Mock()
        mock_response.response = "Test content"
        mock_response.usage = Mock()
        mock_response.usage.prompt_tokens = 10
        mock_response.usage.completion_tokens = 5
        mock_response.usage.total_tokens = 15
        
        result = llm_service._format_response(mock_response, "OpenAI")
        
        assert result["choices"][0]["message"]["content"] == "Test content"
        assert result["usage"]["prompt_tokens"] == 10
        assert result["usage"]["completion_tokens"] == 5
        assert result["usage"]["total_tokens"] == 15

    def test_format_response_claude(self, llm_service):
        """Test response formatting for Claude"""
        mock_response = Mock()
        mock_response.response = "Test content"
        mock_response.usage = Mock()
        mock_response.usage.input_tokens = 10
        mock_response.usage.output_tokens = 5
        
        result = llm_service._format_response(mock_response, "Claude")
        
        assert result["content"][0]["text"] == "Test content"
        assert result["usage"]["input_tokens"] == 10
        assert result["usage"]["output_tokens"] == 5

    def test_format_response_gemini(self, llm_service):
        """Test response formatting for Gemini"""
        mock_response = Mock()
        mock_response.response = "Test content"
        mock_response.usage = Mock()
        mock_response.usage.prompt_tokens = 10
        mock_response.usage.completion_tokens = 5
        mock_response.usage.total_tokens = 15
        
        result = llm_service._format_response(mock_response, "Gemini")
        
        assert result["candidates"][0]["content"]["parts"][0]["text"] == "Test content"
        assert result["usageMetadata"]["promptTokenCount"] == 10
        assert result["usageMetadata"]["candidatesTokenCount"] == 5
        assert result["usageMetadata"]["totalTokenCount"] == 15

    def test_format_response_deepseek(self, llm_service):
        """Test response formatting for DeepSeek"""
        mock_response = Mock()
        mock_response.response = "Test content"
        mock_response.usage = Mock()
        mock_response.usage.prompt_tokens = 10
        mock_response.usage.completion_tokens = 5
        mock_response.usage.total_tokens = 15
        
        result = llm_service._format_response(mock_response, "DeepSeek")
        
        assert result["choices"][0]["message"]["content"] == "Test content"
        assert result["usage"]["prompt_tokens"] == 10
        assert result["usage"]["completion_tokens"] == 5
        assert result["usage"]["total_tokens"] == 15

    def test_format_response_generic(self, llm_service):
        """Test response formatting for generic provider"""
        mock_response = Mock()
        mock_response.response = "Test content"
        mock_response.usage = {"test": "usage"}
        
        result = llm_service._format_response(mock_response, "UnknownProvider")
        
        assert result["content"] == "Test content"
        assert result["usage"] == {"test": "usage"}

    def test_format_response_error(self, llm_service):
        """Test response formatting with error"""
        mock_response = Mock()
        mock_response.response = "Test content"
        mock_response.usage = Mock()
        mock_response.usage.prompt_tokens.side_effect = AttributeError()
        
        result = llm_service._format_response(mock_response, "OpenAI")
        
        assert "error" in result
        assert result["error"] == ERROR_MESSAGES[ERROR_AI_REQUEST_FAILED]
