from sqlalchemy.orm import Session
from typing import Dict, Any
from app.repositories.subscription_setting_repository import SubscriptionSettingRepository
from app.repositories.subscription_plan_repository import SubscriptionPlanRepository
from app.schemas.subscription_setting import (
    SubscriptionSettingCreate, SubscriptionSettingUpdate, SubscriptionSettingResponse, SubscriptionSettingListResponse
)
from app.utils.response_handler import create_error_response
from app.constants.error_types import (
    ERROR_SUBSCRIPTION_PLAN_NOT_FOUND,
    ERROR_INVALID_INPUT
)
from app.services.uuid_service import uuid_service


class SubscriptionSettingService:
    """
    Service class for subscription setting management business logic.
    
    This service handles all subscription setting-related operations including creation,
    retrieval, updates, and soft deletion of subscription settings.
    """
    
    def __init__(self, db: Session):
        """
        Initialize SubscriptionSettingService with database session and repository.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.setting_repo = SubscriptionSettingRepository(db)
        self.plan_repo = SubscriptionPlanRepository(db)

    def get_all_settings(self, page: int = 1, limit: int = 20) -> Dict[str, Any]:
        """
        Get all subscription settings with pagination.
        
        Args:
            page: Page number (1-based)
            limit: Number of records per page
            
        Returns:
            Dict containing success status and paginated list of settings or error information
        """
        try:
            skip = (page - 1) * limit
            settings = self.setting_repo.get_all_settings(skip=skip, limit=limit)
            total = self.setting_repo.count_all_settings()
            total_pages = (total + limit - 1) // limit if total > 0 else 0
            
            setting_responses = []
            for setting in settings:
                setting_dict = setting.to_dict()
                plan = self.plan_repo.get_plan_by_id(setting.subscription_plan_id)
                if plan:
                    setting_dict["subscription_plan_name"] = plan.name
                setting_responses.append(SubscriptionSettingResponse(**setting_dict))
            
            return {
                "success": True,
                "data": setting_responses,
                "total": total,
                "page": page,
                "limit": limit,
                "total_pages": total_pages,
                "message": f"Retrieved {len(setting_responses)} subscription settings"
            }
        except Exception as e:
            return create_error_response(
                ERROR_INVALID_INPUT,
                f"Failed to retrieve subscription settings: {str(e)}"
            )

    def get_setting_by_uuid(self, encoded_uuid: str) -> Dict[str, Any]:
        """
        Get subscription setting by encoded UUID.
        
        Args:
            encoded_uuid: Encoded UUID of the setting
            
        Returns:
            Dict containing success status and setting data or error information
        """
        try:
            decoded_uuid = uuid_service.decode_uuid(encoded_uuid)
            if not decoded_uuid:
                return create_error_response(
                    "INVALID_ENCODED_UUID",
                    "Invalid encoded UUID provided"
                )

            setting = self.setting_repo.get_setting_by_uuid(decoded_uuid)
            if not setting:
                return create_error_response(
                    ERROR_INVALID_INPUT,
                    "Subscription setting not found"
                )

            setting_dict = setting.to_dict()
            plan = self.plan_repo.get_plan_by_id(setting.subscription_plan_id)
            if plan:
                setting_dict["subscription_plan_name"] = plan.name
            return {
                "success": True,
                "data": SubscriptionSettingResponse(**setting_dict)
            }
        except Exception as e:
            return create_error_response(
                ERROR_INVALID_INPUT,
                f"Failed to retrieve subscription setting: {str(e)}"
            )

    def create_setting(self, setting_data: SubscriptionSettingCreate) -> Dict[str, Any]:
        """
        Create a new subscription setting.
        
        Args:
            setting_data: Setting creation data
            
        Returns:
            Dict containing success status and created setting data or error information
        """
        try:
            plan = self.plan_repo.get_plan_by_id(setting_data.subscription_plan_id)
            if not plan:
                return create_error_response(
                    ERROR_SUBSCRIPTION_PLAN_NOT_FOUND,
                    "Subscription plan not found"
                )

            existing_setting = self.setting_repo.get_setting_by_plan_id(setting_data.subscription_plan_id)
            if existing_setting:
                return create_error_response(
                    ERROR_INVALID_INPUT,
                    "Subscription setting already exists for this plan"
                )

            setting = self.setting_repo.create_setting(setting_data)
            setting_dict = setting.to_dict()
            plan = self.plan_repo.get_plan_by_id(setting.subscription_plan_id)
            if plan:
                setting_dict["subscription_plan_name"] = plan.name
            return {
                "success": True,
                "data": SubscriptionSettingResponse(**setting_dict),
                "message": "Subscription setting created successfully"
            }
        except Exception as e:
            return create_error_response(
                ERROR_INVALID_INPUT,
                f"Failed to create subscription setting: {str(e)}"
            )

    def update_setting(self, encoded_uuid: str, update_data: SubscriptionSettingUpdate) -> Dict[str, Any]:
        """
        Update subscription setting with provided data.
        
        Args:
            encoded_uuid: Encoded UUID of the setting to update
            update_data: Update data
            
        Returns:
            Dict containing success status and updated setting data or error information
        """
        try:
            decoded_uuid = uuid_service.decode_uuid(encoded_uuid)
            if not decoded_uuid:
                return create_error_response(
                    "INVALID_ENCODED_UUID",
                    "Invalid encoded UUID provided"
                )

            setting = self.setting_repo.get_setting_by_uuid(decoded_uuid)
            if not setting:
                return create_error_response(
                    ERROR_INVALID_INPUT,
                    "Subscription setting not found"
                )

            if update_data.subscription_plan_id:
                plan = self.plan_repo.get_plan_by_id(update_data.subscription_plan_id)
                if not plan:
                    return create_error_response(
                        ERROR_SUBSCRIPTION_PLAN_NOT_FOUND,
                        "Subscription plan not found"
                    )

                existing_setting = self.setting_repo.get_setting_by_plan_id(update_data.subscription_plan_id)
                if existing_setting and existing_setting.id != setting.id:
                    return create_error_response(
                        ERROR_INVALID_INPUT,
                        "Subscription setting already exists for this plan"
                    )

            updated_setting = self.setting_repo.update_setting(setting.id, update_data)
            if not updated_setting:
                return create_error_response(
                    ERROR_INVALID_INPUT,
                    "Failed to update subscription setting"
                )

            setting_dict = updated_setting.to_dict()
            plan = self.plan_repo.get_plan_by_id(updated_setting.subscription_plan_id)
            if plan:
                setting_dict["subscription_plan_name"] = plan.name
            return {
                "success": True,
                "data": SubscriptionSettingResponse(**setting_dict),
                "message": "Subscription setting updated successfully"
            }
        except Exception as e:
            return create_error_response(
                ERROR_INVALID_INPUT,
                f"Failed to update subscription setting: {str(e)}"
            )

    def soft_delete_setting(self, encoded_uuid: str) -> Dict[str, Any]:
        """
        Soft delete a subscription setting.
        
        Args:
            encoded_uuid: Encoded UUID of the setting to delete
            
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

            setting = self.setting_repo.get_setting_by_uuid(decoded_uuid)
            if not setting:
                return create_error_response(
                    ERROR_INVALID_INPUT,
                    "Subscription setting not found"
                )

            success = self.setting_repo.soft_delete_setting(setting.id)
            if not success:
                return create_error_response(
                    ERROR_INVALID_INPUT,
                    "Failed to delete subscription setting"
                )

            return {
                "success": True,
                "message": "Subscription setting deleted successfully"
            }
        except Exception as e:
            return create_error_response(
                ERROR_INVALID_INPUT,
                f"Failed to delete subscription setting: {str(e)}"
            )

