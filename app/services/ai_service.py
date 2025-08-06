# backend/app/services/ai_service.py
import os
import httpx
from dotenv import load_dotenv
from typing import List, Dict

load_dotenv()


class AIService:
    def __init__(self):
        self.openai_api_key = os.getenv("OPENAI_API_KEY")
        self.anthropic_api_key = os.getenv("ANTHROPIC_API_KEY")
        self.gemini_api_key = os.getenv("GEMINI_API_KEY")
        self.http_client = httpx.AsyncClient(timeout=60.0)

    # --- MODIFIED: Accepts a list of messages ---
    async def get_openai_response(self, messages: List[Dict[str, str]], model_id: str = "gpt-4o", max_tokens: int = 2000):
        """Get response from OpenAI GPT model using conversation history"""
        try:
            headers = {
                "Authorization": f"Bearer {self.openai_api_key}",
                "Content-Type": "application/json"
            }
            data = {
                "model": model_id,
                "messages": messages,  # <-- Pass the entire message history
                "max_tokens": max_tokens,
                "temperature": 0.7
            }
            response = await self.http_client.post(
                "https://api.openai.com/v1/chat/completions",
                headers=headers,
                json=data
            )
            response.raise_for_status()
            result = response.json()
            return {
                "content": result["choices"][0]["message"]["content"],
                "model_used": result.get("model", model_id),
                "usage": result.get("usage", {})
            }
        except httpx.HTTPStatusError as e:
            raise Exception(f"OpenAI API error: {e.response.status_code} - {e.response.text}")
        except Exception as e:
            raise Exception(f"OpenAI service error: {str(e)}")

    # --- MODIFIED: Accepts a list of messages ---
    async def get_anthropic_response(self, messages: List[Dict[str, str]], model_id: str = "claude-3-sonnet-20240229",
                                     max_tokens: int = 2000):
        """Get response from Anthropic Claude model using conversation history"""
        try:
            headers = {
                "x-api-key": self.anthropic_api_key,
                "Content-Type": "application/json",
                "anthropic-version": "2023-06-01"
            }
            data = {
                "model": model_id,
                "max_tokens": max_tokens,
                "messages": messages  # <-- Pass the entire message history
            }
            response = await self.http_client.post(
                "https://api.anthropic.com/v1/messages",
                headers=headers,
                json=data
            )
            response.raise_for_status()
            result = response.json()
            return {
                "content": result["content"][0]["text"],
                "model_used": result.get("model", model_id),
                "usage": result.get("usage", {})
            }
        except httpx.HTTPStatusError as e:
            raise Exception(f"Anthropic API error: {e.response.status_code} - {e.response.text}")
        except Exception as e:
            raise Exception(f"Anthropic service error: {str(e)}")

    # --- MODIFIED: Accepts a list of messages and formats them for Gemini ---
    async def get_gemini_response(self, messages: List[Dict[str, str]], model_id: str = "gemini-1.5-flash", max_tokens: int = 2000):
        """Get response from Google Gemini model using conversation history"""
        if not self.gemini_api_key:
            raise Exception("GEMINI_API_KEY environment variable not set.")

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent?key={self.gemini_api_key}"

        # Convert standard message format to Gemini's 'contents' format
        contents = []
        for msg in messages:
            # Gemini uses "model" for the assistant's role
            role = "model" if msg["role"] == "assistant" else "user"
            contents.append({"role": role, "parts": [{"text": msg["content"]}]})

        try:
            headers = {"Content-Type": "application/json"}
            data = {
                "contents": contents, # <-- Pass the formatted history
                "generationConfig": {
                    "temperature": 0.7,
                    "maxOutputTokens": max_tokens,
                }
            }
            response = await self.http_client.post(url, headers=headers, json=data)
            response.raise_for_status()
            result = response.json()
            return {
                "content": result["candidates"][0]["content"]["parts"][0]["text"],
                "model_used": model_id,
                "usage": {}
            }
        except httpx.HTTPStatusError as e:
            error_details = e.response.json().get("error", {}).get("message", e.response.text)
            raise Exception(f"Gemini API error: {e.response.status_code} - {error_details}")
        except (KeyError, IndexError):
            raise Exception(f"Gemini service error: Could not parse response. Full response: {response.text}")
        except Exception as e:
            raise Exception(f"An unexpected Gemini service error occurred: {str(e)}")

    async def close(self):
        """Close the HTTP client"""
        await self.http_client.aclose()