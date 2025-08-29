"""
LLM Service
Unified interface for all AI providers using the `llm` Python library
"""

import llm
import os
from typing import Dict, Any, Optional, List
from app.core.config import settings
from app.constants.model_constants import (
    OPENAI_MODELS, GEMINI_MODELS, CLAUDE_MODELS, DEEPSEEK_MODELS,
    DEFAULT_MODELS, PROVIDERS
)
from app.constants.token_constants import (
    DEFAULT_MAX_TOKENS, MAX_TOKEN_LIMITS, DEFAULT_TEMPERATURE,
    CONTEXT_WINDOW_BUFFER, CONTEXT_WINDOW_RATIO
)
from app.constants.error_types import (
    ERROR_INVALID_MODEL, 
    ERROR_AI_API_KEY_NOT_CONFIGURED,
    ERROR_EMPTY_QUERY_PROVIDED,
    ERROR_AI_REQUEST_FAILED
)
from app.constants.error_messages import ERROR_MESSAGES


class LLMService:
    """
    Unified service for interacting with AI providers using the `llm` package
    """

    def __init__(self):
        """Initialize service and configure API keys for llm library"""
        # Set environment variables for llm library
        if settings.openai_api_key:
            os.environ["OPENAI_API_KEY"] = settings.openai_api_key
        if settings.anthropic_api_key:
            os.environ["ANTHROPIC_API_KEY"] = settings.anthropic_api_key
        if settings.google_api_key:
            os.environ["GOOGLE_API_KEY"] = settings.google_api_key
        if settings.deepseek_api_key:
            os.environ["DEEPSEEK_API_KEY"] = settings.deepseek_api_key

    def _validate_model(self, model_name: str, provider: str) -> bool:
        provider_models = {
            "OpenAI": OPENAI_MODELS,
            "Gemini": GEMINI_MODELS,
            "Claude": CLAUDE_MODELS,
            "DeepSeek": DEEPSEEK_MODELS
        }
        if provider not in provider_models:
            return False
        valid_models = [m["model_name"] for m in provider_models[provider]]
        return model_name in valid_models

    def _get_model_mapping(self, model_name: str, provider: str) -> str:
        provider_models = {
            "OpenAI": OPENAI_MODELS,
            "Gemini": GEMINI_MODELS,
            "Claude": CLAUDE_MODELS,
            "DeepSeek": DEEPSEEK_MODELS
        }
        if provider not in provider_models:
            return DEFAULT_MODELS.get(provider, "")
        for m in provider_models[provider]:
            if m["model_name"] == model_name:
                return m["api_model_name"]
        return DEFAULT_MODELS.get(provider, "")

    def _get_max_tokens_for_model(self, model_name: str, provider: str) -> int:
        if provider in MAX_TOKEN_LIMITS and model_name in MAX_TOKEN_LIMITS[provider]:
            return MAX_TOKEN_LIMITS[provider][model_name]
        return DEFAULT_MAX_TOKENS.get(provider, 4000)

    def _calculate_optimal_max_tokens(self, model_name: str, provider: str,
                                      context_messages: List[Dict[str, str]] = None) -> int:
        max_context_tokens = self._get_max_tokens_for_model(model_name, provider)
        used_tokens = 0
        if context_messages:
            for msg in context_messages:
                used_tokens += len(msg.get("content", "")) // 4
        available = max_context_tokens - used_tokens - CONTEXT_WINDOW_BUFFER
        return max(int(available * CONTEXT_WINDOW_RATIO), 1000)

    async def generate_content(self,
                               prompt: str,
                               model_name: str,
                               provider: str,
                               context_messages: List[Dict[str, str]] = None,
                               max_tokens: Optional[int] = None,
                               temperature: float = DEFAULT_TEMPERATURE) -> Dict[str, Any]:
        """Generate content via llm library"""
        if not prompt.strip():
            return {"error": ERROR_MESSAGES[ERROR_EMPTY_QUERY_PROVIDED]}

        if not self._validate_model(model_name, provider):
            return {"error": ERROR_MESSAGES[ERROR_INVALID_MODEL]}

        # Check API key availability
        api_key_configured = {
            "OpenAI": bool(settings.openai_api_key),
            "Claude": bool(settings.anthropic_api_key),
            "Gemini": bool(settings.google_api_key),
            "DeepSeek": bool(settings.deepseek_api_key)
        }
        if not api_key_configured.get(provider, False):
            return {"error": ERROR_MESSAGES[ERROR_AI_API_KEY_NOT_CONFIGURED]}

        llm_model = self._get_model_mapping(model_name, provider)
        if not llm_model:
            return {"error": ERROR_MESSAGES[ERROR_INVALID_MODEL]}

        if max_tokens is None:
            max_tokens = self._calculate_optimal_max_tokens(model_name, provider, context_messages)

        # Build conversation string
        conversation = ""
        if context_messages:
            for m in context_messages:
                conversation += f"{m['role'].capitalize()}: {m['content']}\n\n"
        conversation += f"User: {prompt}"

        try:
            model = llm.get_model(llm_model)
            response = model.prompt(
                conversation,
                temperature=temperature,
                max_tokens=max_tokens
            )
            
            return {
                "text": response.text(),
                "raw": response
            }
        except Exception as e:
            print("----error---------", e)
            return {"error": ERROR_MESSAGES[ERROR_AI_REQUEST_FAILED]}

    def get_available_models(self, provider: str) -> List[Dict[str, Any]]:
        provider_models = {
            "OpenAI": OPENAI_MODELS,
            "Gemini": GEMINI_MODELS,
            "Claude": CLAUDE_MODELS,
            "DeepSeek": DEEPSEEK_MODELS
        }
        return provider_models.get(provider, [])

    def get_provider_info(self) -> Dict[str, Any]:
        return {
            "providers": list(PROVIDERS.values()),
            "models": {
                provider: self.get_available_models(provider)
                for provider in PROVIDERS.values()
            }
        }
