"""
Local LLM Service
Handles local LLM content generation with streaming support
Supports multiple providers (DeepSeek, OpenAI, Gemini) with DeepSeek-Reasoner as default
"""

from typing import Dict, Any, Optional, AsyncGenerator, List
from sqlalchemy.orm import Session
from app.services.deepseek_service import DeepSeekService
from app.services.openai_service import OpenAIService
from app.services.gemini_service import GeminiService
from app.services.claude_service import ClaudeService
from app.constants.error_types import (
    ERROR_EMPTY_QUERY_PROVIDED,
    ERROR_AI_PROVIDER_ERROR,
    ERROR_CONTENT_GENERATION_FAILED
)
from app.constants.error_messages import ERROR_MESSAGES
from app.constants.model_constants import DEFAULT_MODELS
from app.constants.token_constants import DEFAULT_TEMPERATURE
import logging

logger = logging.getLogger(__name__)


class LocalLLMService:
    """
    Service for local LLM content generation with streaming support
    Default provider is DeepSeek with deepseek-reasoner model
    """
    
    PROVIDER_DEEPSEEK = "deepseek"
    PROVIDER_OPENAI = "openai"
    PROVIDER_GEMINI = "gemini"
    PROVIDER_CLAUDE = "claude"
    
    DEFAULT_PROVIDER = PROVIDER_DEEPSEEK
    DEFAULT_MODEL = "DeepSeek-Reasoner (R1)"
    
    def __init__(self, db_session: Session = None):
        """
        Initialize Local LLM Service
        
        Args:
            db_session: SQLAlchemy database session
        """
        self.db_session = db_session
        self.deepseek_service = DeepSeekService(db_session)
        self.openai_service = OpenAIService(db_session) if db_session else None
        self.gemini_service = GeminiService(db_session) if db_session else None
        self.claude_service = ClaudeService(db_session) if db_session else None
    
    async def generate_content(
        self,
        user_query: str,
        provider: str = None,
        model_name: str = None,
        max_tokens: Optional[int] = None,
        temperature: float = DEFAULT_TEMPERATURE,
        system_prompt: Optional[str] = None,
        context_messages: Optional[List[Dict[str, str]]] = None
    ) -> Dict[str, Any]:
        """
        Generate non-streaming AI response using specified provider.
        
        Args:
            user_query: User's input query
            provider: Provider to use (deepseek, openai, gemini, claude). Defaults to deepseek
            model_name: Model name to use. Defaults to provider's default model
            max_tokens: Maximum tokens for response
            temperature: Response creativity (0-1)
            system_prompt: Optional system prompt
            context_messages: Optional list of context messages for conversation
            
        Returns:
            Dict containing content, model_used, provider, tokens, and error if any
        """
        if not user_query or not user_query.strip():
            return {
                "error": ERROR_MESSAGES.get(ERROR_EMPTY_QUERY_PROVIDED, "Empty query provided"),
                "content": None,
                "model_used": None,
                "provider": None,
                "input_tokens": 0,
                "output_tokens": 0,
                "total_tokens": 0
            }
        
        if provider is None:
            provider = self.DEFAULT_PROVIDER
        
        provider = provider.lower()
        
        try:
            if provider == self.PROVIDER_DEEPSEEK:
                if model_name is None:
                    model_name = self.DEFAULT_MODEL
                
                result = await self.deepseek_service.generate_content(
                    user_query=user_query,
                    model_name=model_name,
                    max_tokens=max_tokens,
                    temperature=temperature,
                    system_prompt=system_prompt,
                    context_messages=context_messages
                )
                
                if result.get("error"):
                    return {
                        "error": result.get("error"),
                        "content": None,
                        "model_used": model_name,
                        "provider": provider,
                        "input_tokens": result.get("input_tokens", 0),
                        "output_tokens": result.get("output_tokens", 0),
                        "total_tokens": result.get("total_tokens", 0)
                    }
                
                return {
                    "content": result.get("content"),
                    "model_used": result.get("model_used", model_name),
                    "provider": provider,
                    "input_tokens": result.get("input_tokens", 0),
                    "output_tokens": result.get("output_tokens", 0),
                    "total_tokens": result.get("total_tokens", 0),
                    "error": None
                }
            
            elif provider == self.PROVIDER_OPENAI:
                if not self.openai_service:
                    self.openai_service = OpenAIService(self.db_session)
                
                if model_name is None:
                    model_name = DEFAULT_MODELS.get("OpenAI", "GPT-3.5 Turbo")
                
                result = await self.openai_service.generate_content(
                    user_query=user_query,
                    model_name=model_name,
                    max_tokens=max_tokens,
                    temperature=temperature,
                    system_prompt=system_prompt,
                    context_messages=context_messages
                )
                
                if result.get("error"):
                    return {
                        "error": result.get("error"),
                        "content": None,
                        "model_used": model_name,
                        "provider": provider,
                        "input_tokens": result.get("input_tokens", 0),
                        "output_tokens": result.get("output_tokens", 0),
                        "total_tokens": result.get("total_tokens", 0)
                    }
                print("---------result-------------", result)
                return {
                    "content": result.get("content"),
                    "model_used": result.get("model_used", model_name),
                    "provider": provider,
                    "input_tokens": result.get("input_tokens", 0),
                    "output_tokens": result.get("output_tokens", 0),
                    "total_tokens": result.get("total_tokens", 0),
                    "error": None
                }
            
            elif provider == self.PROVIDER_GEMINI:
                if not self.gemini_service:
                    self.gemini_service = GeminiService(self.db_session)
                
                if model_name is None:
                    model_name = DEFAULT_MODELS.get("Gemini", "Gemini 2.5 Pro")
                
                result = await self.gemini_service.generate_content(
                    user_query=user_query,
                    model_name=model_name,
                    max_tokens=max_tokens,
                    temperature=temperature,
                    system_prompt=system_prompt,
                    context_messages=context_messages
                )
                
                if result.get("error"):
                    return {
                        "error": result.get("error"),
                        "content": None,
                        "model_used": model_name,
                        "provider": provider,
                        "input_tokens": result.get("input_tokens", 0),
                        "output_tokens": result.get("output_tokens", 0),
                        "total_tokens": result.get("total_tokens", 0)
                    }
                
                return {
                    "content": result.get("content"),
                    "model_used": result.get("model_used", model_name),
                    "provider": provider,
                    "input_tokens": result.get("input_tokens", 0),
                    "output_tokens": result.get("output_tokens", 0),
                    "total_tokens": result.get("total_tokens", 0),
                    "error": None
                }
            
            elif provider == self.PROVIDER_CLAUDE:
                if not self.claude_service:
                    self.claude_service = ClaudeService(self.db_session)
                
                if model_name is None:
                    model_name = DEFAULT_MODELS.get("Claude", "Claude 4 Sonnet (latest)")
                
                result = await self.claude_service.generate_content(
                    user_query=user_query,
                    model_name=model_name,
                    max_tokens=max_tokens,
                    temperature=temperature,
                    system_prompt=system_prompt,
                    context_messages=context_messages
                )
                
                if result.get("error"):
                    return {
                        "error": result.get("error"),
                        "content": None,
                        "model_used": model_name,
                        "provider": provider,
                        "input_tokens": result.get("input_tokens", 0),
                        "output_tokens": result.get("output_tokens", 0),
                        "total_tokens": result.get("total_tokens", 0)
                    }
                
                return {
                    "content": result.get("content"),
                    "model_used": result.get("model_used", model_name),
                    "provider": provider,
                    "input_tokens": result.get("input_tokens", 0),
                    "output_tokens": result.get("output_tokens", 0),
                    "total_tokens": result.get("total_tokens", 0),
                    "error": None
                }
            
            else:
                return {
                    "error": f"Unsupported provider: {provider}. Supported providers: {self.PROVIDER_DEEPSEEK}, {self.PROVIDER_OPENAI}, {self.PROVIDER_GEMINI}, {self.PROVIDER_CLAUDE}",
                    "content": None,
                    "model_used": None,
                    "provider": provider,
                    "input_tokens": 0,
                    "output_tokens": 0,
                    "total_tokens": 0
                }
        
        except Exception as e:
            logger.error(f"Error generating content: {str(e)}")
            return {
                "error": ERROR_MESSAGES.get(ERROR_AI_PROVIDER_ERROR, f"Failed to generate content: {str(e)}"),
                "content": None,
                "model_used": model_name,
                "provider": provider,
                "input_tokens": 0,
                "output_tokens": 0,
                "total_tokens": 0
            }
    
    async def generate_stream_response(
        self,
        query: str,
        provider: str = None,
        model_name: str = None,
        max_tokens: Optional[int] = None,
        temperature: float = 0.7,
        system_prompt: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Generate streaming AI response using specified provider
        
        Args:
            query: User's input query
            provider: Provider to use (deepseek, openai, gemini, claude). Defaults to deepseek
            model_name: Model name to use. Defaults to provider's default model
            max_tokens: Maximum tokens for response
            temperature: Response creativity (0-1)
            system_prompt: Optional system prompt
            
        Returns:
            Dict containing stream generator and metadata or error
        """
        if not query or not query.strip():
            return {
                "error": ERROR_MESSAGES.get(ERROR_EMPTY_QUERY_PROVIDED, "Empty query provided"),
                "stream": None,
                "model_used": None,
                "provider": None
            }
        
        if provider is None:
            provider = self.DEFAULT_PROVIDER
        
        provider = provider.lower()
        
        try:
            if provider == self.PROVIDER_DEEPSEEK:
                if model_name is None:
                    model_name = self.DEFAULT_MODEL
                
                result = await self.deepseek_service.generate_content_stream(
                    user_query=query,
                    model_name=model_name,
                    max_tokens=max_tokens,
                    temperature=temperature,
                    system_prompt=system_prompt
                )
                
                if result.get("error"):
                    return {
                        "error": result.get("error"),
                        "stream": None,
                        "model_used": model_name,
                        "provider": provider
                    }
                
                return {
                    "stream": result.get("stream"),
                    "model_used": result.get("model_used", model_name),
                    "provider": provider,
                    "error": None
                }
            
            elif provider == self.PROVIDER_OPENAI:
                if not self.openai_service:
                    self.openai_service = OpenAIService(self.db_session)
                
                if model_name is None:
                    model_name = DEFAULT_MODELS.get("OpenAI", "GPT-3.5 Turbo")
                
                result = await self.openai_service.generate_content_stream(
                    user_query=query,
                    model_name=model_name,
                    max_tokens=max_tokens,
                    temperature=temperature,
                    system_prompt=system_prompt
                )
                
                if result.get("error"):
                    return {
                        "error": result.get("error"),
                        "stream": None,
                        "model_used": model_name,
                        "provider": provider
                    }
                
                return {
                    "stream": result.get("stream"),
                    "model_used": result.get("model_used", model_name),
                    "provider": provider,
                    "error": None
                }
            
            elif provider == self.PROVIDER_GEMINI:
                if not self.gemini_service:
                    self.gemini_service = GeminiService(self.db_session)
                
                if model_name is None:
                    model_name = DEFAULT_MODELS.get("Gemini", "Gemini 2.5 Pro")
                
                result = await self.gemini_service.generate_content_stream(
                    user_query=query,
                    model_name=model_name,
                    max_tokens=max_tokens,
                    temperature=temperature,
                    system_prompt=system_prompt
                )
                
                if result.get("error"):
                    return {
                        "error": result.get("error"),
                        "stream": None,
                        "model_used": model_name,
                        "provider": provider
                    }
                
                return {
                    "stream": result.get("stream"),
                    "model_used": result.get("model_used", model_name),
                    "provider": provider,
                    "error": None
                }
            
            elif provider == self.PROVIDER_CLAUDE:
                if not self.claude_service:
                    self.claude_service = ClaudeService(self.db_session)
                
                if model_name is None:
                    model_name = DEFAULT_MODELS.get("Claude", "Claude 4 Sonnet (latest)")
                
                result = await self.claude_service.generate_content_stream(
                    user_query=query,
                    model_name=model_name,
                    max_tokens=max_tokens,
                    temperature=temperature,
                    system_prompt=system_prompt
                )
                
                if result.get("error"):
                    return {
                        "error": result.get("error"),
                        "stream": None,
                        "model_used": model_name,
                        "provider": provider
                    }
                
                return {
                    "stream": result.get("stream"),
                    "model_used": result.get("model_used", model_name),
                    "provider": provider,
                    "error": None
                }
            
            else:
                return {
                    "error": f"Unsupported provider: {provider}. Supported providers: {self.PROVIDER_DEEPSEEK}, {self.PROVIDER_OPENAI}, {self.PROVIDER_GEMINI}, {self.PROVIDER_CLAUDE}",
                    "stream": None,
                    "model_used": None,
                    "provider": provider
                }
        
        except Exception as e:
            logger.error(f"Error generating stream response: {str(e)}")
            return {
                "error": ERROR_MESSAGES.get(ERROR_AI_PROVIDER_ERROR, f"Failed to generate content: {str(e)}"),
                "stream": None,
                "model_used": model_name,
                "provider": provider
            }

