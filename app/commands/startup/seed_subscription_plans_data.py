"""
Subscription Plans Data Seeding Command
Handles subscription plans and AI model estimates data seeding during application startup
"""

import logging
from sqlalchemy.orm import Session
from typing import Dict, Any
from app.core.database import SessionLocal
from app.repositories.subscription_plan_repository import SubscriptionPlanRepository
from app.repositories.ai_model_estimate_repository import AiModelEstimateRepository
from app.repositories.ai_model_repository import AiModelRepository
from app.schemas.subscription_plan import SubscriptionPlanCreate, SubscriptionPlanUpdate
from app.schemas.ai_model_estimate import AiModelEstimateCreate
from app.constants.model_estimates import SUBSCRIPTION_PLANS
from app.utils.response_handler import create_error_response

logger = logging.getLogger(__name__)


def seed_subscription_plans_data_command():
    """
    Seed subscription plans and AI model estimates data on application startup.
    This command should be called during application initialization.
    """
    try:
        db = SessionLocal()
        seeder = SubscriptionPlansDataSeeder(db)
        
        result = seeder.seed_subscription_plans_data()
        
        if result.get("success"):
            data = result.get("data", {})
            logger.info(f"Subscription plans data seeding: {result.get('message')}")
            logger.info(f"Created/Updated {data.get('plans_processed', 0)} subscription plans, "
                       f"{data.get('estimates_created', 0)} AI model estimates")
        else:
            logger.error(f"Subscription plans data seeding failed: {result.get('error', {}).get('message', 'Unknown error')}")
            
    except Exception as e:
        logger.error(f"Error during subscription plans data seeding: {e}")
    finally:
        db.close()


