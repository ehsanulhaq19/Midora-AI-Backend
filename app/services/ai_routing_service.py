"""
AI Routing Service
Main orchestrator for AI content generation with smart model switching and cost optimization
"""

from typing import Dict, Any, Optional, List
from app.services.query_category_service import QueryCategoryService
from app.services.cost_calculation_service import CostCalculationService
from app.services.openai_service import OpenAIService
from app.services.gemini_service import GeminiService
from app.services.claude_service import ClaudeService
from app.services.deepseek_service import DeepSeekService
from app.constants.model_constants import (
    CATEGORY_PROVIDER_MAPPING, 
    FALLBACK_PROVIDER, 
    QUERY_CATEGORIES,
    DEFAULT_MODELS,
    FALLBACK_MODELS
)
from app.constants.subscription_plans import USAGE_CONFIG
from app.core.config import settings
from app.constants.error_types import (
    ERROR_UNETHICAL_QUERY,
    ERROR_PLAN_LIMIT_EXCEEDED,
    ERROR_AI_PROVIDER_ERROR,
    ERROR_AI_MODEL_NOT_AVAILABLE
)
from app.constants.error_messages import ERROR_MESSAGES


class AIRoutingService:
    """
    Main service for AI content generation with intelligent routing and cost optimization
    """
    
    def __init__(self):
        """Initialize the AI routing service with all required services"""
        self.query_category_service = QueryCategoryService()
        self.cost_calculation_service = CostCalculationService()
        self.openai_service = OpenAIService()
        self.gemini_service = GeminiService()
        self.claude_service = ClaudeService()
        self.deepseek_service = DeepSeekService()
        
    async def _categorize_query(self, user_query: str) -> Dict[str, Any]:
        """
        Categorize user query using DeepSeek
        
        Args:
            user_query: User's input query
            
        Returns:
            Categorization result
        """
        return await self.query_category_service.categorize_query(user_query)
    
    def _get_provider_for_category(self, category: str) -> Optional[str]:
        """
        Get the appropriate provider for a given category
        
        Args:
            category: Query category
            
        Returns:
            Provider name or None for unethical queries
        """
        return CATEGORY_PROVIDER_MAPPING.get(category)
    
    def _get_user_plan_info(self, user: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract user plan information
        
        Args:
            user: User object with plan information
            
        Returns:
            Plan information dictionary
        """
        # subscription_plan = user.get("subscription_plan", "lite")
        current_usage = user.get("current_monthly_usage", 0.0)
        
        # plan_limits = self.cost_calculation_service.get_user_plan_limits(subscription_plan)
        # plan_status = self.cost_calculation_service.check_plan_status(
        #     current_usage, 
        #     plan_limits["monthly_limit"]
        # )
        
        return {
            # "subscription_plan": subscription_plan,
            "current_usage": current_usage,
            # "plan_limits": plan_limits,
            # "plan_status": plan_status
        }
    
    def _select_optimal_model(self, 
                            provider: str, 
                            plan_info: Dict[str, Any],
                            input_tokens: int,
                            max_output_tokens: int) -> Optional[Dict[str, Any]]:
        """
        Select the optimal model based on cost and plan constraints
        
        Args:
            provider: AI provider name
            plan_info: User plan information
            input_tokens: Input token count
            max_output_tokens: Maximum output tokens
            
        Returns:
            Selected model information or None
        """
        current_usage = plan_info["current_usage"]
        plan_limit = plan_info["plan_limits"]["monthly_limit"]
        
        if plan_info["plan_status"]["is_critical"]:
            return self.cost_calculation_service.find_cost_effective_model(
                provider, current_usage, plan_limit, input_tokens, max_output_tokens
            )
        
        return self.cost_calculation_service.find_cost_effective_model(
            provider, current_usage, plan_limit, input_tokens, max_output_tokens
        )
    
    async def _generate_with_provider(self, 
                                    provider: str, 
                                    user_query: str, 
                                    model_name: str,
                                    max_tokens: int) -> Dict[str, Any]:
        """
        Generate content using the specified provider
        
        Args:
            provider: AI provider name
            user_query: User's input query
            model_name: Model to use
            max_tokens: Maximum tokens for response
            
        Returns:
            Generated content response
        """
        if provider == "OpenAI":
            return await self.openai_service.generate_with_fallback(
                user_query=user_query,
                primary_model=model_name,
                fallback_model=FALLBACK_MODELS["OpenAI"],
                max_tokens=max_tokens
            )
        elif provider == "Gemini":
            return await self.gemini_service.generate_with_fallback(
                user_query=user_query,
                primary_model=model_name,
                fallback_model=FALLBACK_MODELS["Gemini"],
                max_tokens=max_tokens
            )
        elif provider == "Claude":
            return await self.claude_service.generate_with_fallback(
                user_query=user_query,
                primary_model=model_name,
                fallback_model=FALLBACK_MODELS["Claude"],
                max_tokens=max_tokens
            )
        elif provider == "DeepSeek":
            return await self.deepseek_service.generate_with_fallback(
                user_query=user_query,
                primary_model=model_name,
                fallback_model=FALLBACK_MODELS["DeepSeek"],
                max_tokens=max_tokens
            )
        else:
            return {
                "error": ERROR_MESSAGES[ERROR_AI_PROVIDER_ERROR],
                "content": None,
                "model_used": model_name
            }
    
    async def _handle_unethical_query(self) -> Dict[str, Any]:
        """
        Handle unethical queries with system response
        
        Returns:
            System response for unethical queries
        """
        return {
            "content": ERROR_MESSAGES[ERROR_UNETHICAL_QUERY],
            "model_used": "system",
            "input_tokens": 0,
            "output_tokens": 0,
            "total_tokens": 0,
            "error": None,
            "is_unethical": True
        }
    
    async def _handle_plan_exceeded(self, user_query: str) -> Dict[str, Any]:
        """
        Handle cases where user has exceeded their plan limit
        
        Args:
            user_query: User's input query
            
        Returns:
            Response using cost-effective fallback
        """
        cost_effective_model = self.deepseek_service.get_cost_effective_model()
        
        if cost_effective_model:
            result = await self.deepseek_service.generate_content(
                user_query=user_query,
                model_name=cost_effective_model["model_name"],
                max_tokens=2000
            )
            
            if not result.get("error"):
                result["plan_exceeded"] = True
                result["used_cost_effective_fallback"] = True
                result["fallback_provider"] = "DeepSeek"
                
            return result
        else:
            return {
                "error": ERROR_MESSAGES[ERROR_PLAN_LIMIT_EXCEEDED],
                "content": None,
                "model_used": "none",
                "plan_exceeded": True
            }
    
    async def generate_content(self, 
                             user: Dict[str, Any], 
                             user_query: str,
                             max_output_tokens: int = 4000) -> Dict[str, Any]:
        """
        Main method for AI content generation with intelligent routing
        
        Args:
            user: User object with plan information
            user_query: User's input query
            max_output_tokens: Maximum output tokens
            
        Returns:
            Generated content response with metadata
        """
        categorization_result = await self._categorize_query(user_query)
        category = categorization_result["category"]
        
        if category == QUERY_CATEGORIES["UNETHICAL"]:
            return await self._handle_unethical_query()
        
        plan_info = self._get_user_plan_info(user)
        
        if plan_info["plan_status"]["is_exceeded"]:
            return await self._handle_plan_exceeded(user_query)
        
        provider = self._get_provider_for_category(category)
        
        if not provider:
            return {
                "error": ERROR_MESSAGES[ERROR_AI_PROVIDER_ERROR],
                "content": None,
                "model_used": "none"
            }
        
        input_tokens = self.cost_calculation_service.count_tokens(user_query)
        
        selected_model = self._select_optimal_model(
            provider, plan_info, input_tokens, max_output_tokens
        )
        
        if not selected_model:
            cost_effective_model = self.deepseek_service.get_cost_effective_model()
            if cost_effective_model:
                result = await self.deepseek_service.generate_content(
                    user_query=user_query,
                    model_name=cost_effective_model["model_name"],
                    max_tokens=max_output_tokens
                )
                result["used_fallback_provider"] = True
                result["fallback_reason"] = "no_suitable_model"
                return result
            else:
                return {
                    "error": ERROR_MESSAGES[ERROR_AI_MODEL_NOT_AVAILABLE],
                    "content": None,
                    "model_used": "none"
                }
        
        result = await self._generate_with_provider(
            provider, user_query, selected_model["model_name"], max_output_tokens
        )
        
        result.update({
            "query_category": category,
            "category_confidence": categorization_result.get("confidence", 0.0),
            "selected_provider": provider,
            "selected_model": selected_model["model_name"],
            "plan_info": {
                "subscription_plan": plan_info["subscription_plan"],
                "current_usage": plan_info["current_usage"],
                "plan_limit": plan_info["plan_limits"]["monthly_limit"],
                "usage_percentage": plan_info["plan_status"]["usage_percentage"],
                "remaining_budget": plan_info["plan_status"]["remaining_budget"]
            },
            "cost_optimization": {
                "input_tokens": input_tokens,
                "estimated_cost": self.cost_calculation_service.calculate_query_cost(
                    input_tokens, 
                    result.get("output_tokens", max_output_tokens),
                    selected_model["model_name"]
                )
            }
        })
        
        if plan_info["plan_status"]["is_warning"]:
            result["plan_warning"] = True
            result["warning_message"] = "You are approaching your monthly plan limit."
        
        if plan_info["plan_status"]["is_critical"]:
            result["plan_critical"] = True
            result["critical_message"] = "You are close to your monthly plan limit."
        
        return result
    
    async def get_available_models(self) -> Dict[str, List[Dict[str, Any]]]:
        """
        Get all available models from all providers
        
        Returns:
            Dictionary of models by provider
        """
        return {
            "OpenAI": self.openai_service.get_available_models(),
            "Gemini": self.gemini_service.get_available_models(),
            "Claude": self.claude_service.get_available_models(),
            "DeepSeek": self.deepseek_service.get_available_models()
        }
