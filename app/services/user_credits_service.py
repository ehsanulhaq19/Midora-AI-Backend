from sqlalchemy.orm import Session
from typing import Dict, Any, Optional
import logging
from app.repositories.user_credits_repository import UserCreditsRepository
from app.repositories.user_repository import UserRepository
from app.repositories.subscription_repository import SubscriptionRepository
from app.repositories.subscription_plan_repository import SubscriptionPlanRepository
from sqlalchemy import func
from app.models.query_usage import QueryUsage
from app.schemas.subscription_plan import SubscriptionPlanResponse
from app.schemas.user_credits import (
    UserCreditsCreate, UserCreditsUpdate, UserCreditsResponse
)
from app.utils.response_handler import create_error_response
from app.constants.error_types import (
    ERROR_USER_NOT_FOUND,
    ERROR_SUBSCRIPTION_NOT_FOUND,
    ERROR_INVALID_INPUT
)
from app.services.uuid_service import uuid_service


class UserCreditsService:
    """
    Service class for user credits management business logic.
    
    This service handles all user credits-related operations including creation,
    retrieval, updates, and soft deletion of user credits records.
    """
    
    def __init__(self, db: Session):
        """
        Initialize UserCreditsService with database session and repository.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.credits_repo = UserCreditsRepository(db)
        self.user_repo = UserRepository(db)
        self.subscription_repo = SubscriptionRepository(db)
        self.plan_repo = SubscriptionPlanRepository(db)

    def get_credits_by_uuid(self, encoded_uuid: str) -> Dict[str, Any]:
        """
        Get user credits by encoded UUID.
        
        Args:
            encoded_uuid: Encoded UUID of the credits record
            
        Returns:
            Dict containing success status and credits data or error information
        """
        try:
            decoded_uuid = uuid_service.decode_uuid(encoded_uuid)
            if not decoded_uuid:
                return create_error_response(
                    "INVALID_ENCODED_UUID",
                    "Invalid encoded UUID provided"
                )

            credits = self.credits_repo.get_credits_by_uuid(decoded_uuid)
            if not credits:
                return create_error_response(
                    ERROR_INVALID_INPUT,
                    "User credits not found"
                )

            return {
                "success": True,
                "data": UserCreditsResponse(**credits.to_dict())
            }
        except Exception as e:
            return create_error_response(
                ERROR_INVALID_INPUT,
                f"Failed to retrieve user credits: {str(e)}"
            )

    def get_credits_by_user_id(self, user_id: int) -> Dict[str, Any]:
        """
        Get user credits by user ID.
        
        Args:
            user_id: User ID
            
        Returns:
            Dict containing success status and credits data or error information
        """
        try:
            credits = self.credits_repo.get_credits_by_user_id(user_id)
            if not credits:
                return create_error_response(
                    ERROR_INVALID_INPUT,
                    "User credits not found"
                )

            return {
                "success": True,
                "data": UserCreditsResponse(**credits.to_dict())
            }
        except Exception as e:
            return create_error_response(
                ERROR_INVALID_INPUT,
                f"Failed to retrieve user credits: {str(e)}"
            )

    def create_credits(self, credits_data: UserCreditsCreate) -> Dict[str, Any]:
        """
        Create a new user credits record.
        
        Args:
            credits_data: Credits creation data
            
        Returns:
            Dict containing success status and created credits data or error information
        """
        try:
            user = self.user_repo.get_user_by_id(credits_data.user_id)
            if not user:
                return create_error_response(
                    ERROR_USER_NOT_FOUND,
                    "User not found"
                )

            if credits_data.subscription_id:
                subscription = self.subscription_repo.get_subscription_by_id(credits_data.subscription_id)
                if not subscription:
                    return create_error_response(
                        ERROR_SUBSCRIPTION_NOT_FOUND,
                        "Subscription not found"
                    )

            existing_credits = self.credits_repo.get_credits_by_user_id(credits_data.user_id)
            if existing_credits:
                return create_error_response(
                    ERROR_INVALID_INPUT,
                    "User credits already exist for this user"
                )

            credits = self.credits_repo.create_credits(credits_data)
            return {
                "success": True,
                "data": UserCreditsResponse(**credits.to_dict()),
                "message": "User credits created successfully"
            }
        except Exception as e:
            return create_error_response(
                ERROR_INVALID_INPUT,
                f"Failed to create user credits: {str(e)}"
            )

    def update_credits(self, encoded_uuid: str, update_data: UserCreditsUpdate) -> Dict[str, Any]:
        """
        Update user credits with provided data.
        
        Args:
            encoded_uuid: Encoded UUID of the credits record to update
            update_data: Update data
            
        Returns:
            Dict containing success status and updated credits data or error information
        """
        try:
            decoded_uuid = uuid_service.decode_uuid(encoded_uuid)
            if not decoded_uuid:
                return create_error_response(
                    "INVALID_ENCODED_UUID",
                    "Invalid encoded UUID provided"
                )

            credits = self.credits_repo.get_credits_by_uuid(decoded_uuid)
            if not credits:
                return create_error_response(
                    ERROR_INVALID_INPUT,
                    "User credits not found"
                )

            if update_data.user_id:
                user = self.user_repo.get_user_by_id(update_data.user_id)
                if not user:
                    return create_error_response(
                        ERROR_USER_NOT_FOUND,
                        "User not found"
                    )

            if update_data.subscription_id:
                subscription = self.subscription_repo.get_subscription_by_id(update_data.subscription_id)
                if not subscription:
                    return create_error_response(
                        ERROR_SUBSCRIPTION_NOT_FOUND,
                        "Subscription not found"
                    )

            updated_credits = self.credits_repo.update_credits(credits.id, update_data)
            if not updated_credits:
                return create_error_response(
                    ERROR_INVALID_INPUT,
                    "Failed to update user credits"
                )

            return {
                "success": True,
                "data": UserCreditsResponse(**updated_credits.to_dict()),
                "message": "User credits updated successfully"
            }
        except Exception as e:
            return create_error_response(
                ERROR_INVALID_INPUT,
                f"Failed to update user credits: {str(e)}"
            )

    def soft_delete_credits(self, encoded_uuid: str) -> Dict[str, Any]:
        """
        Soft delete user credits.
        
        Args:
            encoded_uuid: Encoded UUID of the credits record to delete
            
        Returns:
            Dict containing success status or error information
        """
        try:
            decoded_uuid = uuid_service.decode_uuid(encoded_uuid)
            if not decoded_uuid:
                return create_error_response(
                    "INVALID_ENCODED_UUID",
                    "Invalid encoded UUID provided"
                )

            credits = self.credits_repo.get_credits_by_uuid(decoded_uuid)
            if not credits:
                return create_error_response(
                    ERROR_INVALID_INPUT,
                    "User credits not found"
                )

            success = self.credits_repo.soft_delete_credits(credits.id)
            if not success:
                return create_error_response(
                    ERROR_INVALID_INPUT,
                    "Failed to delete user credits"
                )

            return {
                "success": True,
                "message": "User credits deleted successfully"
            }
        except Exception as e:
            return create_error_response(
                ERROR_INVALID_INPUT,
                f"Failed to delete user credits: {str(e)}"
            )

    def get_user_credits_and_subscription_info(self, user_id: int) -> Dict[str, Any]:
        """
        Get user credits and subscription information.
        
        Args:
            user_id: User ID
            
        Returns:
            Dict containing success status and user credits/subscription data or error information
        """
        try:
            credits = self.credits_repo.get_credits_by_user_id(user_id)
            active_subscription = self.subscription_repo.get_active_subscription_by_user_id(user_id)
            
            available_credits = 0.0
            used_credits = 0.0
            plan_name = None
            next_billing_date = None
            plan_details = None
            
            if credits:
                available_credits = float(credits.credits_available) if credits.credits_available else 0.0
                used_credits = float(credits.credits_used) if credits.credits_used else 0.0
            
            if active_subscription:
                plan = self.plan_repo.get_plan_by_id(active_subscription.plan_id)
                if plan:
                    plan_name = plan.name
                    plan_details = SubscriptionPlanResponse(**plan.to_dict()).model_dump()
                
                if active_subscription.current_period_end:
                    next_billing_date = active_subscription.current_period_end.isoformat()
            
            return {
                "success": True,
                "data": {
                    "available_credits": available_credits,
                    "used_credits": used_credits,
                    "plan_name": plan_name,
                    "next_billing_date": next_billing_date,
                    "plan_details": plan_details
                }
            }
        except Exception as e:
            return create_error_response(
                ERROR_INVALID_INPUT,
                f"Failed to retrieve user credits and subscription info: {str(e)}"
            )

    def update_user_credits_from_query_usage(self, user_id: int) -> Dict[str, Any]:
        """
        Update user credits_used by summing query usage total_credits for the user's active subscription.
        
        Only sums QueryUsage records where subscription_id matches the user's active subscription ID.
        
        Args:
            user_id: User ID
            
        Returns:
            Dict containing success status or error information
        """
        try:
            credits = self.credits_repo.get_credits_by_user_id(user_id)
            if not credits:
                return {
                    "success": True,
                    "message": "No user credits found for user"
                }
            
            active_subscription = self.subscription_repo.get_active_subscription_by_user_id(user_id)
            if not active_subscription:
                return {
                    "success": True,
                    "message": "No active subscription found for user"
                }
            
            total_credits_used = self.db.query(
                func.coalesce(func.sum(QueryUsage.total_credits), 0)
            ).filter(
                QueryUsage.user_id == user_id,
                QueryUsage.subscription_id == active_subscription.id
            ).scalar()
            
            total_credits_used = float(total_credits_used) if total_credits_used else 0.0
            
            if credits.credits_used != total_credits_used:
                update_data = UserCreditsUpdate(credits_used=total_credits_used)
                updated_credits = self.credits_repo.update_credits(credits.id, update_data)
                
                if updated_credits:
                    return {
                        "success": True,
                        "message": f"User credits updated successfully. Credits used: {total_credits_used}",
                        "credits_used": total_credits_used
                    }
                else:
                    return create_error_response(
                        ERROR_INVALID_INPUT,
                        "Failed to update user credits"
                    )
            else:
                return {
                    "success": True,
                    "message": "User credits already up to date",
                    "credits_used": total_credits_used
                }
        except Exception as e:
            logging.getLogger(__name__).error(f"Error updating user credits from query usage: {str(e)}")
            return create_error_response(
                ERROR_INVALID_INPUT,
                f"Failed to update user credits: {str(e)}"
            )
