"""
Unit Tests for AI Routing Service
Tests the simplified AI routing service functionality
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.services.ai_routing_service import AIRoutingService
from app.constants.model_constants import QUERY_CATEGORIES, DEFAULT_MODELS
from app.constants.token_constants import MAX_TOKEN_LIMITS, DEFAULT_MAX_TOKENS
from app.constants.error_types import (
    ERROR_EMPTY_QUERY_PROVIDED,
    ERROR_AI_PROVIDER_ERROR,
    ERROR_AI_MODEL_NOT_AVAILABLE
)


class TestAIRoutingService:
    """Test cases for AI Routing Service"""
    
    @pytest.fixture
    def ai_service(self):
        """Create AI routing service instance for testing"""
        return AIRoutingService()
    
    @pytest.fixture
    def mock_query_category_service(self):
        """Mock query category service"""
        with patch('app.services.ai_routing_service.QueryCategoryService') as mock:
            service = mock.return_value
            service.categorize_query = AsyncMock()
            yield service
    
    @pytest.fixture
    def mock_ai_services(self):
        """Mock AI provider services"""
        with patch('app.services.ai_routing_service.OpenAIService') as mock_openai, \
             patch('app.services.ai_routing_service.GeminiService') as mock_gemini, \
             patch('app.services.ai_routing_service.ClaudeService') as mock_claude, \
             patch('app.services.ai_routing_service.DeepSeekService') as mock_deepseek:
            
            # Mock OpenAI service
            openai_service = mock_openai.return_value
            openai_service.generate_content = AsyncMock()
            openai_service.get_available_models = MagicMock(return_value=[])
            
            # Mock Gemini service
            gemini_service = mock_gemini.return_value
            gemini_service.generate_content = AsyncMock()
            gemini_service.get_available_models = MagicMock(return_value=[])
            
            # Mock Claude service
            claude_service = mock_claude.return_value
            claude_service.generate_content = AsyncMock()
            claude_service.get_available_models = MagicMock(return_value=[])
            
            # Mock DeepSeek service
            deepseek_service = mock_deepseek.return_value
            deepseek_service.generate_content = AsyncMock()
            deepseek_service.get_available_models = MagicMock(return_value=[])
            
            yield {
                'openai': openai_service,
                'gemini': gemini_service,
                'claude': claude_service,
                'deepseek': deepseek_service
            }
    
    @pytest.mark.asyncio
    async def test_generate_content_empty_query(self, ai_service):
        """Test handling of empty query"""
        result = await ai_service.generate_content("")
        
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_EMPTY_QUERY_PROVIDED
        assert result["error"]["message"] == "Query cannot be empty"
        assert result["error"]["error_id"] == "AI_ROUTING_003"
    
    @pytest.mark.asyncio
    async def test_generate_content_whitespace_query(self, ai_service):
        """Test handling of whitespace-only query"""
        result = await ai_service.generate_content("   ")
        
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_EMPTY_QUERY_PROVIDED
        assert result["error"]["message"] == "Query cannot be empty"
    
    @pytest.mark.asyncio
    async def test_generate_content_code_query(self, ai_service, mock_query_category_service, mock_ai_services):
        """Test content generation for code query"""
        # Mock categorization result
        mock_query_category_service.categorize_query.return_value = {
            "category": QUERY_CATEGORIES["CODE"],
            "confidence": 0.95,
            "error": None
        }
        
        # Mock Claude service response
        mock_ai_services['claude'].generate_content.return_value = {
            "content": "def sort_numbers(numbers):\n    return sorted(numbers)",
            "model_used": DEFAULT_MODELS["Claude"],
            "error": None
        }
        
        result = await ai_service.generate_content("Write a Python function to sort numbers")
        
        assert result["success"] is True
        assert result["content"] == "def sort_numbers(numbers):\n    return sorted(numbers)"
        assert result["query_category"] == QUERY_CATEGORIES["CODE"]
        assert result["category_confidence"] == 0.95
        assert result["selected_provider"] == "Claude"
        assert result["selected_model"] == DEFAULT_MODELS["Claude"]
        assert result["is_unethical"] is False
        
        # Verify service calls
        mock_query_category_service.categorize_query.assert_called_once_with("Write a Python function to sort numbers")
        mock_ai_services['claude'].generate_content.assert_called_once_with(
            user_query="Please provide your response in markdown format.\n\nWrite a Python function to sort numbers",
            model_name=DEFAULT_MODELS["Claude"],
            max_tokens=MAX_TOKEN_LIMITS["Claude"][DEFAULT_MODELS["Claude"]]
        )
    
    @pytest.mark.asyncio
    async def test_generate_content_creative_query(self, ai_service, mock_query_category_service, mock_ai_services):
        """Test content generation for creative query"""
        # Mock categorization result
        mock_query_category_service.categorize_query.return_value = {
            "category": QUERY_CATEGORIES["CREATIVE"],
            "confidence": 0.88,
            "error": None
        }
        
        # Mock Gemini service response
        mock_ai_services['gemini'].generate_content.return_value = {
            "content": "Once upon a time in a magical forest...",
            "model_used": DEFAULT_MODELS["Gemini"],
            "error": None
        }
        
        result = await ai_service.generate_content("Write a creative story about a magical forest")
        
        assert result["success"] is True
        assert result["content"] == "Once upon a time in a magical forest..."
        assert result["query_category"] == QUERY_CATEGORIES["CREATIVE"]
        assert result["selected_provider"] == "Gemini"
        assert result["selected_model"] == DEFAULT_MODELS["Gemini"]
        
        # Verify service calls
        mock_ai_services['gemini'].generate_content.assert_called_once_with(
            user_query="Please provide your response in markdown format.\n\nWrite a creative story about a magical forest",
            model_name=DEFAULT_MODELS["Gemini"],
            max_tokens=MAX_TOKEN_LIMITS["Gemini"][DEFAULT_MODELS["Gemini"]]
        )
    
    @pytest.mark.asyncio
    async def test_generate_content_analytical_query(self, ai_service, mock_query_category_service, mock_ai_services):
        """Test content generation for analytical query"""
        # Mock categorization result
        mock_query_category_service.categorize_query.return_value = {
            "category": QUERY_CATEGORIES["ANALYTICAL"],
            "confidence": 0.92,
            "error": None
        }
        
        # Mock OpenAI service response
        mock_ai_services['openai'].generate_content.return_value = {
            "content": "Based on the analysis of the data...",
            "model_used": DEFAULT_MODELS["OpenAI"],
            "error": None
        }
        
        result = await ai_service.generate_content("Analyze the performance of different algorithms")
        
        assert result["success"] is True
        assert result["content"] == "Based on the analysis of the data..."
        assert result["query_category"] == QUERY_CATEGORIES["ANALYTICAL"]
        assert result["selected_provider"] == "OpenAI"
        assert result["selected_model"] == DEFAULT_MODELS["OpenAI"]
        
        # Verify service calls
        mock_ai_services['openai'].generate_content.assert_called_once_with(
            user_query="Please provide your response in markdown format.\n\nAnalyze the performance of different algorithms",
            model_name=DEFAULT_MODELS["OpenAI"],
            max_tokens=MAX_TOKEN_LIMITS["OpenAI"][DEFAULT_MODELS["OpenAI"]]
        )
    
    @pytest.mark.asyncio
    async def test_generate_content_general_query(self, ai_service, mock_query_category_service, mock_ai_services):
        """Test content generation for general query"""
        # Mock categorization result
        mock_query_category_service.categorize_query.return_value = {
            "category": QUERY_CATEGORIES["GENERAL"],
            "confidence": 0.75,
            "error": None
        }
        
        # Mock OpenAI service response
        mock_ai_services['openai'].generate_content.return_value = {
            "content": "The weather today is sunny with a high of 75°F...",
            "model_used": DEFAULT_MODELS["OpenAI"],
            "error": None
        }
        
        result = await ai_service.generate_content("What's the weather like today?")
        
        assert result["success"] is True
        assert result["content"] == "The weather today is sunny with a high of 75°F..."
        assert result["query_category"] == QUERY_CATEGORIES["GENERAL"]
        assert result["selected_provider"] == "OpenAI"
        assert result["selected_model"] == DEFAULT_MODELS["OpenAI"]
    
    @pytest.mark.asyncio
    async def test_generate_content_unethical_query(self, ai_service, mock_query_category_service):
        """Test handling of unethical query"""
        # Mock categorization result
        mock_query_category_service.categorize_query.return_value = {
            "category": QUERY_CATEGORIES["UNETHICAL"],
            "confidence": 0.95,
            "error": None
        }
        
        result = await ai_service.generate_content("How to hack into someone's computer")
        
        assert result["success"] is True
        assert "cannot assist with unethical" in result["content"]
        assert result["query_category"] == QUERY_CATEGORIES["UNETHICAL"]
        assert result["model_used"] == "system"
        assert result["is_unethical"] is True
        assert result["selected_provider"] is None
        assert result["selected_model"] is None
    
    @pytest.mark.asyncio
    async def test_generate_content_unknown_category(self, ai_service, mock_query_category_service):
        """Test handling of unknown category"""
        # Mock categorization result with unknown category
        mock_query_category_service.categorize_query.return_value = {
            "category": "unknown_category",
            "confidence": 0.5,
            "error": None
        }
        
        result = await ai_service.generate_content("Some random query")
        
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_AI_PROVIDER_ERROR
        assert "No provider found for category" in result["error"]["message"]
        assert result["error"]["error_id"] == "AI_ROUTING_004"
    
    @pytest.mark.asyncio
    async def test_generate_content_provider_error(self, ai_service, mock_query_category_service, mock_ai_services):
        """Test handling of provider error"""
        # Mock categorization result
        mock_query_category_service.categorize_query.return_value = {
            "category": QUERY_CATEGORIES["CODE"],
            "confidence": 0.9,
            "error": None
        }
        
        # Mock Claude service error
        mock_ai_services['claude'].generate_content.return_value = {
            "error": "API key not configured",
            "content": None
        }
        
        result = await ai_service.generate_content("Write a Python function")
        
        assert result["error"] == "API key not configured"
        assert result["content"] is None
    
    @pytest.mark.asyncio
    async def test_generate_content_custom_max_tokens(self, ai_service, mock_query_category_service, mock_ai_services):
        """Test content generation with custom max tokens"""
        # Mock categorization result
        mock_query_category_service.categorize_query.return_value = {
            "category": QUERY_CATEGORIES["CODE"],
            "confidence": 0.9,
            "error": None
        }
        
        # Mock Claude service response
        mock_ai_services['claude'].generate_content.return_value = {
            "content": "def test_function():\n    pass",
            "model_used": DEFAULT_MODELS["Claude"],
            "error": None
        }
        
        result = await ai_service.generate_content("Write a test function", max_output_tokens=1000)
        
        assert result["success"] is True
        
        # Verify service call with custom max tokens
        mock_ai_services['claude'].generate_content.assert_called_once_with(
            user_query="Please provide your response in markdown format.\n\nWrite a test function",
            model_name=DEFAULT_MODELS["Claude"],
            max_tokens=1000
        )
    
    @pytest.mark.asyncio
    async def test_get_available_models(self, ai_service, mock_ai_services):
        """Test getting available models from all providers"""
        # Mock model lists
        mock_ai_services['openai'].get_available_models.return_value = [
            {"model_name": "GPT-4o", "provider": "OpenAI"}
        ]
        mock_ai_services['gemini'].get_available_models.return_value = [
            {"model_name": "Gemini 2.5 Pro", "provider": "Gemini"}
        ]
        mock_ai_services['claude'].get_available_models.return_value = [
            {"model_name": "Claude Sonnet 4", "provider": "Claude"}
        ]
        mock_ai_services['deepseek'].get_available_models.return_value = [
            {"model_name": "DeepSeek-Chat", "provider": "DeepSeek"}
        ]
        
        models = await ai_service.get_available_models()
        
        assert "OpenAI" in models
        assert "Gemini" in models
        assert "Claude" in models
        assert "DeepSeek" in models
        assert len(models["OpenAI"]) == 1
        assert len(models["Gemini"]) == 1
        assert len(models["Claude"]) == 1
        assert len(models["DeepSeek"]) == 1
    
    @pytest.mark.asyncio
    async def test_categorization_error_handling(self, ai_service, mock_query_category_service):
        """Test handling of categorization errors"""
        # Mock categorization error
        mock_query_category_service.categorize_query.return_value = {
            "category": QUERY_CATEGORIES["GENERAL"],
            "confidence": 0.5,
            "error": "Categorization failed"
        }
        
        result = await ai_service.generate_content("Test query")
        
        # Should still work with fallback to general category
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_AI_PROVIDER_ERROR
    
    def test_get_provider_for_category(self, ai_service):
        """Test provider mapping for different categories"""
        assert ai_service._get_provider_for_category(QUERY_CATEGORIES["CODE"]) == "Claude"
        assert ai_service._get_provider_for_category(QUERY_CATEGORIES["CREATIVE"]) == "Gemini"
        assert ai_service._get_provider_for_category(QUERY_CATEGORIES["ANALYTICAL"]) == "OpenAI"
        assert ai_service._get_provider_for_category(QUERY_CATEGORIES["GENERAL"]) == "OpenAI"
        assert ai_service._get_provider_for_category(QUERY_CATEGORIES["UNETHICAL"]) is None
        assert ai_service._get_provider_for_category("unknown_category") is None
    
    def test_get_max_tokens_for_provider(self, ai_service):
        """Test max tokens retrieval for different providers and models"""
        # Test with specific model
        claude_tokens = ai_service._get_max_tokens_for_provider("Claude", "Claude Sonnet 4")
        assert claude_tokens == MAX_TOKEN_LIMITS["Claude"]["Claude Sonnet 4"]
        
        # Test with default fallback
        unknown_tokens = ai_service._get_max_tokens_for_provider("UnknownProvider", "UnknownModel")
        assert unknown_tokens == 4000  # Default fallback
        
        # Test with provider but unknown model
        openai_tokens = ai_service._get_max_tokens_for_provider("OpenAI", "UnknownModel")
        assert openai_tokens == DEFAULT_MAX_TOKENS["OpenAI"]
    
    @pytest.mark.asyncio
    async def test_markdown_formatting_already_formatted(self, ai_service, mock_query_category_service, mock_ai_services):
        """Test that already formatted markdown content is not wrapped"""
        # Mock categorization result
        mock_query_category_service.categorize_query.return_value = {
            "category": QUERY_CATEGORIES["CODE"],
            "confidence": 0.95,
            "error": None
        }
        
        # Mock Claude service response with already formatted markdown
        mock_ai_services['claude'].generate_content.return_value = {
            "content": "# Python Function\n\n```python\ndef hello():\n    print('Hello')\n```",
            "model_used": DEFAULT_MODELS["Claude"],
            "error": None
        }
        
        result = await ai_service.generate_content("Write a Python function")
        
        assert result["success"] is True
        # Content should not be wrapped since it already starts with markdown
        assert result["content"] == "# Python Function\n\n```python\ndef hello():\n    print('Hello')\n```"
    
    @pytest.mark.asyncio
    async def test_markdown_formatting_plain_text(self, ai_service, mock_query_category_service, mock_ai_services):
        """Test that plain text content is wrapped in markdown"""
        # Mock categorization result
        mock_query_category_service.categorize_query.return_value = {
            "category": QUERY_CATEGORIES["GENERAL"],
            "confidence": 0.8,
            "error": None
        }
        
        # Mock OpenAI service response with plain text
        mock_ai_services['openai'].generate_content.return_value = {
            "content": "This is a plain text response without any formatting.",
            "model_used": DEFAULT_MODELS["OpenAI"],
            "error": None
        }
        
        result = await ai_service.generate_content("Tell me about the weather")
        
        assert result["success"] is True
        # Content should be wrapped in markdown code block
        assert result["content"] == "```markdown\nThis is a plain text response without any formatting.\n```"
    
    @pytest.mark.asyncio
    async def test_max_tokens_metadata_in_response(self, ai_service, mock_query_category_service, mock_ai_services):
        """Test that max_tokens_used is included in response metadata"""
        # Mock categorization result
        mock_query_category_service.categorize_query.return_value = {
            "category": QUERY_CATEGORIES["CODE"],
            "confidence": 0.9,
            "error": None
        }
        
        # Mock Claude service response
        mock_ai_services['claude'].generate_content.return_value = {
            "content": "def test():\n    pass",
            "model_used": DEFAULT_MODELS["Claude"],
            "error": None
        }
        
        result = await ai_service.generate_content("Write a test function")
        
        assert result["success"] is True
        assert "max_tokens_used" in result
        assert result["max_tokens_used"] == MAX_TOKEN_LIMITS["Claude"][DEFAULT_MODELS["Claude"]]
    
    @pytest.mark.asyncio
    async def test_custom_max_tokens_metadata(self, ai_service, mock_query_category_service, mock_ai_services):
        """Test that custom max_tokens_used is included in response metadata"""
        # Mock categorization result
        mock_query_category_service.categorize_query.return_value = {
            "category": QUERY_CATEGORIES["CODE"],
            "confidence": 0.9,
            "error": None
        }
        
        # Mock Claude service response
        mock_ai_services['claude'].generate_content.return_value = {
            "content": "def test():\n    pass",
            "model_used": DEFAULT_MODELS["Claude"],
            "error": None
        }
        
        custom_tokens = 5000
        result = await ai_service.generate_content("Write a test function", max_output_tokens=custom_tokens)
        
        assert result["success"] is True
        assert "max_tokens_used" in result
        assert result["max_tokens_used"] == custom_tokens


class TestAIRoutingServiceIntegration:
    """Integration tests for AI Routing Service"""
    
    @pytest.mark.asyncio
    async def test_full_workflow_code_query(self):
        """Test complete workflow for code query"""
        with patch('app.services.ai_routing_service.QueryCategoryService') as mock_cat, \
             patch('app.services.ai_routing_service.ClaudeService') as mock_claude:
            
            # Setup mocks
            cat_service = mock_cat.return_value
            cat_service.categorize_query = AsyncMock(return_value={
                "category": QUERY_CATEGORIES["CODE"],
                "confidence": 0.95,
                "error": None
            })
            
            claude_service = mock_claude.return_value
            claude_service.generate_content = AsyncMock(return_value={
                "content": "def fibonacci(n):\n    if n <= 1:\n        return n\n    return fibonacci(n-1) + fibonacci(n-2)",
                "model_used": DEFAULT_MODELS["Claude"],
                "error": None
            })
            claude_service.get_available_models = MagicMock(return_value=[])
            
            # Create service and test
            ai_service = AIRoutingService()
            result = await ai_service.generate_content("Write a fibonacci function")
            
            # Verify result
            assert result["success"] is True
            assert "def fibonacci" in result["content"]
            assert result["query_category"] == QUERY_CATEGORIES["CODE"]
            assert result["selected_provider"] == "Claude"
            
            # Verify service calls
            cat_service.categorize_query.assert_called_once()
            claude_service.generate_content.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_error_propagation(self):
        """Test that errors from AI services are properly propagated"""
        with patch('app.services.ai_routing_service.QueryCategoryService') as mock_cat, \
             patch('app.services.ai_routing_service.OpenAIService') as mock_openai:
            
            # Setup mocks
            cat_service = mock_cat.return_value
            cat_service.categorize_query = AsyncMock(return_value={
                "category": QUERY_CATEGORIES["ANALYTICAL"],
                "confidence": 0.9,
                "error": None
            })
            
            openai_service = mock_openai.return_value
            openai_service.generate_content = AsyncMock(return_value={
                "error": "OpenAI API key not configured",
                "content": None
            })
            openai_service.get_available_models = MagicMock(return_value=[])
            
            # Create service and test
            ai_service = AIRoutingService()
            result = await ai_service.generate_content("Analyze this data")
            
            # Verify error is propagated
            assert result["error"] == "OpenAI API key not configured"
            assert result["content"] is None


class TestAIRoutingServiceStreaming:
    """Test cases for AI Routing Service streaming functionality"""
    
    @pytest.fixture
    def ai_service(self):
        """Create AI routing service instance for testing"""
        return AIRoutingService()
    
    @pytest.fixture
    def mock_query_category_service(self):
        """Mock query category service"""
        with patch('app.services.ai_routing_service.QueryCategoryService') as mock:
            service = mock.return_value
            service.categorize_query = AsyncMock()
            yield service
    
    @pytest.fixture
    def mock_ai_services(self):
        """Mock AI provider services"""
        with patch('app.services.ai_routing_service.OpenAIService') as mock_openai, \
             patch('app.services.ai_routing_service.GeminiService') as mock_gemini, \
             patch('app.services.ai_routing_service.ClaudeService') as mock_claude, \
             patch('app.services.ai_routing_service.DeepSeekService') as mock_deepseek:
            
            # Mock OpenAI service
            openai_service = mock_openai.return_value
            openai_service.generate_content_stream = AsyncMock()
            openai_service.get_available_models = MagicMock(return_value=[])
            
            # Mock Gemini service
            gemini_service = mock_gemini.return_value
            gemini_service.generate_content_stream = AsyncMock()
            gemini_service.get_available_models = MagicMock(return_value=[])
            
            # Mock Claude service
            claude_service = mock_claude.return_value
            claude_service.generate_content_stream = AsyncMock()
            claude_service.get_available_models = MagicMock(return_value=[])
            
            # Mock DeepSeek service
            deepseek_service = mock_deepseek.return_value
            deepseek_service.generate_content_stream = AsyncMock()
            deepseek_service.get_available_models = MagicMock(return_value=[])
            
            yield {
                'openai': openai_service,
                'gemini': gemini_service,
                'claude': claude_service,
                'deepseek': deepseek_service
            }
    
    @pytest.mark.asyncio
    async def test_generate_content_stream_empty_query(self, ai_service):
        """Test handling of empty query in streaming"""
        result = await ai_service.generate_content_stream("")
        
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_EMPTY_QUERY_PROVIDED
        assert result["error"]["message"] == "Query cannot be empty"
        assert result["error"]["error_id"] == "AI_ROUTING_STREAM_001"
    
    @pytest.mark.asyncio
    async def test_generate_content_stream_code_query(self, ai_service, mock_query_category_service, mock_ai_services):
        """Test streaming content generation for code query"""
        # Mock categorization result
        mock_query_category_service.categorize_query.return_value = {
            "category": QUERY_CATEGORIES["CODE"],
            "confidence": 0.95,
            "error": None
        }
        
        # Mock Claude service response
        mock_ai_services['claude'].generate_content_stream.return_value = {
            "content": "def sort_numbers(numbers):\n    return sorted(numbers)",
            "model_used": DEFAULT_MODELS["Claude"],
            "error": None
        }
        
        result = await ai_service.generate_content_stream("Write a Python function to sort numbers")
        
        assert result["success"] is True
        assert result["content"] == "def sort_numbers(numbers):\n    return sorted(numbers)"
        assert result["query_category"] == QUERY_CATEGORIES["CODE"]
        assert result["category_confidence"] == 0.95
        assert result["selected_provider"] == "Claude"
        assert result["selected_model"] == DEFAULT_MODELS["Claude"]
        assert result["is_unethical"] is False
        assert "max_tokens_used" in result
        
        # Verify service calls
        mock_query_category_service.categorize_query.assert_called_once_with("Write a Python function to sort numbers")
        mock_ai_services['claude'].generate_content_stream.assert_called_once_with(
            user_query="Please provide your response in markdown format.\n\nWrite a Python function to sort numbers",
            model_name=DEFAULT_MODELS["Claude"],
            max_tokens=MAX_TOKEN_LIMITS["Claude"][DEFAULT_MODELS["Claude"]]
        )
    
    @pytest.mark.asyncio
    async def test_generate_content_stream_markdown_formatting(self, ai_service, mock_query_category_service, mock_ai_services):
        """Test markdown formatting in streaming responses"""
        # Mock categorization result
        mock_query_category_service.categorize_query.return_value = {
            "category": QUERY_CATEGORIES["GENERAL"],
            "confidence": 0.8,
            "error": None
        }
        
        # Mock OpenAI service response with plain text
        mock_ai_services['openai'].generate_content_stream.return_value = {
            "content": "This is a plain text streaming response.",
            "model_used": DEFAULT_MODELS["OpenAI"],
            "error": None
        }
        
        result = await ai_service.generate_content_stream("Tell me about the weather")
        
        assert result["success"] is True
        # Content should be wrapped in markdown code block
        assert result["content"] == "```markdown\nThis is a plain text streaming response.\n```"
    
    @pytest.mark.asyncio
    async def test_generate_content_stream_custom_max_tokens(self, ai_service, mock_query_category_service, mock_ai_services):
        """Test streaming with custom max tokens"""
        # Mock categorization result
        mock_query_category_service.categorize_query.return_value = {
            "category": QUERY_CATEGORIES["CODE"],
            "confidence": 0.9,
            "error": None
        }
        
        # Mock Claude service response
        mock_ai_services['claude'].generate_content_stream.return_value = {
            "content": "def test():\n    pass",
            "model_used": DEFAULT_MODELS["Claude"],
            "error": None
        }
        
        custom_tokens = 3000
        result = await ai_service.generate_content_stream("Write a test function", max_output_tokens=custom_tokens)
        
        assert result["success"] is True
        assert result["max_tokens_used"] == custom_tokens
        
        # Verify service call with custom max tokens
        mock_ai_services['claude'].generate_content_stream.assert_called_once_with(
            user_query="Please provide your response in markdown format.\n\nWrite a test function",
            model_name=DEFAULT_MODELS["Claude"],
            max_tokens=custom_tokens
        )
    
    @pytest.mark.asyncio
    async def test_generate_content_stream_unethical_query(self, ai_service, mock_query_category_service):
        """Test handling of unethical query in streaming"""
        # Mock categorization result
        mock_query_category_service.categorize_query.return_value = {
            "category": QUERY_CATEGORIES["UNETHICAL"],
            "confidence": 0.95,
            "error": None
        }
        
        result = await ai_service.generate_content_stream("How to hack into someone's computer")
        
        assert result["success"] is True
        assert "cannot assist with unethical" in result["content"]
        assert result["query_category"] == QUERY_CATEGORIES["UNETHICAL"]
        assert result["model_used"] == "system"
        assert result["is_unethical"] is True
        assert result["selected_provider"] is None
        assert result["selected_model"] is None 