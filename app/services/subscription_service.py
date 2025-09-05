from sqlalchemy.orm import Session
from typing import Optional, List, Dict, Any
from datetime import date, datetime
from decimal import Decimal
from app.repositories.plan_repository import PlanRepository
from app.repositories.plan_allowance_repository import PlanAllowanceRepository
from app.repositories.custom_plan_pricing_repository import CustomPlanPricingRepository
from app.repositories.custom_plan_rule_repository import CustomPlanRuleRepository
from app.repositories.user_subscription_repository import UserSubscriptionRepository
from app.repositories.user_usage_repository import UserUsageRepository
from app.schemas.plan import PlanCreate, PlanUpdate, PlanResponse, PlanListResponse
from app.schemas.plan_allowance import PlanAllowanceCreate, PlanAllowanceUpdate, PlanAllowanceResponse
from app.schemas.custom_plan_pricing import CustomPlanPricingCreate, CustomPlanPricingUpdate, CustomPlanPricingResponse
from app.schemas.custom_plan_rule import CustomPlanRuleCreate, CustomPlanRuleUpdate, CustomPlanRuleResponse
from app.schemas.user_subscription import UserSubscriptionCreate, UserSubscriptionUpdate, UserSubscriptionResponse
from app.schemas.user_usage import UserUsageCreate, UserUsageUpdate, UserUsageResponse
from app.utils.response_handler import create_legacy_error_response as create_error_response
from app.constants.error_types import (
    ERROR_PLAN_NOT_FOUND, ERROR_PLAN_ALREADY_EXISTS, ERROR_PLAN_ALLOWANCE_NOT_FOUND,
    ERROR_CUSTOM_PLAN_PRICING_NOT_FOUND, ERROR_CUSTOM_PLAN_RULE_NOT_FOUND,
    ERROR_USER_SUBSCRIPTION_NOT_FOUND, ERROR_USER_USAGE_NOT_FOUND,
    ERROR_INSUFFICIENT_ALLOWANCE, ERROR_CUSTOM_PLAN_ABUSE_DETECTED
)

