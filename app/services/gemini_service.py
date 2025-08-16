"""
Gemini Service
Handles communication with Google Gemini API for content generation
"""

import google.generativeai as genai
from typing import Dict, Any, Optional, List
from app.core.config import settings
from app.constants.model_constants import GEMINI_MODELS, DEFAULT_MODELS, FALLBACK_MODELS
from app.constants.error_types import (
    ERROR_INVALID_MODEL, 
    ERROR_AI_PROVIDER_ERROR,
    ERROR_AI_API_KEY_NOT_CONFIGURED,
    ERROR_EMPTY_QUERY_PROVIDED,
    ERROR_AI_REQUEST_FAILED,
    ERROR_AI_NO_RESPONSE_GENERATED
)
from app.constants.error_messages import ERROR_MESSAGES


class GeminiService:
    """
    Service for interacting with Google Gemini API
    """
    
    def __init__(self):
        """Initialize Gemini service with API configuration"""
        genai.configure(api_key=settings.gemini_api_key)
        self.model = None
        
    def _validate_model(self, model_name: str) -> bool:
        """
        Validate if the model name is supported
        
        Args:
            model_name: Name of the model to validate
            
        Returns:
            True if model is valid, False otherwise
        """
        valid_models = [model["model_name"] for model in GEMINI_MODELS]
        return model_name in valid_models
    
    def _get_model_mapping(self, model_name: str) -> str:
        """
        Map our model names to Gemini API model names
        
        Args:
            model_name: Our internal model name
            
        Returns:
            Gemini API model name
        """
        for model in GEMINI_MODELS:
            if model["model_name"] == model_name:
                return model["api_model_name"]
        
        return DEFAULT_MODELS["Gemini"]
    
    async def _make_api_request(self, 
                              content: str, 
                              model_name: str,
                              max_tokens: int = 4000,
                              temperature: float = 0.7) -> Optional[Dict[str, Any]]:
        """
        Make API request to Gemini
        
        Args:
            content: User's input content
            model_name: Model to use
            max_tokens: Maximum tokens for response
            temperature: Response creativity (0-2)
            
        Returns:
            API response or None if error
        """
        if not settings.gemini_api_key:
            return {"error": ERROR_MESSAGES[ERROR_AI_API_KEY_NOT_CONFIGURED]}
            
        if not self._validate_model(model_name):
            return {"error": ERROR_MESSAGES[ERROR_INVALID_MODEL]}
            
        api_model = self._get_model_mapping(model_name)
        
        try:
            model = genai.GenerativeModel(api_model)
            response = await model.generate_content_async(
                content,
                generation_config=genai.types.GenerationConfig(
                    max_output_tokens=max_tokens,
                    temperature=temperature
                )
            )
            
            return {
                "candidates": [{"content": {"parts": [{"text": response.text}]}}],
                "usageMetadata": {
                    "promptTokenCount": getattr(response, 'prompt_token_count', 0),
                    "candidatesTokenCount": getattr(response, 'candidates_token_count', 0),
                    "totalTokenCount": getattr(response, 'total_token_count', 0)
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
        Generate content using Gemini API
        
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
                "model_used": model_name or DEFAULT_MODELS["Gemini"]
            }
        
        if model_name is None:
            model_name = DEFAULT_MODELS["Gemini"]
        
        content = user_query
        if system_prompt:
            content = f"{system_prompt}\n\n{user_query}"
        
        response = await self._make_api_request(
            content=content,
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
            candidates = response.get("candidates", [])
            if not candidates:
                return {
                    "error": ERROR_MESSAGES[ERROR_AI_NO_RESPONSE_GENERATED],
                    "content": None,
                    "model_used": model_name
                }
            
            content = candidates[0]["content"]["parts"][0]["text"]
            
            usage_metadata = response.get("usageMetadata", {})
            
            return {
                "content": content,
                "model_used": model_name,
                "input_tokens": usage_metadata.get("promptTokenCount", 0),
                "output_tokens": usage_metadata.get("candidatesTokenCount", 0),
                "total_tokens": usage_metadata.get("totalTokenCount", 0),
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
            primary_model = DEFAULT_MODELS["Gemini"]
        
        if fallback_model is None:
            fallback_model = FALLBACK_MODELS["Gemini"]
        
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
        Get list of available Gemini models
        
        Returns:
            List of model information
        """
        return GEMINI_MODELS
    
    def get_model_info(self, model_name: str) -> Optional[Dict[str, Any]]:
        """
        Get information about a specific model
        
        Args:
            model_name: Name of the model
            
        Returns:
            Model information or None
        """
        for model in GEMINI_MODELS:
            if model["model_name"] == model_name:
                return model
        return None 