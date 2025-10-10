"""
Query Categorization and Ranking Service
Uses DeepSeek to categorize queries and select appropriate AI models based on ranking
"""

import logging
import json
from sqlalchemy.orm import Session
from typing import Dict, Any, List
from app.services.deepseek_service import DeepSeekService
from app.services.query_category_service import QueryCategoryService
from app.services.ai_service_provider_service import AiServiceProviderService
from app.repositories.ai_model_query_category_repository import AiModelQueryCategoryRepository
from app.repositories.ai_model_repository import AiModelRepository
from app.repositories.ai_service_provider_repository import AiServiceProviderRepository
from app.constants.prompts import QUERY_CATEGORIZATION_SYSTEM_PROMPT
from app.utils.response_handler import create_error_response
from app.constants.error_types import ERROR_QUERY_CATEGORIZATION_FAILED

logger = logging.getLogger(__name__)


class QueryCategorizationService:
    """
    Service for categorizing queries and selecting appropriate AI models based on ranking.
    Uses DeepSeek for categorization and the ranking system for model selection.
    """

    def __init__(self, db: Session):
        """
        Initialize QueryCategorizationService with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.deepseek_service = DeepSeekService(db)
        self.query_category_service = QueryCategoryService(db)
        self.ai_service_provider_service = AiServiceProviderService(db)
        self.ai_model_query_category_repo = AiModelQueryCategoryRepository(db)
        self.ai_model_repo = AiModelRepository(db)
        self.ai_service_provider_repo = AiServiceProviderRepository(db)

    async def categorize_and_rank_query(self, query: str) -> Dict[str, Any]:
        """
        Categorize query and assign complexity rank using DeepSeek.
        
        Flow:
        1. Get all available categories from database
        2. Use DeepSeek to categorize and rank the query
        3. If unethical: Return error response
        4. If rank ≤ 30: Return AI message (query answered by DeepSeek)
        5. If rank > 30: Return models list based on ranking
        
        Args:
            query: User query to categorize
            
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
            
            system_prompt = QUERY_CATEGORIZATION_SYSTEM_PROMPT.format(categories=categories_text)
            
            deepseek_model_result = self.ai_service_provider_service.get_default_model_for_provider("DeepSeek")
            print("-------deepseek_model_result = ", deepseek_model_result)
            if not deepseek_model_result.get("success"):
                logger.error(f"Failed to get DeepSeek default model: {deepseek_model_result.get('error_message')}")
                return create_error_response(
                    ERROR_QUERY_CATEGORIZATION_FAILED,
                    "Failed to retrieve DeepSeek model"
                )
            
            deepseek_model_data = deepseek_model_result.get("data", {})
            model_name = deepseek_model_data.get("model_name", "deepseek-chat")
            
            categorization_result = await self.deepseek_service.generate_content(
                user_query=query,
                system_prompt=system_prompt,
                max_tokens=500,
                model_name=model_name
            )
            
            logger.info(f"DeepSeek categorization result: {categorization_result}")
            print("-------categorization_result = ", categorization_result)
            if categorization_result.get("error"):
                logger.error(f"DeepSeek categorization failed: {categorization_result.get('error')}")
                return create_error_response(
                    ERROR_QUERY_CATEGORIZATION_FAILED,
                    "Failed to categorize query"
                )
            
            content = categorization_result.get("content", "")
            input_tokens = categorization_result.get("input_tokens", 0)
            output_tokens = categorization_result.get("output_tokens", 0)
            
            try:
                content_clean = content.strip()
                if content_clean.startswith("```json"):
                    content_clean = content_clean[7:]
                if content_clean.startswith("```"):
                    content_clean = content_clean[3:]
                if content_clean.endswith("```"):
                    content_clean = content_clean[:-3]
                content_clean = content_clean.strip()
                
                logger.info(f"Attempting to parse categorization JSON: {content_clean[:200]}...")
                categorization_data = json.loads(content_clean)
                logger.info(f"Parsed categorization data: {categorization_data}")
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse DeepSeek response: {content}, Error: {str(e)}")
                deepseek_info = self.get_default_deepseek_model()
                return {
                    "type": "fallback",
                    "query_category": "general",
                    "rank": 25,
                    "ai_message": "I apologize, but I had trouble understanding the categorization response. Please try rephrasing your question.",
                    "models": [],
                    "input_tokens": input_tokens,
                    "output_tokens": output_tokens
                }
            
            category = categorization_data.get("category", "").lower()
            rank = categorization_data.get("rank", 0)
            ai_message = categorization_data.get("ai_message", "")
            
            if category == "unethical":
                return {
                    "type": "error",
                    "query_category": "unethical",
                    "rank": 0,
                    "ai_message": ai_message or "I cannot assist with this request as it may involve harmful, illegal, or unethical content.",
                    "input_tokens": input_tokens,
                    "output_tokens": output_tokens
                }
            
            if rank <= 30:
                return {
                    "type": "success_low_rank",
                    "query_category": category,
                    "rank": rank,
                    "ai_message": ai_message,
                    "models": [],
                    "input_tokens": input_tokens,
                    "output_tokens": output_tokens
                }
            
            models = await self._get_models_for_category_and_rank(category, rank)
            
            return {
                "type": "success",
                "query_category": category,
                "rank": rank,
                "ai_message": ai_message,
                "models": models,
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

    def get_default_deepseek_model(self) -> Dict[str, Any]:
        """
        Get the default DeepSeek model information.
        
        Returns:
            Dict with model and provider information
        """
        try:
            deepseek_model_result = self.ai_service_provider_service.get_default_model_for_provider("DeepSeek")
            if deepseek_model_result.get("success"):
                return deepseek_model_result.get("data", {})
            else:
                logger.error(f"Failed to get DeepSeek model: {deepseek_model_result.get('error_message')}")
                return {
                    "model_name": "DeepSeek-Chat (V3)",
                    "provider_name": "DeepSeek",
                    "api_model_name": "deepseek-chat"
                }
        except Exception as e:
            logger.exception(f"Error getting default DeepSeek model: {str(e)}")
            return {
                "model_name": "DeepSeek-Chat (V3)",
                "provider_name": "DeepSeek",
                "api_model_name": "deepseek-chat"
            }

