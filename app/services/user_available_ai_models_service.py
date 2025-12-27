"""
User Available AI Models Service
Handles retrieving AI models available to users for selection
"""

import logging
from sqlalchemy.orm import Session
from typing import Dict, Any, List, Optional
from decimal import Decimal
from app.repositories.ai_model_repository import AiModelRepository
from app.repositories.user_credits_repository import UserCreditsRepository
from app.utils.response_handler import create_success_response

logger = logging.getLogger(__name__)


class UserAvailableAiModelsService:
    """
    Service for retrieving AI models available to users.
    """
    
    def __init__(self, db: Session):
        """
        Initialize UserAvailableAiModelsService with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.model_repository = AiModelRepository(db)
        self.user_credits_repository = UserCreditsRepository(db)
    
    def get_user_available_ai_models(self, user_id: int) -> List[Dict[str, Any]]:
        """
        Get all active AI models available to users with their cost information and availability status.
        
        Availability is determined based on user's credit usage percentage:
        - < 50%: All models available (available: true)
        - 50-80%: Models with output_cost_per_million >= 5 are unavailable (available: false)
        - 80-90%: Models with output_cost_per_million >= 0.5 are unavailable (available: false)
        - >= 90%: All models unavailable (available: false)
        
        Args:
            user_id: User ID to check credits for
            
        Returns:
            List of dictionaries containing model information with name, input_cost, output_cost, provider, and available flag
        """
        try:
            models = self.model_repository.get_all_models()
            
            user_credits = self.user_credits_repository.get_most_recent_credits_by_user_id(user_id)
            
            usage_percentage = 0.0
            if user_credits and user_credits.credits_available and float(user_credits.credits_available) > 0:
                credits_used = float(user_credits.credits_used) if user_credits.credits_used else 0.0
                credits_available = float(user_credits.credits_available)
                usage_percentage = (credits_used / credits_available) * 100

            available_models = []
            for model in models:
                if not model.is_active:
                    continue
                
                output_cost = float(model.output_cost_per_million) if model.output_cost_per_million else 0.0
                available = True
                
                if usage_percentage >= 90:
                    available = False
                elif usage_percentage >= 80:
                    if output_cost >= 0.5:
                        available = False
                elif usage_percentage >= 50:
                    if output_cost >= 5.0:
                        available = False
                
                model_type = "low"
                if output_cost > 5:
                    model_type = "high"
                elif output_cost > 1:
                    model_type = "medium"
                
                available_models.append({
                    "model_name": model.model_name,
                    "input_cost_per_million": model.input_cost_per_million,
                    "output_cost_per_million": model.output_cost_per_million,
                    "provider": model.provider,
                    "available": available,
                    "uuid": model.uuid,
                    "encoded_uuid": model.to_dict().get("encoded_uuid"),
                    "model_type": model_type
                })
            
            return available_models
            
        except Exception as e:
            logger.error(f"Error getting user available AI models: {str(e)}")
            return []
    
    def is_model_available_for_user(self, user_id: int, model_uuid: str) -> Dict[str, Any]:
        """
        Check if a specific AI model is available for a user based on their credit usage.
        
        Args:
            user_id: User ID to check credits for
            model_uuid: Decoded UUID of the AI model to check
            
        Returns:
            Dict containing success status, available flag, and error information if any
        """
        try:
            model = self.model_repository.get_model_by_uuid(model_uuid)
            if not model:
                return {
                    "success": False,
                    "available": False,
                    "error": "Model not found"
                }
            
            if not model.is_active:
                return {
                    "success": False,
                    "available": False,
                    "error": "Model is not active"
                }
            
            user_credits = self.user_credits_repository.get_most_recent_credits_by_user_id(user_id)
            
            usage_percentage = 0.0
            if user_credits and user_credits.credits_available and float(user_credits.credits_available) > 0:
                credits_used = float(user_credits.credits_used) if user_credits.credits_used else 0.0
                credits_available = float(user_credits.credits_available)
                usage_percentage = (credits_used / credits_available) * 100
            
            output_cost = float(model.output_cost_per_million) if model.output_cost_per_million else 0.0
            available = True
            
            if usage_percentage >= 90:
                available = False
            elif usage_percentage >= 80:
                if output_cost >= 0.5:
                    available = False
            elif usage_percentage >= 50:
                if output_cost >= 5.0:
                    available = False
            
            return {
                "success": True,
                "available": available
            }
            
        except Exception as e:
            logger.error(f"Error checking model availability for user: {str(e)}")
            return {
                "success": False,
                "available": False,
                "error": str(e)
            }

