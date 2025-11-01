"""
Gemini Service
Handles communication with Google Gemini API for content generation using LLM service
"""

from typing import Dict, Any, Optional, List, AsyncGenerator
# Gemini Service uses database service for all model and provider data
from app.services.ai_models_database_service import AiModelsDatabaseService
from app.constants.token_constants import DEFAULT_MAX_TOKENS, DEFAULT_TEMPERATURE
from app.constants.error_types import (
    ERROR_INVALID_MODEL, 
    ERROR_AI_PROVIDER_ERROR,
    ERROR_AI_API_KEY_NOT_CONFIGURED,
    ERROR_EMPTY_QUERY_PROVIDED,
    ERROR_AI_REQUEST_FAILED,
    ERROR_AI_NO_RESPONSE_GENERATED
)
from app.constants.error_messages import ERROR_MESSAGES
from app.services.llm_service import LLMService
from app.constants.prompts import MARKDOWN_RESPONSE_FORMAT_PROMPT
from app.constants.model_constants import DEFAULT_MODELS, FALLBACK_MODELS, GEMINI_MODELS
from app.services.ollama_service import OllamaService


class GeminiService:
    """
    Service for interacting with Google Gemini API using LLM service
    """
    
    def __init__(self, db_session=None):
        """
        Initialize Gemini service with LLM service
        
        Args:
            db_session: SQLAlchemy database session for model/provider data
        """
        self.llm_service = LLMService(db_session)
        self.provider = "Gemini"
        self.db_session = db_session
        
    def _validate_model(self, model_name: str) -> bool:
        """
        Validate if the model name is supported
        
        Args:
            model_name: Name of the model to validate
            
        Returns:
            True if model is valid, False otherwise
        """
        return self.llm_service._validate_model(model_name, self.provider)
    
    def _get_model_mapping(self, model_name: str) -> str:
        """
        Map our model names to Gemini API model names
        
        Args:
            model_name: Our internal model name
            
        Returns:
            Gemini API model name
        """
        return self.llm_service._get_model_mapping(model_name, self.provider)
    
    async def _make_api_request(self, 
                              messages: List[Dict[str, str]], 
                              model_name: str,
                              max_tokens: int = None,
                              temperature: float = DEFAULT_TEMPERATURE) -> Optional[Dict[str, Any]]:
        """
        Make API request to Gemini using LLM service
        
        Args:
            messages: List of message dictionaries
            model_name: Model to use
            max_tokens: Maximum tokens for response (auto-calculated if None)
            temperature: Response creativity (0-2)
            
        Returns:
            API response or None if error
        """
        if not messages:
            return {"error": ERROR_MESSAGES[ERROR_EMPTY_QUERY_PROVIDED]}
        
        # Extract the last user message as prompt
        prompt = ""
        context_messages = []
        
        for message in messages:
            if message.get("role") == "user":
                if message == messages[-1]:  # Last message
                    prompt = message.get("content", "")
                else:
                    context_messages.append(message)
            else:
                context_messages.append(message)
        
        # Use LLM service to generate content
        return await self.llm_service.generate_content(
            prompt=prompt,
            model_name=model_name,
            provider=self.provider,
            context_messages=context_messages,
            max_tokens=max_tokens,
            temperature=temperature
        )
    
    async def generate_content(self, 
                             user_query: str,
                             model_name: str = None,
                             max_tokens: int = None,
                             temperature: float = DEFAULT_TEMPERATURE,
                             system_prompt: Optional[str] = None,
                             context_messages: List[Dict[str, str]] = None) -> Dict[str, Any]:
        """
        Generate content using Gemini API with context window support
        
        Args:
            user_query: User's input query
            model_name: Model to use for generation
            max_tokens: Maximum tokens for response (auto-calculated if None)
            temperature: Response creativity
            system_prompt: Optional system prompt
            context_messages: List of context messages for conversation
            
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
        
        # Prepare messages with context
        messages = []
        
        if system_prompt:
            messages.append({
                "role": "system",
                "content": system_prompt
            })
        
        # Add context messages if provided
        if context_messages:
            messages.extend(context_messages)
        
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
            # Handle unified LLM service response format
            content = response["text"]
            # LLM library doesn't provide detailed token usage
            return {
                "content": content,
                "model_used": model_name,
                "input_tokens": 0,
                "output_tokens": 0,
                "total_tokens": 0,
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
                                   max_tokens: int = None,
                                   context_messages: List[Dict[str, str]] = None) -> Dict[str, Any]:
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
            max_tokens=max_tokens,
            context_messages=context_messages
        )
        
        if result.get("error"):
            result = await self.generate_content(
                user_query=user_query,
                model_name=fallback_model,
                max_tokens=max_tokens,
                context_messages=context_messages
            )
            
            if not result.get("error"):
                result["used_fallback"] = True
                result["fallback_model"] = fallback_model
        
        return result
    
    async def generate_content_stream(self, 
                                    user_query: str,
                                    model_name: str = None,
                                    max_tokens: int = None,
                                    temperature: float = DEFAULT_TEMPERATURE,
                                    system_prompt: Optional[str] = None,
                                    context_messages: List[Dict[str, str]] = None) -> Dict[str, Any]:
        """
        Generate content using Gemini API with streaming support
        
        Args:
            user_query: User's input query
            model_name: Model to use for generation
            max_tokens: Maximum tokens for response (auto-calculated if None)
            temperature: Response creativity
            system_prompt: Optional system prompt
            context_messages: List of context messages for conversation
            
        Returns:
            Streaming content response
        """
        if not user_query or not user_query.strip():
            return {
                "error": ERROR_MESSAGES[ERROR_EMPTY_QUERY_PROVIDED],
                "content": None,
                "model_used": model_name or DEFAULT_MODELS["Gemini"]
            }
        
        if model_name is None:
            model_name = DEFAULT_MODELS["Gemini"]
        
        # Prepare messages with context
        messages = []
        
        if system_prompt:
            messages.append({
                "role": "system",
                "content": system_prompt
            })
        
        # Use markdown formatting as default system prompt
        messages.append({
            "role": "system",
            "content": MARKDOWN_RESPONSE_FORMAT_PROMPT
        })
    
        # Add context messages if provided
        if context_messages:
            messages.extend(context_messages)
        
        messages.append({
            "role": "user",
            "content": user_query
        })
        
        # Use LLM service to generate streaming content
        response = await self.llm_service.generate_content_stream(
            prompt=user_query,
            model_name=model_name,
            provider=self.provider,
            context_messages=context_messages,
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
        
        return {
            "stream": response.get("stream"),
            "model_used": model_name,
            "provider": self.provider,
            "error": None
        }
    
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

    async def generate_local_gemini_model(
        self,
        user_query: str,
        max_tokens: int = None,
        temperature: float = DEFAULT_TEMPERATURE,
        system_prompt: Optional[str] = None,
        context_messages: List[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        Generate content using local Gemma-3 model via Ollama.

        Uses the local GGUF model file gemma-3-survival-270m-f32.gguf (served by Ollama).

        Args:
            user_query: User's input query
            max_tokens: Maximum tokens for response
            temperature: Response creativity (0-1)
            system_prompt: Optional system prompt
            context_messages: List of context messages for conversation

        Returns:
            Generated content response
        """
        LOCAL_GEMINI_MODEL_NAME = "gemma-3-survival-270m-f32"

        if not user_query or not user_query.strip():
            return {
                "error": ERROR_MESSAGES[ERROR_EMPTY_QUERY_PROVIDED],
                "content": None,
                "model_used": LOCAL_GEMINI_MODEL_NAME
            }

        ollama_service = OllamaService(self.db_session)
        return await ollama_service.generate_content(
            user_query=user_query,
            model_name=LOCAL_GEMINI_MODEL_NAME,
            max_tokens=max_tokens,
            temperature=temperature,
            system_prompt=system_prompt,
            context_messages=context_messages
        )

    async def generate_local_gemini_model_stream(
        self,
        user_query: str,
        max_tokens: int = None,
        temperature: float = DEFAULT_TEMPERATURE,
        system_prompt: Optional[str] = None,
        context_messages: List[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        Generate streaming content using local Gemma-3 model via Ollama.

        Uses the local GGUF model file gemma-3-survival-270m-f32.gguf (served by Ollama).

        Args:
            user_query: User's input query
            max_tokens: Maximum tokens for response
            temperature: Response creativity (0-1)
            system_prompt: Optional system prompt
            context_messages: List of context messages for conversation

        Returns:
            Streaming content response
        """
        LOCAL_GEMINI_MODEL_NAME = "gemma-3-survival-270m-f32"

        if not user_query or not user_query.strip():
            return {
                "error": ERROR_MESSAGES[ERROR_EMPTY_QUERY_PROVIDED],
                "content": None,
                "model_used": LOCAL_GEMINI_MODEL_NAME
            }

        ollama_service = OllamaService(self.db_session)
        return await ollama_service.generate_content_stream(
            user_query=user_query,
            model_name=LOCAL_GEMINI_MODEL_NAME,
            max_tokens=max_tokens,
            temperature=temperature,
            system_prompt=system_prompt,
            context_messages=context_messages
        )