class SubscriptionService:
    """
    Service class for subscription management business logic.
    
    This service handles all subscription-related operations including plan management,
    allowance tracking, custom plan pricing, usage monitoring, and abuse prevention.
    """
    
    def __init__(self, db: Session):
        """
        Initialize SubscriptionService with database session and repositories.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.plan_repo = PlanRepository(db)
        self.allowance_repo = PlanAllowanceRepository(db)
        self.pricing_repo = CustomPlanPricingRepository(db)
        self.rule_repo = CustomPlanRuleRepository(db)
        self.subscription_repo = UserSubscriptionRepository(db)
        self.usage_repo = UserUsageRepository(db)

    # Plan Management Methods
    def create_plan(self, plan_data: PlanCreate) -> Dict[str, Any]:
        """
        Create a new subscription plan.
        
        Args:
            plan_data: Plan creation data
            
        Returns:
            Dict containing success status and plan data or error information
        """
        try:
            if self.plan_repo.plan_exists(plan_data.name):
                return create_error_response(
                    ERROR_PLAN_ALREADY_EXISTS,
                    f"A plan with name '{plan_data.name}' already exists"
                )
            
            plan = self.plan_repo.create_plan(plan_data)
            return {
                "success": True,
                "data": PlanResponse(**plan.to_dict()),
                "message": f"Plan '{plan.name}' created successfully"
            }
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to create plan: {str(e)}"
            )

    def get_plan_by_uuid(self, encoded_uuid: str) -> Dict[str, Any]:
        """
        Get a plan by its encoded UUID.
        
        Args:
            encoded_uuid: Encoded UUID string
            
        Returns:
            Dict containing success status and plan data or error information
        """
        try:
            plan = self.plan_repo.get_plan_by_uuid(encoded_uuid)
            if not plan:
                return create_error_response(ERROR_PLAN_NOT_FOUND)
            
            return {
                "success": True,
                "data": PlanResponse(**plan.to_dict()),
                "message": "Plan retrieved successfully"
            }
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to retrieve plan: {str(e)}"
            )

    def get_all_plans(self, skip: int = 0, limit: int = 100) -> Dict[str, Any]:
        """
        Get all plans with pagination.
        
        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            Dict containing success status and plans data or error information
        """
        try:
            plans = self.plan_repo.get_all_plans(skip, limit)
            total = len(plans)  # In a real app, you'd get total count separately
            
            plan_responses = [PlanResponse(**plan.to_dict()) for plan in plans]
            
            return {
                "success": True,
                "data": PlanListResponse(plans=plan_responses, total=total),
                "message": "Plans retrieved successfully"
            }
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to retrieve plans: {str(e)}"
            )

    def update_plan(self, encoded_uuid: str, plan_data: PlanUpdate) -> Dict[str, Any]:
        """
        Update an existing plan.
        
        Args:
            encoded_uuid: Encoded UUID string
            plan_data: Plan update data
            
        Returns:
            Dict containing success status and updated plan data or error information
        """
        try:
            plan = self.plan_repo.get_plan_by_uuid(encoded_uuid)
            if not plan:
                return create_error_response(ERROR_PLAN_NOT_FOUND)
            
            if plan_data.name and self.plan_repo.plan_exists(plan_data.name, exclude_id=plan.id):
                return create_error_response(
                    ERROR_PLAN_ALREADY_EXISTS,
                    f"A plan with name '{plan_data.name}' already exists"
                )
            
            updated_plan = self.plan_repo.update_plan(plan.id, plan_data)
            if not updated_plan:
                return create_error_response(ERROR_PLAN_NOT_FOUND)
            
            return {
                "success": True,
                "data": PlanResponse(**updated_plan.to_dict()),
                "message": f"Plan '{updated_plan.name}' updated successfully"
            }
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to update plan: {str(e)}"
            )

    def delete_plan(self, encoded_uuid: str) -> Dict[str, Any]:
        """
        Delete a plan.
        
        Args:
            encoded_uuid: Encoded UUID string
            
        Returns:
            Dict containing success status and message or error information
        """
        try:
            plan = self.plan_repo.get_plan_by_uuid(encoded_uuid)
            if not plan:
                return create_error_response(ERROR_PLAN_NOT_FOUND)
            
            success = self.plan_repo.delete_plan(plan.id)
            if not success:
                return create_error_response(
                    "INTERNAL_SERVER_ERROR",
                    "Failed to delete plan"
                )
            
            return {
                "success": True,
                "message": f"Plan '{plan.name}' deleted successfully"
            }
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to delete plan: {str(e)}"
            )

    # Plan Allowance Management Methods
    def create_plan_allowance(self, allowance_data: PlanAllowanceCreate) -> Dict[str, Any]:
        """
        Create a new plan allowance.
        
        Args:
            allowance_data: Plan allowance creation data
            
        Returns:
            Dict containing success status and allowance data or error information
        """
        try:
            # Check if plan exists
            plan = self.plan_repo.get_plan_by_id(allowance_data.plan_id)
            if not plan:
                return create_error_response(ERROR_PLAN_NOT_FOUND)
            
            # Check if allowance already exists for this plan
            if self.allowance_repo.allowance_exists_for_plan(allowance_data.plan_id):
                return create_error_response(
                    "PLAN_ALLOWANCE_ALREADY_EXISTS",
                    f"Allowance already exists for plan ID {allowance_data.plan_id}"
                )
            
            allowance = self.allowance_repo.create_plan_allowance(allowance_data)
            return {
                "success": True,
                "data": PlanAllowanceResponse(**allowance.to_dict()),
                "message": f"Allowance created for plan ID {allowance.plan_id}"
            }
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to create plan allowance: {str(e)}"
            )

    def get_plan_allowance_by_uuid(self, encoded_uuid: str) -> Dict[str, Any]:
        """
        Get a plan allowance by its encoded UUID.
        
        Args:
            encoded_uuid: Encoded UUID string
            
        Returns:
            Dict containing success status and allowance data or error information
        """
        try:
            allowance = self.allowance_repo.get_allowance_by_uuid(encoded_uuid)
            if not allowance:
                return create_error_response(ERROR_PLAN_ALLOWANCE_NOT_FOUND)
            
            return {
                "success": True,
                "data": PlanAllowanceResponse(**allowance.to_dict()),
                "message": "Plan allowance retrieved successfully"
            }
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to retrieve plan allowance: {str(e)}"
            )

    def get_allowance_by_plan_id(self, plan_id: int) -> Dict[str, Any]:
        """
        Get allowance for a specific plan.
        
        Args:
            plan_id: Plan ID
            
        Returns:
            Dict containing success status and allowance data or error information
        """
        try:
            allowance = self.allowance_repo.get_allowance_by_plan_id(plan_id)
            if not allowance:
                return create_error_response(ERROR_PLAN_ALLOWANCE_NOT_FOUND)
            
            return {
                "success": True,
                "data": PlanAllowanceResponse(**allowance.to_dict()),
                "message": "Plan allowance retrieved successfully"
            }
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to retrieve plan allowance: {str(e)}"
            )

    # Custom Plan Pricing Methods
    def create_custom_plan_pricing(self, pricing_data: CustomPlanPricingCreate) -> Dict[str, Any]:
        """
        Create new custom plan pricing.
        
        Args:
            pricing_data: Custom plan pricing creation data
            
        Returns:
            Dict containing success status and pricing data or error information
        """
        try:
            pricing = self.pricing_repo.create_custom_plan_pricing(pricing_data)
            return {
                "success": True,
                "data": CustomPlanPricingResponse(**pricing.to_dict()),
                "message": "Custom plan pricing created successfully"
            }
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to create custom plan pricing: {str(e)}"
            )

    def get_latest_custom_plan_pricing(self) -> Dict[str, Any]:
        """
        Get the latest custom plan pricing.
        
        Returns:
            Dict containing success status and pricing data or error information
        """
        try:
            pricing = self.pricing_repo.get_latest_pricing()
            if not pricing:
                return create_error_response(ERROR_CUSTOM_PLAN_PRICING_NOT_FOUND)
            
            return {
                "success": True,
                "data": CustomPlanPricingResponse(**pricing.to_dict()),
                "message": "Custom plan pricing retrieved successfully"
            }
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to retrieve custom plan pricing: {str(e)}"
            )

    # Custom Plan Rules Methods
    def create_custom_plan_rule(self, rule_data: CustomPlanRuleCreate) -> Dict[str, Any]:
        """
        Create a new custom plan rule.
        
        Args:
            rule_data: Custom plan rule creation data
            
        Returns:
            Dict containing success status and rule data or error information
        """
        try:
            # Check if suggested plan exists
            plan = self.plan_repo.get_plan_by_id(rule_data.suggested_plan_id)
            if not plan:
                return create_error_response(ERROR_PLAN_NOT_FOUND)
            
            rule = self.rule_repo.create_custom_plan_rule(rule_data)
            return {
                "success": True,
                "data": CustomPlanRuleResponse(**rule.to_dict()),
                "message": "Custom plan rule created successfully"
            }
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to create custom plan rule: {str(e)}"
            )

    def get_custom_plan_rule_by_price(self, price: float) -> Dict[str, Any]:
        """
        Get custom plan rule that matches the given price range.
        
        Args:
            price: Price to check against rule ranges
            
        Returns:
            Dict containing success status and rule data or error information
        """
        try:
            rule = self.rule_repo.get_rule_by_price_range(price)
            if not rule:
                return create_error_response(ERROR_CUSTOM_PLAN_RULE_NOT_FOUND)
            
            return {
                "success": True,
                "data": CustomPlanRuleResponse(**rule.to_dict()),
                "message": "Custom plan rule retrieved successfully"
            }
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to retrieve custom plan rule: {str(e)}"
            )

    # User Subscription Methods
    def create_user_subscription(self, subscription_data: UserSubscriptionCreate) -> Dict[str, Any]:
        """
        Create a new user subscription.
        
        Args:
            subscription_data: User subscription creation data
            
        Returns:
            Dict containing success status and subscription data or error information
        """
        try:
            # Check if plan exists
            plan = self.plan_repo.get_plan_by_id(subscription_data.plan_id)
            if not plan:
                return create_error_response(ERROR_PLAN_NOT_FOUND)
            
            subscription = self.subscription_repo.create_user_subscription(subscription_data)
            return {
                "success": True,
                "data": UserSubscriptionResponse(**subscription.to_dict()),
                "message": f"Subscription created for user {subscription.user_id}"
            }
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to create user subscription: {str(e)}"
            )

    def get_user_active_subscription(self, user_id: int) -> Dict[str, Any]:
        """
        Get active subscription for a user.
        
        Args:
            user_id: User ID
            
        Returns:
            Dict containing success status and subscription data or error information
        """
        try:
            subscription = self.subscription_repo.get_active_subscription_by_user_id(user_id)
            if not subscription:
                return create_error_response(ERROR_USER_SUBSCRIPTION_NOT_FOUND)
            
            return {
                "success": True,
                "data": UserSubscriptionResponse(**subscription.to_dict()),
                "message": "User subscription retrieved successfully"
            }
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to retrieve user subscription: {str(e)}"
            )

    # Usage Management Methods
    def create_user_usage(self, usage_data: UserUsageCreate) -> Dict[str, Any]:
        """
        Create a new user usage record.
        
        Args:
            usage_data: User usage creation data
            
        Returns:
            Dict containing success status and usage data or error information
        """
        try:
            # Check if plan exists
            plan = self.plan_repo.get_plan_by_id(usage_data.plan_id)
            if not plan:
                return create_error_response(ERROR_PLAN_NOT_FOUND)
            
            usage = self.usage_repo.create_user_usage(usage_data)
            return {
                "success": True,
                "data": UserUsageResponse(**usage.to_dict()),
                "message": f"Usage record created for user {usage.user_id}"
            }
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to create user usage: {str(e)}"
            )

    def get_user_current_usage(self, user_id: int, plan_id: int) -> Dict[str, Any]:
        """
        Get current usage for a user and plan.
        
        Args:
            user_id: User ID
            plan_id: Plan ID
            
        Returns:
            Dict containing success status and usage data or error information
        """
        try:
            usage = self.usage_repo.get_current_usage_by_user_id(user_id, plan_id)
            if not usage:
                return create_error_response(ERROR_USER_USAGE_NOT_FOUND)
            
            return {
                "success": True,
                "data": UserUsageResponse(**usage.to_dict()),
                "message": "User usage retrieved successfully"
            }
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to retrieve user usage: {str(e)}"
            )

    # Business Logic Methods
    def check_usage_limits(self, user_id: int, plan_id: int, 
                          sm_usage: int = 0, upm_usage: int = 0, 
                          images_usage: int = 0, audio_usage: int = 0, 
                          docs_usage: int = 0) -> Dict[str, Any]:
        """
        Check if user has sufficient allowance for the requested usage.
        
        Args:
            user_id: User ID
            plan_id: Plan ID
            sm_usage: Standard messages usage to check
            upm_usage: UPM messages usage to check
            images_usage: Images usage to check
            audio_usage: Audio minutes usage to check
            docs_usage: Document pages usage to check
            
        Returns:
            Dict containing success status and allowance information or error
        """
        try:
            # Get current usage
            current_usage = self.usage_repo.get_current_usage_by_user_id(user_id, plan_id)
            if not current_usage:
                return create_error_response(ERROR_USER_USAGE_NOT_FOUND)
            
            # Get plan allowance
            allowance = self.allowance_repo.get_allowance_by_plan_id(plan_id)
            if not allowance:
                return create_error_response(ERROR_PLAN_ALLOWANCE_NOT_FOUND)
            
            # Calculate total usage
            total_sm = current_usage.sm_used + sm_usage
            total_upm = current_usage.upm_used + upm_usage
            total_images = current_usage.images_used + images_usage
            total_audio = current_usage.audio_used + audio_usage
            total_docs = current_usage.docs_used + docs_usage
            
            # Check limits
            if total_sm > allowance.standard_messages:
                return create_error_response(
                    ERROR_INSUFFICIENT_ALLOWANCE,
                    f"Insufficient standard messages allowance. Used: {total_sm}, Limit: {allowance.standard_messages}"
                )
            
            if total_upm > allowance.upm_messages:
                return create_error_response(
                    ERROR_INSUFFICIENT_ALLOWANCE,
                    f"Insufficient UPM messages allowance. Used: {total_upm}, Limit: {allowance.upm_messages}"
                )
            
            if total_images > allowance.images:
                return create_error_response(
                    ERROR_INSUFFICIENT_ALLOWANCE,
                    f"Insufficient images allowance. Used: {total_images}, Limit: {allowance.images}"
                )
            
            if total_audio > allowance.audio_minutes:
                return create_error_response(
                    ERROR_INSUFFICIENT_ALLOWANCE,
                    f"Insufficient audio minutes allowance. Used: {total_audio}, Limit: {allowance.audio_minutes}"
                )
            
            if total_docs > allowance.doc_pages:
                return create_error_response(
                    ERROR_INSUFFICIENT_ALLOWANCE,
                    f"Insufficient document pages allowance. Used: {total_docs}, Limit: {allowance.doc_pages}"
                )
            
            return {
                "success": True,
                "data": {
                    "current_usage": UserUsageResponse(**current_usage.to_dict()),
                    "allowance": PlanAllowanceResponse(**allowance.to_dict()),
                    "remaining": {
                        "standard_messages": allowance.standard_messages - total_sm,
                        "upm_messages": allowance.upm_messages - total_upm,
                        "images": allowance.images - total_images,
                        "audio_minutes": allowance.audio_minutes - total_audio,
                        "doc_pages": allowance.doc_pages - total_docs
                    }
                },
                "message": "Usage limits check passed"
            }
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to check usage limits: {str(e)}"
            )

    def calculate_custom_plan_cost(self, sm_count: int = 0, upm_count: int = 0,
                                 images_count: int = 0, audio_minutes: int = 0,
                                 doc_pages: int = 0) -> Dict[str, Any]:
        """
        Calculate cost for custom plan usage.
        
        Args:
            sm_count: Number of standard messages
            upm_count: Number of UPM messages
            images_count: Number of images
            audio_minutes: Number of audio minutes
            doc_pages: Number of document pages
            
        Returns:
            Dict containing success status and cost calculation or error
        """
        try:
            # Get latest pricing
            pricing = self.pricing_repo.get_latest_pricing()
            if not pricing:
                return create_error_response(ERROR_CUSTOM_PLAN_PRICING_NOT_FOUND)
            
            # Calculate costs
            sm_cost = float(pricing.price_per_sm) * sm_count
            upm_cost = float(pricing.price_per_upm) * upm_count
            images_cost = float(pricing.price_per_image) * images_count
            audio_cost = float(pricing.price_per_audio) * audio_minutes
            docs_cost = float(pricing.price_per_doc) * doc_pages
            
            total_cost = sm_cost + upm_cost + images_cost + audio_cost + docs_cost
            
            # Apply minimum monthly fee
            min_fee = float(pricing.min_monthly_fee)
            final_cost = max(total_cost, min_fee)
            
            # Check for abuse prevention
            abuse_rule = self.rule_repo.get_rule_by_price_range(final_cost)
            suggested_plan = None
            if abuse_rule:
                suggested_plan = self.plan_repo.get_plan_by_id(abuse_rule.suggested_plan_id)
            
            return {
                "success": True,
                "data": {
                    "cost_breakdown": {
                        "standard_messages": sm_cost,
                        "upm_messages": upm_cost,
                        "images": images_cost,
                        "audio_minutes": audio_cost,
                        "doc_pages": docs_cost
                    },
                    "total_cost": total_cost,
                    "final_cost": final_cost,
                    "min_monthly_fee": min_fee,
                    "suggested_plan": PlanResponse(**suggested_plan.to_dict()) if suggested_plan else None,
                    "abuse_detected": abuse_rule is not None
                },
                "message": "Custom plan cost calculated successfully"
            }
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to calculate custom plan cost: {str(e)}"
            ) 