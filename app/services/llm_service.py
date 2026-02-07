"""
LLM Service
Unified interface for all AI providers using direct API libraries
"""

import os
import asyncio
import json
import logging
from typing import Dict, Any, Optional, List, AsyncGenerator
from app.core.config import settings
# LLM Service uses database service for all model and provider data
from app.services.ai_models_database_service import AiModelsDatabaseService
from app.services.ai_provider_key_service import AIProviderKeyService
import tiktoken
from app.constants.token_constants import (
    DEFAULT_MAX_TOKENS, MAX_TOKEN_LIMITS, DEFAULT_TEMPERATURE,
    CONTEXT_WINDOW_BUFFER, CONTEXT_WINDOW_RATIO
)
from app.constants.error_types import (
    ERROR_INVALID_MODEL, 
    ERROR_AI_API_KEY_NOT_CONFIGURED,
    ERROR_EMPTY_QUERY_PROVIDED,
    ERROR_AI_REQUEST_FAILED,
    ERROR_AI_PROVIDER_ERROR,
)
from app.constants.error_messages import ERROR_MESSAGES

logger = logging.getLogger(__name__)

# Import API libraries with error handling
try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

try:
    import anthropic
    ANTHROPIC_AVAILABLE = True
except ImportError:
    ANTHROPIC_AVAILABLE = False

try:
    import google.generativeai as genai
    GOOGLE_AVAILABLE = True
except ImportError:
    GOOGLE_AVAILABLE = False

try:
    import httpx
    HTTPX_AVAILABLE = True
except ImportError:
    HTTPX_AVAILABLE = False


