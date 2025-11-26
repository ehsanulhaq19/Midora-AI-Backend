from sqlalchemy.orm import Session
from typing import Dict, Any, List
from app.repositories.subscription_plan_repository import SubscriptionPlanRepository
from app.repositories.ai_model_estimate_repository import AiModelEstimateRepository
from app.repositories.ai_model_repository import AiModelRepository
from app.schemas.subscription_plan import (
    SubscriptionPlanCreate, SubscriptionPlanUpdate, SubscriptionPlanResponse, SubscriptionPlanListResponse
)
from app.schemas.ai_model_estimate import AiModelEstimateWithModelResponse, AiModelEstimateListResponse
from app.utils.response_handler import create_error_response
from app.constants.error_types import (
    ERROR_SUBSCRIPTION_NOT_FOUND,
    ERROR_SUBSCRIPTION_PLAN_NOT_FOUND,
    ERROR_INVALID_INPUT
)
from app.services.uuid_service import uuid_service


class SubscriptionPlanService:
    """
    Service class for subscription plan management business logic.
    
    This service handles all subscription plan-related operations including creation,
    retrieval, updates, and deletion of subscription plans.
    """
    
    def __init__(self, db: Session):
        """
        Initialize SubscriptionPlanService with database session and repository.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.plan_repo = SubscriptionPlanRepository(db)
        self.estimate_repo = AiModelEstimateRepository(db)
        self.model_repo = AiModelRepository(db)

    def get_all_plans(self, active_only: bool = False) -> Dict[str, Any]:
        """
        Get all subscription plans.
        
        Args:
            active_only: If True, only return active plans
            
        Returns:
            Dict containing success status and list of plans or error information
        """
        try:
            plans = self.plan_repo.get_all_plans(active_only=active_only)
            plan_responses = [SubscriptionPlanResponse(**plan.to_dict()) for plan in plans]
            
            return {
                "success": True,
                "data": plan_responses
            }
        except Exception as e:
            return create_error_response(
                ERROR_SUBSCRIPTION_PLAN_NOT_FOUND,
                f"Failed to retrieve subscription plans: {str(e)}"
            )

    def get_plan_by_uuid(self, encoded_uuid: str) -> Dict[str, Any]:
        """
        Get subscription plan by encoded UUID.
        
        Args:
            encoded_uuid: Encoded UUID of the plan
            
        Returns:
            Dict containing success status and plan data or error information
        """
        try:
            decoded_uuid = uuid_service.decode_uuid(encoded_uuid)
            if not decoded_uuid:
                return create_error_response(
                    "INVALID_ENCODED_UUID",
                    "Invalid encoded UUID provided"
                )

            plan = self.plan_repo.get_plan_by_uuid(decoded_uuid)
            if not plan:
                return create_error_response(
                    ERROR_SUBSCRIPTION_PLAN_NOT_FOUND,
                    "Subscription plan not found"
                )

            return {
                "success": True,
                "data": SubscriptionPlanResponse(**plan.to_dict())
            }
        except Exception as e:
            return create_error_response(
                ERROR_SUBSCRIPTION_PLAN_NOT_FOUND,
                f"Failed to retrieve subscription plan: {str(e)}"
            )

    def get_model_estimates_by_plan_uuid(self, encoded_uuid: str) -> Dict[str, Any]:
        """
        Get all AI model estimates for a specific subscription plan.
        
        Args:
            encoded_uuid: Encoded UUID of the plan
            
        Returns:
            Dict containing success status and list of estimates or error information
        """
        try:
            decoded_uuid = uuid_service.decode_uuid(encoded_uuid)
            if not decoded_uuid:
                return create_error_response(
                    "INVALID_ENCODED_UUID",
                    "Invalid encoded UUID provided"
                )

            plan = self.plan_repo.get_plan_by_uuid(decoded_uuid)
            if not plan:
                return create_error_response(
                    ERROR_SUBSCRIPTION_PLAN_NOT_FOUND,
                    "Subscription plan not found"
                )

            estimates = self.estimate_repo.get_estimates_by_plan_id(plan.id)
            estimate_responses = []
            
            for estimate in estimates:
                if estimate.ai_model:
                    estimate_dict = {
                        "uuid": estimate.to_dict()["encoded_uuid"],
                        "ai_model": estimate.ai_model.to_dict(),
                        "credits_per_million": float(estimate.credits_per_million) if estimate.credits_per_million else None,
                        "plan_id": estimate.plan_id
                    }
                    estimate_responses.append(AiModelEstimateWithModelResponse(**estimate_dict))

            return {
                "success": True,
                "data": estimate_responses
            }
        except Exception as e:
            return create_error_response(
                ERROR_SUBSCRIPTION_PLAN_NOT_FOUND,
                f"Failed to retrieve model estimates: {str(e)}"
            )

