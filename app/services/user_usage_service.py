from sqlalchemy.orm import Session
from typing import Dict, Any
from app.repositories.user_usage_repository import UserUsageRepository
from app.repositories.plan_repository import PlanRepository
from app.schemas.user_usage import UserUsageCreate, UserUsageUpdate, UserUsageResponse
from app.utils.response_handler import create_legacy_error_response as create_error_response
from app.constants.error_types import (
    ERROR_USER_USAGE_NOT_FOUND, ERROR_PLAN_NOT_FOUND
)

class UserUsageService:
    """
    Service class for user usage management business logic.
    
    This service handles all user usage-related operations including creation,
    retrieval, updates, and deletion of user usage records.
    """
    
    def __init__(self, db: Session):
        """
        Initialize UserUsageService with database session and repositories.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.usage_repo = UserUsageRepository(db)
        self.plan_repo = PlanRepository(db)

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

    def get_user_usage_by_uuid(self, encoded_uuid: str) -> Dict[str, Any]:
        """
        Get a specific user usage record by UUID.
        
        Args:
            encoded_uuid: Encoded UUID string
            
        Returns:
            Dict containing success status and usage data or error information
        """
        try:
            usage = self.usage_repo.get_usage_by_uuid(encoded_uuid)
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

    def update_user_usage(self, encoded_uuid: str, usage_data: UserUsageUpdate) -> Dict[str, Any]:
        """
        Update an existing user usage record.
        
        Args:
            encoded_uuid: Encoded UUID string
            usage_data: User usage update data
            
        Returns:
            Dict containing success status and updated usage data or error information
        """
        try:
            usage = self.usage_repo.get_usage_by_uuid(encoded_uuid)
            if not usage:
                return create_error_response(ERROR_USER_USAGE_NOT_FOUND)
            
            updated_usage = self.usage_repo.update_user_usage(usage.id, usage_data)
            if not updated_usage:
                return create_error_response(ERROR_USER_USAGE_NOT_FOUND)
            
            return {
                "success": True,
                "data": UserUsageResponse(**updated_usage.to_dict()),
                "message": f"Usage record updated for user {updated_usage.user_id}"
            }
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to update user usage: {str(e)}"
            )

    def increment_user_usage(self, encoded_uuid: str, sm_increment: int = 0, 
                           upm_increment: int = 0, images_increment: int = 0, 
                           audio_increment: int = 0, docs_increment: int = 0) -> Dict[str, Any]:
        """
        Increment usage counters for a user usage record.
        
        Args:
            encoded_uuid: Encoded UUID string
            sm_increment: Standard messages increment
            upm_increment: UPM messages increment
            images_increment: Images increment
            audio_increment: Audio minutes increment
            docs_increment: Document pages increment
            
        Returns:
            Dict containing success status and updated usage data or error information
        """
        try:
            usage = self.usage_repo.get_usage_by_uuid(encoded_uuid)
            if not usage:
                return create_error_response(ERROR_USER_USAGE_NOT_FOUND)
            
            updated_usage = self.usage_repo.increment_usage(
                usage.id, sm_increment, upm_increment, images_increment, audio_increment, docs_increment
            )
            if not updated_usage:
                return create_error_response(ERROR_USER_USAGE_NOT_FOUND)
            
            return {
                "success": True,
                "data": UserUsageResponse(**updated_usage.to_dict()),
                "message": f"Usage incremented for user {updated_usage.user_id}"
            }
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to increment user usage: {str(e)}"
            )

    def delete_user_usage(self, encoded_uuid: str) -> Dict[str, Any]:
        """
        Delete a user usage record.
        
        Args:
            encoded_uuid: Encoded UUID string
            
        Returns:
            Dict containing success status and message or error information
        """
        try:
            usage = self.usage_repo.get_usage_by_uuid(encoded_uuid)
            if not usage:
                return create_error_response(ERROR_USER_USAGE_NOT_FOUND)
            
            success = self.usage_repo.delete_user_usage(usage.id)
            if not success:
                return create_error_response(
                    "INTERNAL_SERVER_ERROR",
                    "Failed to delete user usage"
                )
            
            return {
                "success": True,
                "message": f"Usage record deleted for user {usage.user_id}"
            }
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to delete user usage: {str(e)}"
            )

    def get_user_usage_by_uuid_for_user(self, encoded_uuid: str, user_id: int) -> Dict[str, Any]:
        """
        Get a specific user usage record by UUID, ensuring it belongs to the requesting user.
        
        Args:
            encoded_uuid: Encoded UUID string
            user_id: ID of the requesting user
            
        Returns:
            Dict containing success status and usage data or error information
        """
        try:
            usage = self.usage_repo.get_usage_by_uuid(encoded_uuid)
            if not usage:
                return create_error_response(ERROR_USER_USAGE_NOT_FOUND)
            
            # Check if the usage record belongs to the requesting user
            if usage.user_id != user_id:
                return create_error_response(
                    "DATA_ACCESS_DENIED",
                    "Access denied: You can only access your own usage records"
                )
            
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

    def update_user_usage_for_user(self, encoded_uuid: str, usage_data: UserUsageUpdate, user_id: int) -> Dict[str, Any]:
        """
        Update an existing user usage record, ensuring it belongs to the requesting user.
        
        Args:
            encoded_uuid: Encoded UUID string
            usage_data: User usage update data
            user_id: ID of the requesting user
            
        Returns:
            Dict containing success status and updated usage data or error information
        """
        try:
            usage = self.usage_repo.get_usage_by_uuid(encoded_uuid)
            if not usage:
                return create_error_response(ERROR_USER_USAGE_NOT_FOUND)
            
            # Check if the usage record belongs to the requesting user
            if usage.user_id != user_id:
                return create_error_response(
                    "DATA_ACCESS_DENIED",
                    "Access denied: You can only update your own usage records"
                )
            
            updated_usage = self.usage_repo.update_user_usage(usage.id, usage_data)
            if not updated_usage:
                return create_error_response(ERROR_USER_USAGE_NOT_FOUND)
            
            return {
                "success": True,
                "data": UserUsageResponse(**updated_usage.to_dict()),
                "message": f"Usage record updated for user {updated_usage.user_id}"
            }
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to update user usage: {str(e)}"
            )

    def increment_user_usage_for_user(self, encoded_uuid: str, user_id: int, sm_increment: int = 0, 
                                    upm_increment: int = 0, images_increment: int = 0, 
                                    audio_increment: int = 0, docs_increment: int = 0) -> Dict[str, Any]:
        """
        Increment usage counters for a user usage record, ensuring it belongs to the requesting user.
        
        Args:
            encoded_uuid: Encoded UUID string
            user_id: ID of the requesting user
            sm_increment: Standard messages increment
            upm_increment: UPM messages increment
            images_increment: Images increment
            audio_increment: Audio minutes increment
            docs_increment: Document pages increment
            
        Returns:
            Dict containing success status and updated usage data or error information
        """
        try:
            usage = self.usage_repo.get_usage_by_uuid(encoded_uuid)
            if not usage:
                return create_error_response(ERROR_USER_USAGE_NOT_FOUND)
            
            # Check if the usage record belongs to the requesting user
            if usage.user_id != user_id:
                return create_error_response(
                    "DATA_ACCESS_DENIED",
                    "Access denied: You can only increment your own usage records"
                )
            
            updated_usage = self.usage_repo.increment_usage(
                usage.id, sm_increment, upm_increment, images_increment, audio_increment, docs_increment
            )
            if not updated_usage:
                return create_error_response(ERROR_USER_USAGE_NOT_FOUND)
            
            return {
                "success": True,
                "data": UserUsageResponse(**updated_usage.to_dict()),
                "message": f"Usage incremented for user {updated_usage.user_id}"
            }
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to increment user usage: {str(e)}"
            )

    def delete_user_usage_for_user(self, encoded_uuid: str, user_id: int) -> Dict[str, Any]:
        """
        Delete a user usage record, ensuring it belongs to the requesting user.
        
        Args:
            encoded_uuid: Encoded UUID string
            user_id: ID of the requesting user
            
        Returns:
            Dict containing success status and message or error information
        """
        try:
            usage = self.usage_repo.get_usage_by_uuid(encoded_uuid)
            if not usage:
                return create_error_response(ERROR_USER_USAGE_NOT_FOUND)
            
            # Check if the usage record belongs to the requesting user
            if usage.user_id != user_id:
                return create_error_response(
                    "DATA_ACCESS_DENIED",
                    "Access denied: You can only delete your own usage records"
                )
            
            success = self.usage_repo.delete_user_usage(usage.id)
            if not success:
                return create_error_response(
                    "INTERNAL_SERVER_ERROR",
                    "Failed to delete user usage"
                )
            
            return {
                "success": True,
                "message": f"Usage record deleted for user {usage.user_id}"
            }
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to delete user usage: {str(e)}"
            ) 