"""
DeepSeek Service
Handles communication with DeepSeek API for content generation and fallback scenarios
"""

from openai import AsyncOpenAI
from typing import Dict, Any, Optional, List
from app.core.config import settings
from app.constants.model_constants import DEEPSEEK_MODELS, DEFAULT_MODELS, FALLBACK_MODELS
from app.constants.error_types import (
    ERROR_INVALID_MODEL, 
    ERROR_AI_PROVIDER_ERROR,
    ERROR_AI_API_KEY_NOT_CONFIGURED,
    ERROR_EMPTY_QUERY_PROVIDED,
    ERROR_AI_REQUEST_FAILED
)
from app.constants.error_messages import ERROR_MESSAGES


class DeepSeekService:
    """
    Service for interacting with DeepSeek API
    """
    
    def __init__(self):
        """Initialize DeepSeek service with API configuration"""
        self.client = AsyncOpenAI(
            api_key=settings.deepseek_api_key,
            base_url="https://api.deepseek.com"
        )
        
    def _validate_model(self, model_name: str) -> bool:
        """
        Validate if the model name is supported
        
        Args:
            model_name: Name of the model to validate
            
        Returns:
            True if model is valid, False otherwise
        """
        valid_models = [model["model_name"] for model in DEEPSEEK_MODELS]
        return model_name in valid_models
    
    def _get_model_mapping(self, model_name: str) -> str:
        """
        Map our model names to DeepSeek API model names
        
        Args:
            model_name: Our internal model name
            
        Returns:
            DeepSeek API model name
        """
        for model in DEEPSEEK_MODELS:
            if model["model_name"] == model_name:
                return model["api_model_name"]
        
        return DEFAULT_MODELS["DeepSeek"]
    
    async def _make_api_request(self, 
                              messages: List[Dict[str, str]], 
                              model_name: str,
                              max_tokens: int = 4000,
                              temperature: float = 0.7) -> Optional[Dict[str, Any]]:
        """
        Make API request to DeepSeek
        
        Args:
            messages: List of message dictionaries
            model_name: Model to use
            max_tokens: Maximum tokens for response
            temperature: Response creativity (0-2)
            
        Returns:
            API response or None if error
        """
        if not settings.deepseek_api_key:
            return {"error": ERROR_MESSAGES[ERROR_AI_API_KEY_NOT_CONFIGURED]}
            
        if not self._validate_model(model_name):
            return {"error": ERROR_MESSAGES[ERROR_INVALID_MODEL]}
            
        api_model = self._get_model_mapping(model_name)
        
        try:
            response = await self.client.chat.completions.create(
                model=api_model,
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature
            )
            
            return {
                "choices": [{"message": {"content": response.choices[0].message.content}}],
                "usage": {
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens
                }
            }
                    
        except Exception as e:
            return {"error": ERROR_MESSAGES[ERROR_AI_REQUEST_FAILED]}
    
    async def generate_content(self, 
                             user_query: str, 
                             model_name: str = None,
                             max_tokens: int = 4000,
                             temperature: float = 0.7,
                             system_prompt: Optional[str] = None) -> Dict[str, Any]:
        """
        Generate content using DeepSeek API
        
        Args:
            user_query: User's input query
            model_name: Model to use for generation
            max_tokens: Maximum tokens for response
            temperature: Response creativity
            system_prompt: Optional system prompt
            
        Returns:
            Generated content response
        """
        if not user_query or not user_query.strip():
            return {
                "error": ERROR_MESSAGES[ERROR_EMPTY_QUERY_PROVIDED],
                "content": None,
                "model_used": model_name or DEFAULT_MODELS["DeepSeek"]
            }
        
        if model_name is None:
            model_name = DEFAULT_MODELS["DeepSeek"]
        
        messages = []
        
        if system_prompt:
            messages.append({
                "role": "system",
                "content": system_prompt
            })
        
        messages.append({
            "role": "user",
            "content": user_query
        })
        
        response = await self._make_api_request(
            messages=messages,
            model_name=model_name,
            max_tokens=max_tokens,
            temperature=temperature
        )
        
        if "error" in response:
            return {
                "error": response["error"],
                "content": None,
                "model_used": model_name,
                "details": response.get("details")
            }
        
        try:
            content = response["choices"][0]["message"]["content"]
            usage = response.get("usage", {})
            
            return {
                "content": content,
                "model_used": model_name,
                "input_tokens": usage.get("prompt_tokens", 0),
                "output_tokens": usage.get("completion_tokens", 0),
                "total_tokens": usage.get("total_tokens", 0),
                "error": None
            }
            
        except (KeyError, IndexError) as e:
            return {
                "error": ERROR_MESSAGES[ERROR_AI_PROVIDER_ERROR],
                "content": None,
                "model_used": model_name
            }
    
    async def generate_with_fallback(self, 
                                   user_query: str,
                                   primary_model: str = None,
                                   fallback_model: str = None,
                                   max_tokens: int = 4000) -> Dict[str, Any]:
        """
        Generate content with fallback model if primary fails
        
        Args:
            user_query: User's input query
            primary_model: Primary model to try
            fallback_model: Fallback model if primary fails
            max_tokens: Maximum tokens for response
            
        Returns:
            Generated content response
        """
        if primary_model is None:
            primary_model = DEFAULT_MODELS["DeepSeek"]
        
        if fallback_model is None:
            fallback_model = FALLBACK_MODELS["DeepSeek"]
        
        result = await self.generate_content(
            user_query=user_query,
            model_name=primary_model,
            max_tokens=max_tokens
        )
        
        if result.get("error"):
            result = await self.generate_content(
                user_query=user_query,
                model_name=fallback_model,
                max_tokens=max_tokens
            )
            
            if not result.get("error"):
                result["used_fallback"] = True
                result["fallback_model"] = fallback_model
        
        return result
    
    def get_available_models(self) -> List[Dict[str, Any]]:
        """
        Get list of available DeepSeek models
        
        Returns:
            List of model information
        """
        return DEEPSEEK_MODELS
    
    def get_model_info(self, model_name: str) -> Optional[Dict[str, Any]]:
        """
        Get information about a specific model
        
        Args:
            model_name: Name of the model
            
        Returns:
            Model information or None
        """
        for model in DEEPSEEK_MODELS:
            if model["model_name"] == model_name:
                return model
        return None
    
    def get_cost_effective_model(self) -> Optional[Dict[str, Any]]:
        """
        Get the most cost-effective DeepSeek model for fallback scenarios
        
        Returns:
            Model information for the most cost-effective model
        """
        sorted_models = sorted(
            DEEPSEEK_MODELS,
            key=lambda x: (x.get("input_cost_per_million", 0) + x.get("output_cost_per_million", 0))
        )
        
        return sorted_models[0] if sorted_models else None 