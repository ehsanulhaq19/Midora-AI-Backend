"""
Query Categorization and Ranking Service
Uses OpenAI GPT-3.5 Turbo to categorize queries and select appropriate AI models based on ranking
"""

import logging
import json
import re
from sqlalchemy.orm import Session
from typing import Dict, Any, List
import time
from app.services.openai_service import OpenAIService
from app.services.local_llm_service import LocalLLMService
from app.services.query_category_service import QueryCategoryService
from app.services.ai_service_provider_service import AiServiceProviderService
from app.services.user_available_ai_models_service import UserAvailableAiModelsService
from app.repositories.ai_model_query_category_repository import AiModelQueryCategoryRepository
from app.repositories.ai_model_repository import AiModelRepository
from app.repositories.ai_service_provider_repository import AiServiceProviderRepository
from app.constants.prompts import get_query_categorization_system_prompt
from app.utils.response_handler import create_error_response
from app.constants.error_types import ERROR_QUERY_CATEGORIZATION_FAILED

logger = logging.getLogger(__name__)


class QueryCategorizationService:
    """
    Service for categorizing queries and selecting appropriate AI models based on ranking.
    Uses OpenAI GPT-3.5 Turbo for categorization and the ranking system for model selection.
    """

    def __init__(self, db: Session):
        """
        Initialize QueryCategorizationService with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.openai_service = OpenAIService(db)
        self.local_llm_service = LocalLLMService(db)
        self.query_category_service = QueryCategoryService(db)
        self.ai_service_provider_service = AiServiceProviderService(db)
        self.user_available_ai_models_service = UserAvailableAiModelsService(db)
        self.ai_model_query_category_repo = AiModelQueryCategoryRepository(db)
        self.ai_model_repo = AiModelRepository(db)
        self.ai_service_provider_repo = AiServiceProviderRepository(db)

    def _parse_json_response(self, content: str) -> Dict[str, Any]:
        """
        Parse JSON response from AI with robust error handling.
        Handles malformed JSON that may contain unescaped quotes, backticks, or code blocks.
        
        Args:
            content: Raw content string from AI response
            
        Returns:
            Parsed JSON dictionary
            
        Raises:
            json.JSONDecodeError: If JSON cannot be parsed after all attempts
        """
        content_clean = content.strip()
        if content_clean.startswith("```json"):
            content_clean = content_clean[7:]
        elif content_clean.startswith("```"):
            content_clean = content_clean[3:]
        
        if content_clean.endswith("```"):
            content_clean = content_clean[:-3]
        
        content_clean = content_clean.strip()
        
        try:
            return json.loads(content_clean)
        except json.JSONDecodeError as e:
            logger.warning(f"Standard JSON parsing failed, attempting robust parsing: {str(e)}")
            
            try:
                parsed_data = self._extract_json_fields(content_clean)
                if parsed_data:
                    return parsed_data
            except Exception as extract_error:
                logger.warning(f"Field extraction failed: {str(extract_error)}")
            
            try:
                json_match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', content_clean, re.DOTALL)
                if json_match:
                    json_str = json_match.group(0)
                    return json.loads(json_str)
            except (json.JSONDecodeError, AttributeError):
                pass
            
            raise e

    def _extract_json_fields(self, content: str) -> Dict[str, Any]:
        """
        Extract JSON fields from malformed JSON by parsing each field individually.
        This handles cases where ai_message contains complex content with quotes and backticks.
        
        Args:
            content: Potentially malformed JSON string
            
        Returns:
            Dictionary with extracted fields or None if extraction fails
        """
        try:
            result = {}
            
            category_match = re.search(r'"category"\s*:\s*"([^"]+)"', content)
            if category_match:
                result["category"] = category_match.group(1)
            
            rank_match = re.search(r'"rank"\s*:\s*(\d+)', content)
            if rank_match:
                result["rank"] = int(rank_match.group(1))
            
            ai_message_start = content.find('"ai_message"')
            if ai_message_start != -1:
                colon_pos = content.find(':', ai_message_start)
                if colon_pos != -1:
                    quote_start = content.find('"', colon_pos)
                    if quote_start != -1:
                        quote_start += 1
                        
                        closing_brace_pos = content.rfind('}')
                        if closing_brace_pos == -1:
                            closing_brace_pos = len(content)
                        
                        quote_end = self._find_closing_quote(content, quote_start, closing_brace_pos)
                        if quote_end == -1:
                            quote_end = closing_brace_pos - 1
                        
                        if quote_end > quote_start:
                            ai_message_content = content[quote_start:quote_end]
                            
                            if ai_message_content:
                                ai_message_content = self._unescape_json_string(ai_message_content)
                                result["ai_message"] = ai_message_content
            
            # Extract output_file_format field (improved regex to handle null, strings, and whitespace)
            output_file_format_match = re.search(r'"output_file_format"\s*:\s*(?:"([^"]+)"|(null))', content, re.IGNORECASE)
            if output_file_format_match:
                # Group 1 is the string value, Group 2 is "null"
                format_value = output_file_format_match.group(1) if output_file_format_match.group(1) else None
                result["output_file_format"] = format_value
            else:
                # Also try to find it without quotes around the value (for malformed JSON)
                output_file_format_alt = re.search(r'"output_file_format"\s*:\s*([^,\s}]+)', content, re.IGNORECASE)
                if output_file_format_alt:
                    alt_value = output_file_format_alt.group(1).strip().strip('"').strip("'")
                    if alt_value.lower() != 'null':
                        result["output_file_format"] = alt_value
                    else:
                        result["output_file_format"] = None
            
            if len(result) >= 2:
                return result
            
            return None
        except Exception as e:
            logger.warning(f"Failed to extract JSON fields: {str(e)}")
            return None

    def _find_closing_quote(self, content: str, start_pos: int, end_pos: int) -> int:
        """
        Find the closing quote for a JSON string, handling escaped quotes.
        A quote is considered the closing quote if it's not escaped (preceded by even number of backslashes).
        
        Args:
            content: Content string
            start_pos: Start position after opening quote
            end_pos: Maximum position to search (before closing brace)
            
        Returns:
            Position of closing quote, or -1 if not found
        """
        try:
            pos = start_pos
            while pos < end_pos and pos < len(content):
                if content[pos] == '"':
                    backslash_count = 0
                    check_pos = pos - 1
                    while check_pos >= start_pos and content[check_pos] == '\\':
                        backslash_count += 1
                        check_pos -= 1
                    
                    if backslash_count % 2 == 0:
                        return pos
                pos += 1
            
            return -1
        except Exception as e:
            logger.warning(f"Failed to find closing quote: {str(e)}")
            return -1

    def _unescape_json_string(self, escaped_str: str) -> str:
        """
        Unescape JSON string, handling common escape sequences.
        
        Args:
            escaped_str: Escaped JSON string
            
        Returns:
            Unescaped string
        """
        try:
            unescaped = escaped_str
            unescaped = unescaped.replace('\\n', '\n')
            unescaped = unescaped.replace('\\r', '\r')
            unescaped = unescaped.replace('\\t', '\t')
            unescaped = unescaped.replace('\\"', '"')
            unescaped = unescaped.replace('\\\\', '\\')
            return unescaped
        except Exception as e:
            logger.warning(f"Failed to unescape string: {str(e)}")
            return escaped_str

    async def categorize_and_rank_query(self, query: str, recent_messages_context: str = "", user_id: int = None, user_data: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Categorize query and assign complexity rank using OpenAI GPT-3.5 Turbo.
        
        Flow:
        1. Get all available categories from database
        2. Use OpenAI GPT-3.5 Turbo to categorize and rank the query
        3. If unethical: Return error response
        4. If rank ≤ 30: Return AI message (query answered by OpenAI)
        5. If rank > 30: Return models list based on ranking
        
        Args:
            query: User query to categorize
            recent_messages_context: Optional formatted string with recent conversation context
            user_id: Optional user ID to filter available models based on credits
            
        Returns:
            Dict with type, category, rank, models, and ai_message
        """
        try:
            all_categories_result = self.query_category_service.get_all_query_categories()
            if not all_categories_result.get("success"):
                logger.error("Failed to retrieve query categories")
                return create_error_response(
                    ERROR_QUERY_CATEGORIZATION_FAILED,
                    "Failed to retrieve query categories"
                )
            
            categories = all_categories_result.get("data", [])
            category_names = [cat.name for cat in categories]
            category_names.append("unethical")
            categories_text = "\n".join([f"- {name}" for name in category_names])
            
            if user_id:
                available_models = self.user_available_ai_models_service.get_user_available_ai_models(user_id)
            else:
                available_models = []
            
            available_models_filtered = [
                model for model in available_models 
                if model.get("available", True) is not False
            ]
            
            logger.info(f"Filtered {len(available_models_filtered)} available models out of {len(available_models)} total models for user_id: {user_id}")
            
            models_text = "\n".join([
                f"- {model['model_name']}, Input Cost: ${model['input_cost_per_million']}/1M tokens, Output Cost: ${model['output_cost_per_million']}/1M tokens)"
                for model in available_models_filtered
            ])
            
            system_prompt = get_query_categorization_system_prompt(
                categories=categories_text,
                models=models_text if models_text else "No models available",
                recent_messages_context=recent_messages_context if recent_messages_context else "",
                user_data=user_data
            )

            start_time = time.time()
            categorization_result = await self.local_llm_service.generate_content(
                user_query=query,
                provider="openai",
                model_name="GPT-3.5 Turbo",
                max_tokens=500,
                system_prompt=system_prompt
            )
            end_time = time.time()
            print("----------------------------------time taken for categorization----------------------------------", end_time - start_time)
            logger.info(f"OpenAI categorization result: {categorization_result}")
            
            if categorization_result.get("error"):
                logger.error(f"OpenAI categorization failed: {categorization_result.get('error')}")
                return create_error_response(
                    ERROR_QUERY_CATEGORIZATION_FAILED,
                    "Failed to categorize query"
                )
            content = categorization_result.get("content", "")
            input_tokens = categorization_result.get("input_tokens", 0)
            output_tokens = categorization_result.get("output_tokens", 0)
            output_file_format = categorization_result.get("output_file_format", None)
            try:
                logger.info(f"Attempting to parse categorization JSON: {content[:200]}...")
                categorization_data = self._parse_json_response(content)
                logger.info(f"Parsed categorization data: {categorization_data}")
                # Ensure output_file_format is extracted even if JSON parsing succeeded but field is missing
                if "output_file_format" not in categorization_data:
                    logger.warning("output_file_format not found in parsed JSON, attempting field extraction")
                    format_match = re.search(r'"output_file_format"\s*:\s*(?:"([^"]+)"|(null))', content, re.IGNORECASE)
                    if format_match:
                        format_value = format_match.group(1) if format_match.group(1) else None
                        categorization_data["output_file_format"] = format_value
                        logger.info(f"Extracted output_file_format via regex: {format_value}")
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse OpenAI response: {content[:500]}, Error: {str(e)}")
                try:
                    extracted_data = self._extract_json_fields(content)
                    if extracted_data and "category" in extracted_data and "rank" in extracted_data:
                        categorization_data = extracted_data
                        if "ai_message" not in categorization_data or not categorization_data["ai_message"]:
                            categorization_data["ai_message"] = "I'm processing your request. Please wait while I generate a detailed response."
                        logger.info(f"Extracted categorization data using field extraction: {categorization_data}")
                    else:
                        raise json.JSONDecodeError("Could not extract required fields", content, 0)
                except (json.JSONDecodeError, AttributeError, ValueError) as extract_error:
                    logger.error(f"Failed to extract data using field extraction: {str(extract_error)}")
                    return {
                        "type": "fallback",
                        "query_category": "general",
                        "rank": 25,
                        "ai_message": "I apologize, but I had trouble understanding the categorization response. Please try rephrasing your question.",
                        "output_file_format": None,
                        "models": [],
                        "input_tokens": input_tokens,
                        "output_tokens": output_tokens
                    }
            category = categorization_data.get("category", "").lower()
            rank = categorization_data.get("rank", 0)
            ai_message = categorization_data.get("ai_message", "")
            model_name = categorization_data.get("model_name", "")
            output_file_format = categorization_data.get("output_file_format")
            
            logger.info(f"Extracted model_name: {model_name}, output_file_format: {output_file_format} (type: {type(output_file_format)})")
            if category == "unethical":
                return {
                    "type": "error",
                    "query_category": "unethical",
                    "rank": 0,
                    "ai_message": ai_message or "I cannot assist with this request as it may involve harmful, illegal, or unethical content.",
                    "model_name": model_name,
                    "output_file_format": output_file_format,
                    "input_tokens": input_tokens,
                    "output_tokens": output_tokens
                }
            
            return {
                "type": "success",
                "query_category": category,
                "rank": rank,
                "ai_message": ai_message,
                "model_name": model_name,
                "output_file_format": output_file_format,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens
            }
            
        except Exception as e:
            logger.exception(f"Error in categorize_and_rank_query: {str(e)}")
            return create_error_response(
                ERROR_QUERY_CATEGORIZATION_FAILED,
                f"Failed to categorize and rank query: {str(e)}"
            )

    async def _get_models_for_category_and_rank(self, category: str, rank: int) -> List[Dict[str, Any]]:
        """
        Get suitable AI models for a given category and rank.
        
        Args:
            category: Query category name
            rank: Complexity rank (0-100)
            
        Returns:
            List of models ordered by suitability
        """
        try:
            category_obj = None
            all_categories = self.query_category_service.get_all_query_categories()
            if all_categories.get("success"):
                for cat in all_categories.get("data", []):
                    if cat.name.lower() == category.lower():
                        category_obj = cat
                        break
            
            if not category_obj:
                logger.warning(f"Category not found: {category}")
                return []
            
            relationships = self.ai_model_query_category_repo.get_relationships_by_query_category_id(category_obj.id)
            
            suitable_models = []
            for rel in relationships:
                if rel.ai_model_min_rank <= rank <= rel.ai_model_max_rank:
                    model = self.ai_model_repo.get_model_by_id(rel.ai_model_id)
                    provider = self.ai_service_provider_repo.get_service_provider_by_id(rel.ai_service_provider_id)
                    
                    if model and provider and model.is_active:
                        suitable_models.append({
                            "relationship": rel,
                            "model": model,
                            "provider": provider
                        })
            
            suitable_models.sort(
                key=lambda x: (x["relationship"].ai_provider_max_rank, x["relationship"].ai_model_max_rank),
                reverse=True
            )
            
            result = []
            for item in suitable_models:
                result.append({
                    "model_id": item["model"].id,
                    "model_name": item["model"].model_name,
                    "api_model_name": item["model"].api_model_name,
                    "provider_id": item["provider"].id,
                    "provider_name": item["provider"].name,
                    "ai_provider_max_rank": item["relationship"].ai_provider_max_rank,
                    "ai_provider_min_rank": item["relationship"].ai_provider_min_rank,
                    "ai_model_max_rank": item["relationship"].ai_model_max_rank,
                    "ai_model_min_rank": item["relationship"].ai_model_min_rank
                })
            
            return result
            
        except Exception as e:
            logger.exception(f"Error getting models for category and rank: {str(e)}")
            return []

    def get_default_openai_model(self) -> Dict[str, Any]:
        """
        Get the default OpenAI model information for categorization.
        Returns OpenAI GPT-3.5 Turbo model info.
        
        Returns:
            Dict with model and provider information
        """
        try:
            openai_model_result = self.ai_service_provider_service.get_default_model_for_provider("OpenAI")
            if openai_model_result.get("success"):
                return openai_model_result.get("data", {})
            else:
                logger.error(f"Failed to get OpenAI model: {openai_model_result.get('error_message')}")
                return {
                    "model_name": "GPT-3.5 Turbo",
                    "provider_name": "OpenAI",
                    "api_model_name": "gpt-3.5-turbo"
                }
        except Exception as e:
            logger.exception(f"Error getting default OpenAI model: {str(e)}")
            return {
                "model_name": "GPT-3.5 Turbo",
                "provider_name": "OpenAI",
                "api_model_name": "gpt-3.5-turbo"
            }

