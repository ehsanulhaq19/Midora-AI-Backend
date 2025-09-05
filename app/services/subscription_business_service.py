from sqlalchemy.orm import Session
from typing import Dict, Any
from app.repositories.user_usage_repository import UserUsageRepository
from app.repositories.plan_allowance_repository import PlanAllowanceRepository
from app.repositories.custom_plan_pricing_repository import CustomPlanPricingRepository
from app.repositories.custom_plan_rule_repository import CustomPlanRuleRepository
from app.repositories.plan_repository import PlanRepository
from app.schemas.user_usage import UserUsageResponse
from app.schemas.plan_allowance import PlanAllowanceResponse
from app.schemas.plan import PlanResponse
from app.utils.response_handler import create_legacy_error_response as create_error_response
from app.constants.error_types import (
    ERROR_USER_USAGE_NOT_FOUND, ERROR_PLAN_ALLOWANCE_NOT_FOUND,
    ERROR_CUSTOM_PLAN_PRICING_NOT_FOUND, ERROR_INSUFFICIENT_ALLOWANCE
)

class SubscriptionBusinessService:
    """
    Service class for subscription business logic operations.
    
    This service handles complex business logic operations such as usage limit checking
    and custom plan cost calculation.
    """
    
    def __init__(self, db: Session):
        """
        Initialize SubscriptionBusinessService with database session and repositories.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.usage_repo = UserUsageRepository(db)
        self.allowance_repo = PlanAllowanceRepository(db)
        self.pricing_repo = CustomPlanPricingRepository(db)
        self.rule_repo = CustomPlanRuleRepository(db)
        self.plan_repo = PlanRepository(db)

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