class SubscriptionPlansDataSeeder:
    """
    Class for seeding subscription plans and AI model estimates data on application startup.
    
    This class handles the creation/update of subscription plans and their associated
    AI model estimates during application initialization based on model_estimates.py data.
    """
    
    def __init__(self, db: Session):
        """
        Initialize SubscriptionPlansDataSeeder with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.plan_repo = SubscriptionPlanRepository(db)
        self.estimate_repo = AiModelEstimateRepository(db)
        self.model_repo = AiModelRepository(db)

    def seed_subscription_plans_data(self) -> Dict[str, Any]:
        """
        Seed the database with subscription plans and AI model estimates.
        
        Returns:
            Dict containing success status and seeding results
        """
        try:
            results = {
                "plans_processed": 0,
                "estimates_created": 0,
                "errors": []
            }
            
            for plan_data in SUBSCRIPTION_PLANS:
                try:
                    plan_result = self._create_or_update_plan(plan_data)
                    if plan_result["success"]:
                        results["plans_processed"] += 1
                        plan_id = plan_result["data"]["plan_id"]
                        
                        estimates_result = self._create_or_update_estimates(plan_id, plan_data.get("model_estimates", {}))
                        if estimates_result["success"]:
                            results["estimates_created"] += estimates_result["data"]["estimates_created"]
                        else:
                            results["errors"].append(f"Failed to create estimates for plan {plan_data.get('name')}: {estimates_result.get('error', {}).get('message', 'Unknown error')}")
                    else:
                        results["errors"].append(f"Failed to create/update plan {plan_data.get('name')}: {plan_result.get('error', {}).get('message', 'Unknown error')}")
                except Exception as e:
                    results["errors"].append(f"Error processing plan {plan_data.get('name')}: {str(e)}")
            
            if results["errors"]:
                return {
                    "success": False,
                    "data": results,
                    "message": "Subscription plans data seeding completed with errors"
                }
            
            return {
                "success": True,
                "data": results,
                "message": "Subscription plans data seeded successfully"
            }
            
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to seed subscription plans data: {str(e)}"
            )

    def _create_or_update_plan(self, plan_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create or update a subscription plan.
        
        Args:
            plan_data: Plan data from JSON
            
        Returns:
            Dict containing success status and plan ID
        """
        try:
            slug = plan_data.get("id", "").lower().replace("+", "_plus")
            existing_plan = self.plan_repo.get_plan_by_slug(slug)
            
            plan_update_data = SubscriptionPlanUpdate(
                name=plan_data.get("name"),
                slug=slug,
                monthly_price=plan_data.get("pricing", {}).get("monthly", 0.0),
                annual_price=plan_data.get("pricing", {}).get("annual", 0.0),
                credits_per_month=plan_data.get("credits", {}).get("monthly_allocation", 0),
                file_storage_gb=plan_data.get("features", {}).get("file_storage_gb", 0.0),
                vector_storage_entries=plan_data.get("features", {}).get("vector_storage_entries", 0),
                message_history_days=plan_data.get("features", {}).get("message_history_days"),
                priority_support=plan_data.get("features", {}).get("priority_support", False),
                api_access=plan_data.get("features", {}).get("api_access", "none"),
                team_user_limit=plan_data.get("features", {}).get("team_features", {}).get("max_users"),
                is_active=True
            )
            
            if existing_plan:
                updated_plan = self.plan_repo.update_plan(existing_plan.id, plan_update_data)
                if updated_plan:
                    return {
                        "success": True,
                        "data": {"plan_id": updated_plan.id},
                        "message": f"Updated subscription plan: {plan_data.get('name')}"
                    }
                else:
                    return create_error_response(
                        "SUBSCRIPTION_PLAN_UPDATE_FAILED",
                        f"Failed to update subscription plan: {plan_data.get('name')}"
                    )
            else:
                plan_create_data = SubscriptionPlanCreate(
                    name=plan_data.get("name"),
                    slug=slug,
                    monthly_price=plan_data.get("pricing", {}).get("monthly", 0.0),
                    annual_price=plan_data.get("pricing", {}).get("annual", 0.0),
                    credits_per_month=plan_data.get("credits", {}).get("monthly_allocation", 0),
                    file_storage_gb=plan_data.get("features", {}).get("file_storage_gb", 0.0),
                    vector_storage_entries=plan_data.get("features", {}).get("vector_storage_entries", 0),
                    message_history_days=plan_data.get("features", {}).get("message_history_days"),
                    priority_support=plan_data.get("features", {}).get("priority_support", False),
                    api_access=plan_data.get("features", {}).get("api_access", "none"),
                    team_user_limit=plan_data.get("features", {}).get("team_features", {}).get("max_users"),
                    is_active=True
                )
                
                new_plan = self.plan_repo.create_plan(plan_create_data)
                return {
                    "success": True,
                    "data": {"plan_id": new_plan.id},
                    "message": f"Created subscription plan: {plan_data.get('name')}"
                }
                
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to create/update subscription plan: {str(e)}"
            )

    def _create_or_update_estimates(self, plan_id: int, model_estimates: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create or update AI model estimates for a subscription plan.
        
        Args:
            plan_id: Plan's internal ID
            model_estimates: Dictionary of model estimates from JSON
            
        Returns:
            Dict containing success status and creation results
        """
        try:
            estimates_created = 0
            
            self.estimate_repo.delete_estimates_by_plan_id(plan_id)
            
            for api_model_name, credits_per_million in model_estimates.items():
                if credits_per_million == "Unlimited" or api_model_name == "note":
                    continue
                
                ai_model = self.model_repo.get_model_by_api_name(api_model_name)
                if not ai_model:
                    logger.warning(f"AI model not found for api_model_name: {api_model_name}")
                    continue
                
                estimate_data = AiModelEstimateCreate(
                    ai_model_id=ai_model.id,
                    credits_per_million=float(credits_per_million),
                    plan_id=plan_id
                )
                
                estimate = self.estimate_repo.create_estimate(estimate_data)
                if estimate:
                    estimates_created += 1
            
            return {
                "success": True,
                "data": {
                    "estimates_created": estimates_created
                },
                "message": f"Created {estimates_created} AI model estimates"
            }
            
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to create/update AI model estimates: {str(e)}"
            )