class LLMService:
    """
    Unified service for interacting with AI providers using direct API libraries
    """

    def __init__(self, db_session=None):
        """
        Initialize service and configure API clients
        
        Args:
            db_session: SQLAlchemy database session for model/provider data
        """
        self.clients = {}
        self.provider_keys = {}
        self.db_session = db_session
        
        # Initialize database services if session provided
        if db_session:
            self.ai_models_service = AiModelsDatabaseService(db_session)
            self.provider_key_service = AIProviderKeyService(db_session)
        else:
            self.ai_models_service = None
            self.provider_key_service = None
            
        self._setup_clients()

    def _setup_clients(self):
        """Setup API clients for each provider using database API keys"""
        
        # Get API keys from database
        if not self.provider_key_service:
            logger.warning("AIProviderKeyService not initialized. API clients will not be configured.")
            return
        
        db_keys = self.provider_key_service.get_all_provider_keys()
        print("--------db_keys------", db_keys)
        if not db_keys:
            logger.warning("No API keys found in database. API clients will not be configured.")
            return
        
        # OpenAI client
        if OPENAI_AVAILABLE and db_keys.get("OpenAI"):
            self.provider_keys["OpenAI"] = db_keys["OpenAI"]
            self.clients["OpenAI"] = openai.AsyncOpenAI(
                api_key=db_keys["OpenAI"]
            )
        
        # Anthropic (Claude) client
        if ANTHROPIC_AVAILABLE and db_keys.get("Claude"):
            self.provider_keys["Claude"] = db_keys["Claude"]
            self.clients["Claude"] = anthropic.AsyncAnthropic(
                api_key=db_keys["Claude"]
            )
        
        # Google (Gemini) client
        if GOOGLE_AVAILABLE and db_keys.get("Gemini"):
            genai.configure(api_key=db_keys["Gemini"])
            self.provider_keys["Gemini"] = db_keys["Gemini"]
            self.clients["Gemini"] = genai
        
        # DeepSeek client (using OpenAI-compatible API)
        if OPENAI_AVAILABLE and db_keys.get("DeepSeek"):
            self.provider_keys["DeepSeek"] = db_keys["DeepSeek"]
            self.clients["DeepSeek"] = openai.AsyncOpenAI(
                api_key=db_keys["DeepSeek"],
                base_url="https://api.deepseek.com"
            )
    

    def _validate_model(self, model_name: str, provider: str) -> bool:
        """Validate if model exists in our database configuration"""
        if self.ai_models_service:
            return self.ai_models_service.validate_model_for_provider(model_name, provider)
        return False

    def _get_api_model_name(self, model_name: str, provider: str) -> Optional[str]:
        """Get the API model name for the given model and provider from database"""
        if self.ai_models_service:
            return self.ai_models_service.get_api_model_name(model_name)
        return None

    def _get_max_tokens_for_model(self, model_name: str, provider: str) -> int:
        """Get maximum tokens for a model from database"""
        if self.ai_models_service:
            return self.ai_models_service.get_max_tokens_for_model(model_name, provider)
        return 4000  # Default fallback
    
    def _count_tokens(self, text: str, model: str = "gpt-3.5-turbo") -> int:
        """
        Count tokens in text using tiktoken.
        
        Args:
            text: Text to count tokens for
            model: Model to use for tokenization (defaults to gpt-3.5-turbo)
            
        Returns:
            int: Number of tokens
        """
        try:
            encoding = tiktoken.encoding_for_model(model)
            return len(encoding.encode(text))
        except Exception:
            # Fallback to approximate token count (roughly 4 characters per token)
            return len(text) // 4
    
    def _calculate_token_counts(
        self,
        messages: List[Dict[str, str]],
        output_text: str,
        api_model_name: str,
        usage: Optional[Dict[str, Any]] = None
    ) -> Dict[str, int]:
        """
        Calculate input and output token counts.
        Uses API usage if available, otherwise falls back to tiktoken counting.
        
        Args:
            messages: List of message dictionaries
            output_text: Generated output text
            api_model_name: API model name for tokenization
            usage: Usage information from API response (if available)
            
        Returns:
            Dict with input_tokens, output_tokens, total_tokens
        """
        # If API provides usage information, use it
        if usage and isinstance(usage, dict):
            input_tokens = usage.get("prompt_tokens") or usage.get("input_tokens") or 0
            output_tokens = usage.get("completion_tokens") or usage.get("output_tokens") or 0
            
            if input_tokens > 0 and output_tokens > 0:
                return {
                    "input_tokens": int(input_tokens),
                    "output_tokens": int(output_tokens),
                    "total_tokens": int(usage.get("total_tokens") or (input_tokens + output_tokens))
                }
        
        # Fallback: Count tokens using tiktoken
        # Build input text from messages
        input_text = ""
        for msg in messages:
            content = msg.get("content", "")
            if content:
                input_text += content + "\n"
        
        # Use gpt-3.5-turbo as default for tokenization (most common)
        tokenization_model = "gpt-3.5-turbo"
        if "gpt-4" in api_model_name.lower():
            tokenization_model = "gpt-4"
        elif "claude" in api_model_name.lower():
            # Claude uses cl100k_base encoding (same as GPT-3.5/4)
            tokenization_model = "gpt-3.5-turbo"
        elif "gemini" in api_model_name.lower() or "gemini" in api_model_name:
            # Gemini uses different tokenization, approximate with gpt-3.5-turbo
            tokenization_model = "gpt-3.5-turbo"
        
        input_tokens = self._count_tokens(input_text, tokenization_model)
        output_tokens = self._count_tokens(output_text, tokenization_model)
        
        return {
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": input_tokens + output_tokens
        }
    
    def _is_gpt5_model(self, api_model_name: str) -> bool:
        """
        Check if the model is a GPT-5 model that uses chat/completions endpoint
        with max_completion_tokens parameter
        
        Args:
            api_model_name: API model name
            
        Returns:
            True if model is GPT-5 chat model (nano, mini, 5.1, 5.2, 5.2-pro), False otherwise
        """
        return api_model_name in ["gpt-5-pro", "gpt-5-nano", "gpt-5-mini", "gpt-5.1", "gpt-5.2", "gpt-5.2-pro"]

    def _calculate_optimal_max_tokens(self, model_name: str, provider: str,
                                      context_messages: List[Dict[str, str]] = None) -> int:
        """Calculate optimal max tokens based on context"""
        max_context_tokens = self._get_max_tokens_for_model(model_name, provider)
        used_tokens = 0
        if context_messages:
            # Rough estimation: 1 token ≈ 4 characters
            for msg in context_messages:
                used_tokens += len(msg.get("content", "")) // 4
        
        available = max_context_tokens - used_tokens - CONTEXT_WINDOW_BUFFER
        return max(int(available * CONTEXT_WINDOW_RATIO), 1000)

    def _build_messages(
        self,
        prompt: str,
        context_messages: List[Dict[str, str]] = None,
        system_prompt: Optional[str] = None
    ) -> List[Dict[str, str]]:
        """Build messages array for API calls"""
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        if context_messages:
            messages.extend(context_messages)
        messages.append({"role": "user", "content": prompt})
        return messages

    async def _generate_openai(self, messages: List[Dict], api_model_name: str, 
                             max_tokens: int, temperature: float) -> Dict[str, Any]:
        """
        Generate content using OpenAI API
        
        Args:
            messages: List of message dictionaries
            api_model_name: API model name
            max_tokens: Maximum tokens for response
            temperature: Temperature parameter
            
        Returns:
            Dictionary with text, usage, and raw response
        """
        try:
            if self._is_gpt5_model(api_model_name):
                if not HTTPX_AVAILABLE:
                    return {"error": f"{ERROR_MESSAGES[ERROR_AI_REQUEST_FAILED]}: httpx library required for GPT-5 models. Install with: pip install httpx"}
                
                if not self.provider_keys.get("OpenAI"):
                    return {"error": ERROR_MESSAGES[ERROR_AI_API_KEY_NOT_CONFIGURED]}
                
                input_text = ""
                for msg in messages:
                    role = msg.get("role", "user")
                    content = msg.get("content", "")
                    if role == "system":
                        input_text += f"System: {content}\n\n"
                    elif role == "user":
                        input_text += f"User: {content}\n\n"
                    elif role == "assistant":
                        input_text += f"Assistant: {content}\n\n"
                input_text = input_text.rstrip("\n")
                
                import httpx
                try:
                    async with httpx.AsyncClient(timeout=120.0) as client:
                        request_payload = {
                            "model": api_model_name,
                            "input": input_text,
                            "max_output_tokens": max_tokens
                        }
                        
                        response = await client.post(
                            "https://api.openai.com/v1/responses",
                            headers={
                                "Authorization": f"Bearer {self.provider_keys.get('OpenAI')}",
                                "Content-Type": "application/json"
                            },
                            json=request_payload,
                            timeout=120.0
                        )
                        
                        if response.status_code != 200:
                            try:
                                error_data = response.json()
                                error_msg = error_data.get("error", {})
                                if isinstance(error_msg, dict):
                                    error_message = error_msg.get("message", f"HTTP {response.status_code}")
                                else:
                                    error_message = str(error_msg) if error_msg else f"HTTP {response.status_code}"
                                return {"error": f"{ERROR_MESSAGES[ERROR_AI_PROVIDER_ERROR]}: {error_message}"}
                            except (ValueError, KeyError):
                                return {"error": f"{ERROR_MESSAGES[ERROR_AI_PROVIDER_ERROR]}: HTTP {response.status_code} - {response.text[:200]}"}
                        
                        result = response.json()
                        
                        output_text = ""
                        output_array = result.get("output", [])
                        if isinstance(output_array, list):
                            for item in output_array:
                                if isinstance(item, dict) and item.get("type") == "output_text":
                                    output_text += item.get("text", "")
                        elif isinstance(output_array, str):
                            output_text = output_array
                        
                        if not output_text:
                            return {"error": ERROR_MESSAGES[ERROR_AI_NO_RESPONSE_GENERATED]}
                        
                        usage_data = result.get("usage", {})
                        return {
                            "text": output_text,
                            "usage": {
                                "prompt_tokens": usage_data.get("input_tokens", 0),
                                "completion_tokens": usage_data.get("output_tokens", 0),
                                "total_tokens": usage_data.get("total_tokens", 0) or (usage_data.get("input_tokens", 0) + usage_data.get("output_tokens", 0))
                            },
                            "raw": result
                        }
                except httpx.TimeoutException:
                    return {"error": f"{ERROR_MESSAGES[ERROR_AI_REQUEST_FAILED]}: Request timeout"}
                except httpx.HTTPStatusError as e:
                    try:
                        error_data = e.response.json()
                        error_msg = error_data.get("error", {})
                        if isinstance(error_msg, dict):
                            error_message = error_msg.get("message", str(e))
                        else:
                            error_message = str(error_msg) if error_msg else str(e)
                        return {"error": f"{ERROR_MESSAGES[ERROR_AI_PROVIDER_ERROR]}: {error_message}"}
                    except (ValueError, KeyError):
                        return {"error": f"{ERROR_MESSAGES[ERROR_AI_PROVIDER_ERROR]}: {str(e)}"}
                except httpx.RequestError as e:
                    return {"error": f"{ERROR_MESSAGES[ERROR_AI_REQUEST_FAILED]}: {str(e)}"}
                except Exception as e:
                    return {"error": f"{ERROR_MESSAGES[ERROR_AI_PROVIDER_ERROR]}: {str(e)}"}
            else:
                try:
                    response = await self.clients["OpenAI"].chat.completions.create(
                        model=api_model_name,
                        messages=messages,
                        max_tokens=max_tokens,
                        temperature=temperature
                    )
                    return {
                        "text": response.choices[0].message.content,
                        "usage": response.usage.dict() if response.usage else None,
                        "raw": response
                    }
                except Exception as e:
                    return {"error": f"{ERROR_MESSAGES[ERROR_AI_PROVIDER_ERROR]}: {str(e)}"}
        except Exception as e:
            return {"error": f"{ERROR_MESSAGES[ERROR_AI_PROVIDER_ERROR]}: {str(e)}"}

    async def _generate_claude(self, messages: List[Dict], api_model_name: str,
                             max_tokens: int, temperature: float) -> Dict[str, Any]:
        """Generate content using Claude API"""
        try:
            # Convert messages format for Claude
            system_message = ""
            claude_messages = []
            
            for msg in messages:
                if msg["role"] == "system":
                    system_message = msg["content"]
                else:
                    claude_messages.append({
                        "role": msg["role"],
                        "content": msg["content"]
                    })
            
            kwargs = {
                "model": api_model_name,
                "messages": claude_messages,
                "max_tokens": max_tokens,
                "temperature": temperature
            }
            
            if system_message:
                kwargs["system"] = system_message
                
            response = await self.clients["Claude"].messages.create(**kwargs)
            
            return {
                "text": response.content[0].text,
                "usage": {
                    "prompt_tokens": response.usage.input_tokens,
                    "completion_tokens": response.usage.output_tokens,
                    "total_tokens": response.usage.input_tokens + response.usage.output_tokens
                },
                "raw": response
            }
        except Exception as e:
            return {"error": f"Claude API error: {str(e)}"}

    async def _generate_gemini(self, messages: List[Dict], api_model_name: str,
                             max_tokens: int, temperature: float) -> Dict[str, Any]:
        """Generate content using Gemini API"""
        try:
            model = genai.GenerativeModel(api_model_name)
            
            # Convert messages to Gemini format
            prompt_text = ""
            for msg in messages:
                role = "User" if msg["role"] == "user" else "Assistant"
                prompt_text += f"{role}: {msg['content']}\n\n"
            
            response = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: model.generate_content(
                    prompt_text,
                    generation_config=genai.types.GenerationConfig(
                        max_output_tokens=max_tokens,
                        temperature=temperature
                    )
                )
            )
            
            return {
                "text": response.text,
                "usage": {
                    "prompt_tokens": response.usage_metadata.prompt_token_count,
                    "completion_tokens": response.usage_metadata.candidates_token_count,
                    "total_tokens": response.usage_metadata.total_token_count
                } if hasattr(response, 'usage_metadata') else None,
                "raw": response
            }
        except Exception as e:
            return {"error": f"Gemini API error: {str(e)}"}

    async def _generate_deepseek(self, messages: List[Dict], api_model_name: str,
                               max_tokens: int, temperature: float) -> Dict[str, Any]:
        """Generate content using DeepSeek API"""
        try:
            response = await self.clients["DeepSeek"].chat.completions.create(
                model=api_model_name,
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature
            )
            return {
                "text": response.choices[0].message.content,
                "usage": response.usage.dict() if response.usage else None,
                "raw": response
            }
        except Exception as e:
            return {"error": f"DeepSeek API error: {str(e)}"}

    async def generate_content(self,
                               prompt: str,
                               model_name: str,
                               provider: str,
                               context_messages: List[Dict[str, str]] = None,
                               max_tokens: Optional[int] = None,
                               temperature: float = DEFAULT_TEMPERATURE,
                               system_prompt: Optional[str] = None) -> Dict[str, Any]:
        """Generate content using the appropriate provider"""
        if not prompt.strip():
            return {"error": ERROR_MESSAGES[ERROR_EMPTY_QUERY_PROVIDED]}

        if not self._validate_model(model_name, provider):
            return {"error": ERROR_MESSAGES[ERROR_INVALID_MODEL]}

        api_model_name = self._get_api_model_name(model_name, provider)
        if not api_model_name:
            return {"error": ERROR_MESSAGES[ERROR_INVALID_MODEL]}

        if provider == "OpenAI" and (self._is_gpt5_model(api_model_name)):
            if not HTTPX_AVAILABLE:
                return {"error": "httpx library required for GPT-5 models. Install with: pip install httpx"}
            if not self.provider_keys.get("OpenAI"):
                return {"error": ERROR_MESSAGES[ERROR_AI_API_KEY_NOT_CONFIGURED]}
        elif provider not in self.clients:
            return {"error": f"{provider} client not available. Check API key and library installation."}

        if max_tokens is None:
            max_tokens = self._calculate_optimal_max_tokens(model_name, provider, context_messages)

        messages = self._build_messages(prompt, context_messages, system_prompt)

        # Route to appropriate provider
        try:
            if provider == "OpenAI":
                result = await self._generate_openai(messages, api_model_name, max_tokens, temperature)
            elif provider == "Claude":
                result = await self._generate_claude(messages, api_model_name, max_tokens, temperature)
            elif provider == "Gemini":
                result = await self._generate_gemini(messages, api_model_name, max_tokens, temperature)
            elif provider == "DeepSeek":
                result = await self._generate_deepseek(messages, api_model_name, max_tokens, temperature)
            else:
                return {"error": f"Unsupported provider: {provider}"}

            if "error" not in result:
                # Calculate token counts
                token_counts = self._calculate_token_counts(
                    messages=messages,
                    output_text=result.get("text", ""),
                    api_model_name=api_model_name,
                    usage=result.get("usage")
                )
                
                result.update({
                    "model_used": model_name,
                    "provider": provider,
                    "api_model_name": api_model_name,
                    "input_tokens": token_counts["input_tokens"],
                    "output_tokens": token_counts["output_tokens"],
                    "total_tokens": token_counts["total_tokens"]
                })
            
            return result

        except Exception as e:
            return {"error": ERROR_MESSAGES[ERROR_AI_REQUEST_FAILED]}

    async def generate_content_stream(self,
                                    prompt: str,
                                    model_name: str,
                                    provider: str,
                                    context_messages: List[Dict[str, str]] = None,
                                    max_tokens: Optional[int] = None,
                                    temperature: float = DEFAULT_TEMPERATURE,
                                    system_prompt: Optional[str] = None) -> Dict[str, Any]:
        """Generate streaming content using the appropriate provider
        
        Args:
            prompt: Input prompt text
            model_name: Model name to use
            provider: AI provider name
            context_messages: Optional context messages for conversation
            max_tokens: Optional max tokens for response
            temperature: Response temperature parameter
            system_prompt: Optional system prompt
            
        Returns:
            Dictionary with stream generator and metadata
        """
        if not prompt.strip():
            return {"error": ERROR_MESSAGES[ERROR_EMPTY_QUERY_PROVIDED]}

        if not self._validate_model(model_name, provider):
            return {"error": ERROR_MESSAGES[ERROR_INVALID_MODEL]}

        api_model_name = self._get_api_model_name(model_name, provider)
        if not api_model_name:
            return {"error": ERROR_MESSAGES[ERROR_INVALID_MODEL]}

        if provider == "OpenAI" and (self._is_gpt5_model(api_model_name)):
            if not HTTPX_AVAILABLE:
                return {"error": "httpx library required for GPT-5 models. Install with: pip install httpx"}
            if not self.provider_keys.get("OpenAI"):
                return {"error": ERROR_MESSAGES[ERROR_AI_API_KEY_NOT_CONFIGURED]}
        elif provider not in self.clients:
            return {"error": f"{provider} client not available. Check API key and library installation."}

        if max_tokens is None:
            max_tokens = self._calculate_optimal_max_tokens(model_name, provider, context_messages)

        messages = self._build_messages(prompt, context_messages, system_prompt)
        try:
            async def stream_generator() -> AsyncGenerator[str, None]:
                try:
                    if provider == "OpenAI":
                        if self._is_gpt5_model(api_model_name):
                            if not HTTPX_AVAILABLE:
                                yield f"Error: {ERROR_MESSAGES[ERROR_AI_REQUEST_FAILED]}: httpx library required for GPT-5 streaming. Install with: pip install httpx"
                                return
                            
                            if not self.provider_keys.get("OpenAI"):
                                yield f"Error: {ERROR_MESSAGES[ERROR_AI_API_KEY_NOT_CONFIGURED]}"
                                return
                            
                            input_text = ""
                            for msg in messages:
                                role = msg.get("role", "user")
                                content = msg.get("content", "")
                                if role == "system":
                                    input_text += f"System: {content}\n\n"
                                elif role == "user":
                                    input_text += f"User: {content}\n\n"
                                elif role == "assistant":
                                    input_text += f"Assistant: {content}\n\n"
                            input_text = input_text.rstrip("\n")
                            
                            import httpx
                            try:
                                async with httpx.AsyncClient(timeout=None) as client:
                                    request_payload = {
                                        "model": api_model_name,
                                        "input": input_text,
                                        "max_output_tokens": max_tokens,
                                        "stream": True
                                    }
                                    
                                    async with client.stream(
                                        "POST",
                                        "https://api.openai.com/v1/responses",
                                        headers={
                                            "Authorization": f"Bearer {self.provider_keys.get('OpenAI')}",
                                            "Content-Type": "application/json"
                                        },
                                        json=request_payload
                                    ) as response:
                                        if response.status_code != 200:
                                            try:
                                                error_text = await response.aread()
                                                error_data = json.loads(error_text.decode()) if error_text else {}
                                                error_msg = error_data.get("error", {})
                                                if isinstance(error_msg, dict):
                                                    error_message = error_msg.get("message", f"HTTP {response.status_code}")
                                                else:
                                                    error_message = str(error_msg) if error_msg else f"HTTP {response.status_code}"
                                                yield f"Error: {ERROR_MESSAGES[ERROR_AI_PROVIDER_ERROR]}: {error_message}"
                                                return
                                            except (ValueError, KeyError, json.JSONDecodeError):
                                                yield f"Error: {ERROR_MESSAGES[ERROR_AI_PROVIDER_ERROR]}: HTTP {response.status_code}"
                                                return
                                        
                                        async for line in response.aiter_lines():
                                            print("-------------------------------------")
                                            print(line)
                                            print("-------------------------------------")
                                            if not line or not line.startswith("data:"):
                                                continue
                                            
                                            data = line.replace("data:", "").strip()
                                            if data == "[DONE]":
                                                break
                                            
                                            try:
                                                event = json.loads(data)
                                                if isinstance(event, dict) and event.get("type") == "response.output_text.delta":
                                                    delta = event.get("delta", "")
                                                    if delta:
                                                        yield delta
                                            except (json.JSONDecodeError, KeyError, ValueError):
                                                continue
                                        
                            except httpx.TimeoutException:
                                yield f"Error: {ERROR_MESSAGES[ERROR_AI_REQUEST_FAILED]}: Request timeout"
                            except httpx.HTTPStatusError as e:
                                try:
                                    error_data = e.response.json()
                                    error_msg = error_data.get("error", {})
                                    if isinstance(error_msg, dict):
                                        error_message = error_msg.get("message", str(e))
                                    else:
                                        error_message = str(error_msg) if error_msg else str(e)
                                    yield f"Error: {ERROR_MESSAGES[ERROR_AI_PROVIDER_ERROR]}: {error_message}"
                                except (ValueError, KeyError):
                                    yield f"Error: {ERROR_MESSAGES[ERROR_AI_PROVIDER_ERROR]}: {str(e)}"
                            except httpx.RequestError as e:
                                yield f"Error: {ERROR_MESSAGES[ERROR_AI_REQUEST_FAILED]}: {str(e)}"
                            except Exception as e:
                                yield f"Error: {ERROR_MESSAGES[ERROR_AI_PROVIDER_ERROR]}: {str(e)}"
                        
                        else:
                            stream = await self.clients["OpenAI"].chat.completions.create(
                                model=api_model_name,
                                messages=messages,
                                max_tokens=max_tokens,
                                temperature=temperature,
                                stream=True
                            )
                            async for chunk in stream:
                                if chunk.choices[0].delta.content:
                                    yield chunk.choices[0].delta.content

                    elif provider == "Claude":
                        system_message = ""
                        claude_messages = []
                        
                        for msg in messages:
                            if msg["role"] == "system":
                                system_message = msg["content"]
                            else:
                                claude_messages.append({
                                    "role": msg["role"],
                                    "content": msg["content"]
                                })
                        
                        kwargs = {
                            "model": api_model_name,
                            "messages": claude_messages,
                            "max_tokens": max_tokens,
                            "temperature": temperature
                        }
                        
                        if system_message:
                            kwargs["system"] = system_message

                        async with self.clients["Claude"].messages.stream(**kwargs) as stream:
                            async for text in stream.text_stream:
                                yield text

                    elif provider == "DeepSeek":
                        stream = await self.clients["DeepSeek"].chat.completions.create(
                            model=api_model_name,
                            messages=messages,
                            max_tokens=max_tokens,
                            temperature=temperature,
                            stream=True
                        )
                        async for chunk in stream:
                            if chunk.choices[0].delta.content:
                                yield chunk.choices[0].delta.content

                    else:
                        # For providers without streaming, simulate it
                        result = await self.generate_content(
                            prompt, model_name, provider, context_messages, max_tokens, temperature
                        )
                        if "error" in result:
                            yield f"Error: {result['error']}"
                        else:
                            content = result["text"]
                            chunk_size = 50
                            for i in range(0, len(content), chunk_size):
                                chunk = content[i:i + chunk_size]
                                yield chunk
                                await asyncio.sleep(0.05)

                except Exception as e:
                    yield f"Streaming error: {str(e)}"

            return {
                "stream": stream_generator(),
                "model_used": model_name,
                "provider": provider,
                "api_model_name": api_model_name
            }

        except Exception as e:
            return {"error": f"Streaming error: {str(e)}"}

    def get_available_models(self, provider: str) -> List[Dict[str, Any]]:
        """Get available models for a provider"""
        provider_models = {
            "OpenAI": OPENAI_MODELS,
            "Gemini": GEMINI_MODELS,
            "Claude": CLAUDE_MODELS,
            "DeepSeek": DEEPSEEK_MODELS
        }
        return provider_models.get(provider, [])

    def get_provider_info(self) -> Dict[str, Any]:
        """Get information about all providers and their models"""
        return {
            "providers": list(PROVIDERS.values()),
            "models": {
                provider: self.get_available_models(provider)
                for provider in PROVIDERS.values()
            },
            "available_clients": list(self.clients.keys())
        }

    def check_model_availability(self, model_name: str, provider: str) -> Dict[str, Any]:
        """Check if a model is available and properly configured"""
        if not self._validate_model(model_name, provider):
            return {
                "available": False,
                "reason": "Model not found in configuration"
            }

        if provider not in self.clients:
            required_libs = {
                "OpenAI": "pip install openai",
                "Claude": "pip install anthropic",
                "Gemini": "pip install google-generativeai",
                "DeepSeek": "pip install openai (uses OpenAI-compatible API)"
            }
            return {
                "available": False,
                "reason": f"Client not available. Install required library: {required_libs.get(provider, 'Unknown')}"
            }

        api_model_name = self._get_api_model_name(model_name, provider)
        if not api_model_name:
            return {
                "available": False,
                "reason": "Unable to map to API model name"
            }

        return {
            "available": True,
            "api_model_name": api_model_name,
            "client_available": True
        }
