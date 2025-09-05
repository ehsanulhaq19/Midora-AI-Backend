from sqlalchemy.orm import Session
from typing import Dict, Any
from app.repositories.user_subscription_repository import UserSubscriptionRepository
from app.repositories.plan_repository import PlanRepository
from app.schemas.user_subscription import UserSubscriptionCreate, UserSubscriptionUpdate, UserSubscriptionResponse
from app.utils.response_handler import create_legacy_error_response as create_error_response
from app.constants.error_types import (
    ERROR_USER_SUBSCRIPTION_NOT_FOUND, ERROR_PLAN_NOT_FOUND
)

class UserSubscriptionService:
    """
    Service class for user subscription management business logic.
    
    This service handles all user subscription-related operations including creation,
    retrieval, updates, and deletion of user subscriptions.
    """
    
    def __init__(self, db: Session):
        """
        Initialize UserSubscriptionService with database session and repositories.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.subscription_repo = UserSubscriptionRepository(db)
        self.plan_repo = PlanRepository(db)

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

    def get_user_subscription_by_uuid(self, encoded_uuid: str) -> Dict[str, Any]:
        """
        Get a specific user subscription by UUID.
        
        Args:
            encoded_uuid: Encoded UUID string
            
        Returns:
            Dict containing success status and subscription data or error information
        """
        try:
            subscription = self.subscription_repo.get_subscription_by_uuid(encoded_uuid)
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

    def update_user_subscription(self, encoded_uuid: str, subscription_data: UserSubscriptionUpdate) -> Dict[str, Any]:
        """
        Update an existing user subscription.
        
        Args:
            encoded_uuid: Encoded UUID string
            subscription_data: User subscription update data
            
        Returns:
            Dict containing success status and updated subscription data or error information
        """
        try:
            subscription = self.subscription_repo.get_subscription_by_uuid(encoded_uuid)
            if not subscription:
                return create_error_response(ERROR_USER_SUBSCRIPTION_NOT_FOUND)
            
            # Check if plan exists (if being updated)
            if subscription_data.plan_id:
                plan = self.plan_repo.get_plan_by_id(subscription_data.plan_id)
                if not plan:
                    return create_error_response(ERROR_PLAN_NOT_FOUND)
            
            updated_subscription = self.subscription_repo.update_user_subscription(subscription.id, subscription_data)
            if not updated_subscription:
                return create_error_response(ERROR_USER_SUBSCRIPTION_NOT_FOUND)
            
            return {
                "success": True,
                "data": UserSubscriptionResponse(**updated_subscription.to_dict()),
                "message": f"Subscription updated for user {updated_subscription.user_id}"
            }
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to update user subscription: {str(e)}"
            )

    def delete_user_subscription(self, encoded_uuid: str) -> Dict[str, Any]:
        """
        Delete a user subscription.
        
        Args:
            encoded_uuid: Encoded UUID string
            
        Returns:
            Dict containing success status and message or error information
        """
        try:
            subscription = self.subscription_repo.get_subscription_by_uuid(encoded_uuid)
            if not subscription:
                return create_error_response(ERROR_USER_SUBSCRIPTION_NOT_FOUND)
            
            success = self.subscription_repo.delete_user_subscription(subscription.id)
            if not success:
                return create_error_response(
                    "INTERNAL_SERVER_ERROR",
                    "Failed to delete user subscription"
                )
            
            return {
                "success": True,
                "message": f"Subscription deleted for user {subscription.user_id}"
            }
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to delete user subscription: {str(e)}"
            )

    def deactivate_user_subscription(self, encoded_uuid: str) -> Dict[str, Any]:
        """
        Deactivate a user subscription.
        
        Args:
            encoded_uuid: Encoded UUID string
            
        Returns:
            Dict containing success status and message or error information
        """
        try:
            subscription = self.subscription_repo.get_subscription_by_uuid(encoded_uuid)
            if not subscription:
                return create_error_response(ERROR_USER_SUBSCRIPTION_NOT_FOUND)
            
            success = self.subscription_repo.deactivate_user_subscription(subscription.id)
            if not success:
                return create_error_response(
                    "INTERNAL_SERVER_ERROR",
                    "Failed to deactivate user subscription"
                )
            
            return {
                "success": True,
                "message": f"Subscription deactivated for user {subscription.user_id}"
            }
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to deactivate user subscription: {str(e)}"
            )

    def get_user_subscription_by_uuid_for_user(self, encoded_uuid: str, user_id: int) -> Dict[str, Any]:
        """
        Get a specific user subscription by UUID, ensuring it belongs to the requesting user.
        
        Args:
            encoded_uuid: Encoded UUID string
            user_id: ID of the requesting user
            
        Returns:
            Dict containing success status and subscription data or error information
        """
        try:
            subscription = self.subscription_repo.get_subscription_by_uuid(encoded_uuid)
            if not subscription:
                return create_error_response(ERROR_USER_SUBSCRIPTION_NOT_FOUND)
            
            # Check if the subscription belongs to the requesting user
            if subscription.user_id != user_id:
                return create_error_response(
                    "DATA_ACCESS_DENIED",
                    "Access denied: You can only access your own subscriptions"
                )
            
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

    def update_user_subscription_for_user(self, encoded_uuid: str, subscription_data: UserSubscriptionUpdate, user_id: int) -> Dict[str, Any]:
        """
        Update an existing user subscription, ensuring it belongs to the requesting user.
        
        Args:
            encoded_uuid: Encoded UUID string
            subscription_data: User subscription update data
            user_id: ID of the requesting user
            
        Returns:
            Dict containing success status and updated subscription data or error information
        """
        try:
            subscription = self.subscription_repo.get_subscription_by_uuid(encoded_uuid)
            if not subscription:
                return create_error_response(ERROR_USER_SUBSCRIPTION_NOT_FOUND)
            
            # Check if the subscription belongs to the requesting user
            if subscription.user_id != user_id:
                return create_error_response(
                    "DATA_ACCESS_DENIED",
                    "Access denied: You can only update your own subscriptions"
                )
            
            # Check if plan exists (if being updated)
            if subscription_data.plan_id:
                plan = self.plan_repo.get_plan_by_id(subscription_data.plan_id)
                if not plan:
                    return create_error_response(ERROR_PLAN_NOT_FOUND)
            
            updated_subscription = self.subscription_repo.update_user_subscription(subscription.id, subscription_data)
            if not updated_subscription:
                return create_error_response(ERROR_USER_SUBSCRIPTION_NOT_FOUND)
            
            return {
                "success": True,
                "data": UserSubscriptionResponse(**updated_subscription.to_dict()),
                "message": f"Subscription updated for user {updated_subscription.user_id}"
            }
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to update user subscription: {str(e)}"
            )

    def delete_user_subscription_for_user(self, encoded_uuid: str, user_id: int) -> Dict[str, Any]:
        """
        Delete a user subscription, ensuring it belongs to the requesting user.
        
        Args:
            encoded_uuid: Encoded UUID string
            user_id: ID of the requesting user
            
        Returns:
            Dict containing success status and message or error information
        """
        try:
            subscription = self.subscription_repo.get_subscription_by_uuid(encoded_uuid)
            if not subscription:
                return create_error_response(ERROR_USER_SUBSCRIPTION_NOT_FOUND)
            
            # Check if the subscription belongs to the requesting user
            if subscription.user_id != user_id:
                return create_error_response(
                    "DATA_ACCESS_DENIED",
                    "Access denied: You can only delete your own subscriptions"
                )
            
            success = self.subscription_repo.delete_user_subscription(subscription.id)
            if not success:
                return create_error_response(
                    "INTERNAL_SERVER_ERROR",
                    "Failed to delete user subscription"
                )
            
            return {
                "success": True,
                "message": f"Subscription deleted for user {subscription.user_id}"
            }
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to delete user subscription: {str(e)}"
            )

    def deactivate_user_subscription_for_user(self, encoded_uuid: str, user_id: int) -> Dict[str, Any]:
        """
        Deactivate a user subscription, ensuring it belongs to the requesting user.
        
        Args:
            encoded_uuid: Encoded UUID string
            user_id: ID of the requesting user
            
        Returns:
            Dict containing success status and message or error information
        """
        try:
            subscription = self.subscription_repo.get_subscription_by_uuid(encoded_uuid)
            if not subscription:
                return create_error_response(ERROR_USER_SUBSCRIPTION_NOT_FOUND)
            
            # Check if the subscription belongs to the requesting user
            if subscription.user_id != user_id:
                return create_error_response(
                    "DATA_ACCESS_DENIED",
                    "Access denied: You can only deactivate your own subscriptions"
                )
            
            success = self.subscription_repo.deactivate_user_subscription(subscription.id)
            if not success:
                return create_error_response(
                    "INTERNAL_SERVER_ERROR",
                    "Failed to deactivate user subscription"
                )
            
            return {
                "success": True,
                "message": f"Subscription deactivated for user {subscription.user_id}"
            }
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to deactivate user subscription: {str(e)}"
            ) 