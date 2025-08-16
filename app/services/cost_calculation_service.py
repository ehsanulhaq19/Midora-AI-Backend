"""
Cost Calculation Service
Handles token counting and cost calculation for user queries
"""

import tiktoken
from typing import Dict, Any, Optional, Tuple
from app.constants.model_constants import ALL_MODELS
from app.constants.subscription_plans import PLAN_LIMITS, USAGE_CONFIG


class CostCalculationService:
    """
    Service for calculating costs and managing user plan limits
    """
    
    def __init__(self):
        """Initialize the cost calculation service"""
        self.tokenizer = tiktoken.get_encoding("cl100k_base")
        
    def count_tokens(self, text: str) -> int:
        """
        Count tokens in a given text using tiktoken
        
        Args:
            text: The text to count tokens for
            
        Returns:
            Number of tokens
        """
        if not text:
            return 0
            
        try:
            return len(self.tokenizer.encode(text))
        except Exception:
            return len(text) // 4
    
    def calculate_query_cost(self, input_tokens: int, output_tokens: int, model_name: str) -> float:
        """
        Calculate cost for a query based on model and token counts
        
        Args:
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens
            model_name: Name of the model to use
            
        Returns:
            Total cost in dollars
        """
        model_info = self._find_model_info(model_name)
        
        if not model_info:
            return 0.0
            
        input_cost_per_million = model_info.get("input_cost_per_million", 0)
        input_cost = (input_tokens / 1_000_000) * input_cost_per_million
        
        output_cost_per_million = model_info.get("output_cost_per_million", 0)
        if output_cost_per_million is None:
            output_cost = 0.0
        else:
            output_cost = (output_tokens / 1_000_000) * output_cost_per_million
            
        return input_cost + output_cost
    
    def _find_model_info(self, model_name: str) -> Optional[Dict[str, Any]]:
        """
        Find model information by name across all providers
        
        Args:
            model_name: Name of the model to find
            
        Returns:
            Model information dictionary or None
        """
        for provider, models in ALL_MODELS.items():
            for model in models:
                if model["model_name"].lower() == model_name.lower():
                    return model
        return None
    
    def get_user_plan_limits(self, subscription_plan: str) -> Dict[str, Any]:
        """
        Get plan limits based on subscription tier
        
        Args:
            subscription_plan: User's subscription plan
            
        Returns:
            Plan limits dictionary
        """
        return PLAN_LIMITS.get(subscription_plan.lower(), PLAN_LIMITS["lite"])
    
    def check_plan_status(self, current_usage: float, plan_limit: float) -> Dict[str, Any]:
        """
        Check if user is within plan limits and provide status
        
        Args:
            current_usage: Current monthly usage in dollars
            plan_limit: Monthly plan limit in dollars
            
        Returns:
            Plan status dictionary
        """
        usage_percentage = current_usage / plan_limit if plan_limit > 0 else 1.0
        
        alert_thresholds = USAGE_CONFIG["alert_thresholds"]
        
        status = {
            "current_usage": current_usage,
            "plan_limit": plan_limit,
            "usage_percentage": usage_percentage,
            "remaining_budget": max(0, plan_limit - current_usage),
            "is_warning": usage_percentage >= alert_thresholds["warning"],
            "is_critical": usage_percentage >= alert_thresholds["critical"],
            "is_exceeded": usage_percentage >= alert_thresholds["exceeded"]
        }
        
        return status
    
    def estimate_query_cost(self, user_query: str, max_output_tokens: int, model_name: str) -> Dict[str, Any]:
        """
        Estimate cost for a query before execution
        
        Args:
            user_query: User's input query
            max_output_tokens: Maximum output tokens expected
            model_name: Model to use for estimation
            
        Returns:
            Cost estimation dictionary
        """
        input_tokens = self.count_tokens(user_query)
        
        # Estimate output tokens (usually 1.5x input tokens for most queries)
        estimated_output_tokens = max(max_output_tokens, int(input_tokens * 1.5))
        
        estimated_cost = self.calculate_query_cost(
            input_tokens, 
            estimated_output_tokens, 
            model_name
        )
        
        return {
            "input_tokens": input_tokens,
            "estimated_output_tokens": estimated_output_tokens,
            "estimated_cost": estimated_cost,
            "model_name": model_name
        }
    
    def find_cost_effective_model(self, 
                                provider: str, 
                                current_usage: float, 
                                plan_limit: float,
                                input_tokens: int,
                                max_output_tokens: int) -> Optional[Dict[str, Any]]:
        """
        Find the most cost-effective model within budget
        
        Args:
            provider: AI provider name
            current_usage: Current monthly usage
            plan_limit: Monthly plan limit
            input_tokens: Input token count
            max_output_tokens: Maximum output tokens
            
        Returns:
            Best model information or None
        """
        remaining_budget = max(0, plan_limit - current_usage)
        
        if remaining_budget <= 0:
            return None
            
        provider_models = ALL_MODELS.get(provider, [])
        
        if not provider_models:
            return None
            
        best_model = None
        best_cost = float('inf')
        
        for model in provider_models:
            estimated_cost = self.calculate_query_cost(
                input_tokens, 
                max_output_tokens, 
                model["model_name"]
            )
            
            if estimated_cost <= remaining_budget and estimated_cost < best_cost:
                best_model = model
                best_cost = estimated_cost
                break
        
        return best_model
    
    def calculate_actual_cost(self, 
                            input_tokens: int, 
                            output_tokens: int, 
                            model_name: str) -> Dict[str, Any]:
        """
        Calculate actual cost after query execution
        
        Args:
            input_tokens: Actual input tokens used
            output_tokens: Actual output tokens generated
            model_name: Model used
            
        Returns:
            Actual cost information
        """
        actual_cost = self.calculate_query_cost(input_tokens, output_tokens, model_name)
        
        return {
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "actual_cost": actual_cost,
            "model_name": model_name
        } 