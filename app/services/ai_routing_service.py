"""
AI Routing Service
Main orchestrator for AI content generation with simplified routing logic
"""

from typing import Dict, Any, Optional, List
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
from app.utils.response_handler import create_legacy_error_response as create_error_response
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
    
    async def _generate_with_provider(self, 
                                    provider: str, 
                                    user_query: str, 
                                    max_tokens: int) -> Dict[str, Any]:
        """
        Generate content using the specified provider with default model
        
        Args:
            provider: AI provider name
            user_query: User's input query
            max_tokens: Maximum tokens for response
            
        Returns:
            Generated content response
        """
        default_model = DEFAULT_MODELS.get(provider)
        
        if not default_model:
            return create_error_response(
                ERROR_AI_MODEL_NOT_AVAILABLE,
                f"No default model found for provider: {provider}",
                error_id="AI_ROUTING_001"
            )
        
        if provider == "OpenAI":
            return await self.openai_service.generate_content(
                user_query=user_query,
                model_name=default_model,
                max_tokens=max_tokens
            )
        elif provider == "Gemini":
            return await self.gemini_service.generate_content(
                user_query=user_query,
                model_name=default_model,
                max_tokens=max_tokens
            )
        elif provider == "Claude":
            return await self.claude_service.generate_content(
                user_query=user_query,
                model_name=default_model,
                max_tokens=max_tokens
            )
        elif provider == "DeepSeek":
            return await self.deepseek_service.generate_content(
                user_query=user_query,
                model_name=default_model,
                max_tokens=max_tokens
            )
        else:
            return create_error_response(
                ERROR_AI_PROVIDER_ERROR,
                f"Unsupported provider: {provider}",
                error_id="AI_ROUTING_002"
            )
    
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
                             max_output_tokens: int = 4000) -> Dict[str, Any]:
        """
        Main method for AI content generation with simplified routing
        
        Args:
            user_query: User's input query
            max_output_tokens: Maximum output tokens
            
        Returns:
            Generated content response with metadata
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
            "selected_model": DEFAULT_MODELS.get(provider, "unknown")
        })
        
        return result
    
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
