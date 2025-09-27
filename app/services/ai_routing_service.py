"""
AI Routing Service
Main orchestrator for AI content generation with simplified routing logic
"""

from typing import Dict, Any, Optional, List, AsyncGenerator
from app.services.query_category_service import QueryCategoryService
from app.services.openai_service import OpenAIService
from app.services.gemini_service import GeminiService
from app.services.claude_service import ClaudeService
from app.services.deepseek_service import DeepSeekService
from app.constants.model_constants import (
    CATEGORY_PROVIDER_MAPPING, 
    QUERY_CATEGORIES,
    DEFAULT_MODELS
)
from app.constants.token_constants import (
    DEFAULT_MAX_TOKENS,
    MAX_TOKEN_LIMITS
)
from app.constants.prompts import MARKDOWN_RESPONSE_FORMAT_PROMPT
from app.utils.response_handler import create_error_response
from app.constants.error_types import (
    ERROR_UNETHICAL_QUERY,
    ERROR_AI_PROVIDER_ERROR,
    ERROR_AI_MODEL_NOT_AVAILABLE,
    ERROR_EMPTY_QUERY_PROVIDED
)


class AIRoutingService:
    """
    Simplified service for AI content generation with basic routing
    """
    
    def __init__(self):
        """Initialize the AI routing service with required services"""
        self.query_category_service = QueryCategoryService()
        self.openai_service = OpenAIService()
        self.gemini_service = GeminiService()
        self.claude_service = ClaudeService()
        self.deepseek_service = DeepSeekService()
        
    async def _categorize_query(self, user_query: str) -> Dict[str, Any]:
        """
        Categorize user query using query category service
        
        Args:
            user_query: User's input query
            
        Returns:
            Categorization result
        """
        return await self.query_category_service.categorize_query(user_query)
    
    def _get_provider_for_category(self, category: str) -> Optional[str]:
        """
        Get the appropriate provider for a given category
        
        Args:
            category: Query category
            
        Returns:
            Provider name or None for unethical queries
        """
        return CATEGORY_PROVIDER_MAPPING.get(category)
    
    def _get_max_tokens_for_provider(self, provider: str, model_name: str = None) -> int:
        """
        Get the maximum tokens for a provider and model
        
        Args:
            provider: AI provider name
            model_name: Model name (optional)
            
        Returns:
            Maximum tokens for the provider/model combination
        """
        if model_name and provider in MAX_TOKEN_LIMITS and model_name in MAX_TOKEN_LIMITS[provider]:
            return MAX_TOKEN_LIMITS[provider][model_name]
        return DEFAULT_MAX_TOKENS.get(provider, 4000)
    
    async def _generate_with_provider(self, 
                                    provider: str, 
                                    user_query: str, 
                                    max_tokens: int = None) -> Dict[str, Any]:
        """
        Generate content using the specified provider with default model
        
        Args:
            provider: AI provider name
            user_query: User's input query
            max_tokens: Maximum tokens for response (uses constants if None)
            
        Returns:
            Generated content response in markdown format
        """
        default_model = DEFAULT_MODELS.get(provider)
        
        if not default_model:
            return create_error_response(
                ERROR_AI_MODEL_NOT_AVAILABLE,
                f"No default model found for provider: {provider}",
                error_id="AI_ROUTING_001"
            )
        
        # Use max tokens from constants if not provided
        if max_tokens is None:
            max_tokens = self._get_max_tokens_for_provider(provider, default_model)
        
        if provider == "OpenAI":
            result = await self.openai_service.generate_content(
                user_query=formatted_query,
                model_name=default_model,
                max_tokens=max_tokens
            )
        elif provider == "Gemini":
            result = await self.gemini_service.generate_content(
                user_query=formatted_query,
                model_name=default_model,
                max_tokens=max_tokens
            )
        elif provider == "Claude":
            result = await self.claude_service.generate_content(
                user_query=formatted_query,
                model_name=default_model,
                max_tokens=max_tokens
            )
        elif provider == "DeepSeek":
            result = await self.deepseek_service.generate_content(
                user_query=formatted_query,
                model_name=default_model,
                max_tokens=max_tokens
            )
        else:
            return create_error_response(
                ERROR_AI_PROVIDER_ERROR,
                f"Unsupported provider: {provider}",
                error_id="AI_ROUTING_002"
            )
        
        # Ensure the response is in markdown format
        if result.get("success") and result.get("content"):
            content = result["content"]
            # If content doesn't start with markdown formatting, wrap it
            if not content.strip().startswith(("#", "**", "*", "```", ">", "-", "1.", "2.")):
                result["content"] = f"```markdown\n{content}\n```"
        
        return result
    
    async def _handle_unethical_query(self) -> Dict[str, Any]:
        """
        Handle unethical queries with system response
        
        Returns:
            System response for unethical queries
        """
        return {
            "success": True,
            "content": "I cannot assist with unethical or harmful requests. Please ensure your query follows ethical guidelines.",
            "model_used": "system",
            "query_category": QUERY_CATEGORIES["UNETHICAL"],
            "is_unethical": True,
            "error": None
        }
    
    async def generate_content(self, 
                             user_query: str,
                             max_output_tokens: int = None) -> Dict[str, Any]:
        """
        Main method for AI content generation with simplified routing
        
        Args:
            user_query: User's input query
            max_output_tokens: Maximum output tokens (uses constants if None)
            
        Returns:
            Generated content response with metadata in markdown format
        """
        if not user_query or not user_query.strip():
            return create_error_response(
                ERROR_EMPTY_QUERY_PROVIDED,
                "Query cannot be empty",
                error_id="AI_ROUTING_003"
            )
        
        categorization_result = await self._categorize_query(user_query)
        category = categorization_result["category"]
        
        if category == QUERY_CATEGORIES["UNETHICAL"]:
            return await self._handle_unethical_query()
        
        provider = self._get_provider_for_category(category)
        
        if not provider:
            return create_error_response(
                ERROR_AI_PROVIDER_ERROR,
                f"No provider found for category: {category}",
                error_id="AI_ROUTING_004"
            )
        
        result = await self._generate_with_provider(
            provider, user_query, max_output_tokens
        )
        
        if result.get("error"):
            return result
        
        result.update({
            "success": True,
            "query_category": category,
            "category_confidence": categorization_result.get("confidence", 0.0),
            "selected_provider": provider,
            "selected_model": DEFAULT_MODELS.get(provider, "unknown"),
            "max_tokens_used": max_output_tokens or self._get_max_tokens_for_provider(provider, DEFAULT_MODELS.get(provider))
        })
        
        return result
    
    async def generate_content_stream(self, 
                                    user_query: str,
                                    max_output_tokens: int = None) -> Dict[str, Any]:
        """
        Generate content with streaming support
        
        Args:
            user_query: User's input query
            max_output_tokens: Maximum output tokens (uses constants if None)
            
        Returns:
            Streaming content response with metadata in markdown format
        """
        if not user_query or not user_query.strip():
            return create_error_response(
                ERROR_EMPTY_QUERY_PROVIDED,
                "Query cannot be empty",
                error_id="AI_ROUTING_STREAM_001"
            )
        
        categorization_result = await self._categorize_query(user_query)
        category = categorization_result["category"]
        
        if category == QUERY_CATEGORIES["UNETHICAL"]:
            return await self._handle_unethical_query()
        
        provider = self._get_provider_for_category(category)
        print("-------provider----------", provider)
        if not provider:
            return create_error_response(
                ERROR_AI_PROVIDER_ERROR,
                f"No provider found for category: {category}",
                error_id="AI_ROUTING_STREAM_002"
            )
        
        result = await self._generate_with_provider_stream(
            provider, user_query, max_output_tokens
        )
        
        if result.get("error"):
            return result
        
        result.update({
            "success": True,
            "query_category": category,
            "category_confidence": categorization_result.get("confidence", 0.0),
            "selected_provider": provider,
            "selected_model": DEFAULT_MODELS.get(provider, "unknown"),
            "max_tokens_used": max_output_tokens or self._get_max_tokens_for_provider(provider, DEFAULT_MODELS.get(provider))
        })
        
        return result
    
    async def _generate_with_provider_stream(self, 
                                           provider: str, 
                                           user_query: str, 
                                           max_tokens: int = None) -> Dict[str, Any]:
        """
        Generate content with streaming for a specific provider
        
        Args:
            provider: AI provider name
            user_query: User's input query
            max_tokens: Maximum tokens for response (uses constants if None)
            
        Returns:
            Streaming content response in markdown format
        """
        try:
            default_model = DEFAULT_MODELS.get(provider)
            
            if not default_model:
                return create_error_response(
                    ERROR_AI_MODEL_NOT_AVAILABLE,
                    f"No default model found for provider: {provider}",
                    error_id="AI_ROUTING_STREAM_001"
                )
            
            # Use max tokens from constants if not provided
            if max_tokens is None:
                max_tokens = self._get_max_tokens_for_provider(provider, default_model)
            
            if provider == "OpenAI":
                result = await self.openai_service.generate_content_stream(
                    user_query=user_query,
                    model_name=default_model,
                    max_tokens=max_tokens,
                    system_prompt=MARKDOWN_RESPONSE_FORMAT_PROMPT
                )
            elif provider == "Gemini":
                result = await self.gemini_service.generate_content_stream(
                    user_query=user_query,
                    model_name=default_model,
                    max_tokens=max_tokens,
                    system_prompt=MARKDOWN_RESPONSE_FORMAT_PROMPT
                )
            elif provider == "Claude":
                result = await self.claude_service.generate_content_stream(
                    user_query=user_query,
                    model_name=default_model,
                    max_tokens=max_tokens,
                    system_prompt=MARKDOWN_RESPONSE_FORMAT_PROMPT
                )
            elif provider == "DeepSeek":
                result = await self.deepseek_service.generate_content_stream(
                    user_query=user_query,
                    model_name=default_model,
                    max_tokens=max_tokens,
                    system_prompt=MARKDOWN_RESPONSE_FORMAT_PROMPT
                )
            else:
                return create_error_response(
                    ERROR_AI_PROVIDER_ERROR,
                    f"Unsupported provider: {provider}",
                    error_id="AI_ROUTING_STREAM_003"
                )
            
            # Ensure the response is in markdown format
            if result.get("success") and result.get("content"):
                content = result["content"]
                # If content doesn't start with markdown formatting, wrap it
                if not content.strip().startswith(("#", "**", "*", "```", ">", "-", "1.", "2.")):
                    result["content"] = f"```markdown\n{content}\n```"
            
            return result
            
        except Exception as e:
            return create_error_response(
                ERROR_AI_PROVIDER_ERROR,
                f"Provider error: {str(e)}",
                error_id="AI_ROUTING_STREAM_004"
            )
    
    async def get_available_models(self) -> Dict[str, List[Dict[str, Any]]]:
        """
        Get all available models from all providers
        
        Returns:
            Dictionary of models by provider
        """
        return {
            "OpenAI": self.openai_service.get_available_models(),
            "Gemini": self.gemini_service.get_available_models(),
            "Claude": self.claude_service.get_available_models(),
            "DeepSeek": self.deepseek_service.get_available_models()
        }
