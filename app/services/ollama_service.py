"""
Ollama Service
Handles communication with Ollama API for local model content generation
"""

from typing import Dict, Any, Optional, List
import logging
import httpx
import time
from app.core.config import settings
from app.constants.error_types import (
    ERROR_AI_PROVIDER_ERROR,
    ERROR_EMPTY_QUERY_PROVIDED,
    ERROR_AI_MODEL_NOT_FOUND
)
from app.constants.error_messages import ERROR_MESSAGES

logger = logging.getLogger(__name__)


class OllamaService:
    """
    Service for interacting with Ollama API for local model inference
    """
    
    def __init__(self, db_session=None):
        """
        Initialize Ollama service
        
        Args:
            db_session: SQLAlchemy database session (optional, for consistency with other services)
        """
        self.base_url = settings.ollama_base_url
        self.timeout = settings.ollama_timeout
    
    async def generate_content(
        self,
        user_query: str,
        model_name: str,
        max_tokens: int = None,
        temperature: float = 0.7,
        system_prompt: Optional[str] = None,
        context_messages: List[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        Generate content using Ollama API
        
        Args:
            user_query: User's input query
            model_name: Model name to use (e.g., 'deepseek-coder:1.3b-base-q4_k_m')
            max_tokens: Maximum tokens for response
            temperature: Response creativity (0-1)
            system_prompt: Optional system prompt
            context_messages: List of context messages for conversation
            
        Returns:
            Generated content response
        """
        if not user_query or not user_query.strip():
            return {
                "error": ERROR_MESSAGES.get(ERROR_EMPTY_QUERY_PROVIDED, "Empty query provided"),
                "content": None,
                "model_used": model_name
            }
        
        messages = []
        
        if system_prompt:
            messages.append({
                "role": "system",
                "content": system_prompt
            })
        
        if context_messages:
            messages.extend(context_messages)
        
        messages.append({
            "role": "user",
            "content": user_query
        })
        
        options: Dict[str, Any] = {
            "temperature": temperature,
            "num_ctx": getattr(settings, 'OLLAMA_NUM_CTX', 4096),
            "top_k": 40,
            "top_p": 0.9,
            "repeat_penalty": 1.1,
            "tfs_z": 1.0,
            "typical_p": 1.0,
            "mirostat": 0,
            "mirostat_eta": 0.1,
            "mirostat_tau": 5.0
        }

        num_thread = getattr(settings, 'OLLAMA_NUM_THREAD', 8)
        if num_thread:
            options["num_thread"] = num_thread
        
        num_batch = getattr(settings, 'OLLAMA_NUM_BATCH', 512)
        if num_batch:
            options["num_batch"] = num_batch

        payload = {
            "model": model_name,
            "messages": messages,
            "stream": False,
            "options": options
        }

        # keep_alive must be at the top level for Ollama REST API - keep model in memory
        payload["keep_alive"] = getattr(settings, 'OLLAMA_KEEP_ALIVE', '24h')
        
        if max_tokens:
            payload["options"]["num_predict"] = max_tokens
        elif getattr(settings, 'OLLAMA_NUM_PREDICT_CAP', None):
            payload["options"]["num_predict"] = settings.OLLAMA_NUM_PREDICT_CAP
        
        try:
            url = f"{self.base_url}/api/chat"
            start_time = time.time()
            logger.info(f"[Ollama DEBUG] Request started - Model: {model_name}, Query length: {len(user_query)}, Options: {options}, Keep-alive: {payload.get('keep_alive')}")
            
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                request_start = time.time()
                response = await client.post(url, json=payload)
                request_time = time.time() - request_start
                elapsed = time.time() - start_time
                
                logger.info(f"[Ollama DEBUG] HTTP request completed in {request_time:.2f}s, Total elapsed: {elapsed:.2f}s, Status: {response.status_code}")
                
                if response.status_code != 200:
                    logger.error(f"[Ollama DEBUG] Error response: {response.text}")
                    return {
                        "error": f"Ollama API error: {response.status_code} - {response.text}",
                        "content": None,
                        "model_used": model_name
                    }
                
                parse_start = time.time()
                data = response.json()
                parse_time = time.time() - parse_start
                content = data.get("message", {}).get("content", "")
                
                eval_count = data.get("eval_count", "N/A")
                prompt_eval_count = data.get("prompt_eval_count", "N/A")
                total_duration = data.get("total_duration", "N/A")
                eval_duration = data.get("eval_duration", "N/A")
                prompt_eval_duration = data.get("prompt_eval_duration", "N/A")
                
                logger.info(f"[Ollama DEBUG] Total time: {elapsed:.2f}s | Parse time: {parse_time:.3f}s")
                logger.info(f"[Ollama DEBUG] Response length: {len(content)} chars")
                logger.info(f"[Ollama DEBUG] Token counts - Prompt: {prompt_eval_count}, Generated: {eval_count}")
                logger.info(f"[Ollama DEBUG] Ollama durations - Total: {total_duration}, Eval: {eval_duration}, Prompt eval: {prompt_eval_duration}")
                
                return {
                    "content": content,
                    "model_used": model_name,
                    "input_tokens": prompt_eval_count if isinstance(prompt_eval_count, int) else 0,
                    "output_tokens": eval_count if isinstance(eval_count, int) else 0,
                    "total_tokens": (prompt_eval_count if isinstance(prompt_eval_count, int) else 0) + (eval_count if isinstance(eval_count, int) else 0),
                    "error": None
                }
                
        except httpx.TimeoutException:
            return {
                "error": "Ollama API timeout - the request took too long to complete",
                "content": None,
                "model_used": model_name
            }
        except httpx.ConnectError:
            return {
                "error": "Cannot connect to Ollama service. Please ensure Ollama is running.",
                "content": None,
                "model_used": model_name
            }
        except Exception as e:
            logger.error(f"Error generating content with Ollama: {str(e)}")
            return {
                "error": ERROR_MESSAGES.get(ERROR_AI_PROVIDER_ERROR, f"Failed to communicate with Ollama: {str(e)}"),
                "content": None,
                "model_used": model_name
            }

    async def generate_content_stream(
        self,
        user_query: str,
        model_name: str,
        max_tokens: int = None,
        temperature: float = 0.7,
        system_prompt: Optional[str] = None,
        context_messages: List[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        if not user_query or not user_query.strip():
            return {
                "error": ERROR_MESSAGES.get(ERROR_EMPTY_QUERY_PROVIDED, "Empty query provided"),
                "content": None,
                "model_used": model_name
            }

        messages: List[Dict[str, str]] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        if context_messages:
            messages.extend(context_messages)
        messages.append({"role": "user", "content": user_query})

        options: Dict[str, Any] = {
            "temperature": temperature,
            "num_ctx": getattr(settings, 'OLLAMA_NUM_CTX', 4096),
            "top_k": 40,
            "top_p": 0.9,
            "repeat_penalty": 1.1,
            "tfs_z": 1.0,
            "typical_p": 1.0,
            "mirostat": 0,
            "mirostat_eta": 0.1,
            "mirostat_tau": 5.0
        }
        
        num_thread = getattr(settings, 'OLLAMA_NUM_THREAD', 8)
        if num_thread:
            options["num_thread"] = num_thread
        
        num_batch = getattr(settings, 'OLLAMA_NUM_BATCH', 512)
        if num_batch:
            options["num_batch"] = num_batch
            
        if max_tokens:
            options["num_predict"] = max_tokens
        elif getattr(settings, 'OLLAMA_NUM_PREDICT_CAP', None):
            options["num_predict"] = settings.OLLAMA_NUM_PREDICT_CAP

        payload = {
            "model": model_name,
            "messages": messages,
            "stream": True,
            "options": options,
            "keep_alive": getattr(settings, 'OLLAMA_KEEP_ALIVE', '24h')
        }

        async def stream_gen():
            try:
                url = f"{self.base_url}/api/chat"
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    async with client.stream('POST', url, json=payload) as response:
                        if response.status_code != 200:
                            err = await response.aread()
                            yield f"Error: {response.status_code} - {err.decode()}"
                            return
                        async for line in response.aiter_lines():
                            if not line:
                                continue
                            try:
                                import json as _json
                                data = _json.loads(line)
                                chunk = data.get("message", {}).get("content", "")
                                if chunk:
                                    yield chunk
                                if data.get("done"):
                                    break
                            except Exception:
                                continue
            except Exception as e:
                yield f"Error: {str(e)}"

        return {
            "stream": stream_gen(),
            "model_used": model_name,
            "provider": "Ollama",
            "error": None
        }

