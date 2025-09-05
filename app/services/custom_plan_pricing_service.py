from sqlalchemy.orm import Session
from typing import Dict, Any
from app.repositories.custom_plan_pricing_repository import CustomPlanPricingRepository
from app.schemas.custom_plan_pricing import CustomPlanPricingCreate, CustomPlanPricingUpdate, CustomPlanPricingResponse
from app.utils.response_handler import create_legacy_error_response as create_error_response
from app.constants.error_types import ERROR_CUSTOM_PLAN_PRICING_NOT_FOUND

class CustomPlanPricingService:
    """
    Service class for custom plan pricing management business logic.
    
    This service handles all custom plan pricing-related operations including creation,
    retrieval, updates, and deletion of custom plan pricing configurations.
    """
    
    def __init__(self, db: Session):
        """
        Initialize CustomPlanPricingService with database session and repository.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.pricing_repo = CustomPlanPricingRepository(db)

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

    def get_custom_plan_pricing_by_uuid(self, encoded_uuid: str) -> Dict[str, Any]:
        """
        Get a specific custom plan pricing by UUID.
        
        Args:
            encoded_uuid: Encoded UUID string
            
        Returns:
            Dict containing success status and pricing data or error information
        """
        try:
            pricing = self.pricing_repo.get_pricing_by_uuid(encoded_uuid)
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

    def update_custom_plan_pricing(self, encoded_uuid: str, pricing_data: CustomPlanPricingUpdate) -> Dict[str, Any]:
        """
        Update existing custom plan pricing.
        
        Args:
            encoded_uuid: Encoded UUID string
            pricing_data: Custom plan pricing update data
            
        Returns:
            Dict containing success status and updated pricing data or error information
        """
        try:
            pricing = self.pricing_repo.get_pricing_by_uuid(encoded_uuid)
            if not pricing:
                return create_error_response(ERROR_CUSTOM_PLAN_PRICING_NOT_FOUND)
            
            updated_pricing = self.pricing_repo.update_custom_plan_pricing(pricing.id, pricing_data)
            if not updated_pricing:
                return create_error_response(ERROR_CUSTOM_PLAN_PRICING_NOT_FOUND)
            
            return {
                "success": True,
                "data": CustomPlanPricingResponse(**updated_pricing.to_dict()),
                "message": "Custom plan pricing updated successfully"
            }
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to update custom plan pricing: {str(e)}"
            )

    def delete_custom_plan_pricing(self, encoded_uuid: str) -> Dict[str, Any]:
        """
        Delete custom plan pricing.
        
        Args:
            encoded_uuid: Encoded UUID string
            
        Returns:
            Dict containing success status and message or error information
        """
        try:
            pricing = self.pricing_repo.get_pricing_by_uuid(encoded_uuid)
            if not pricing:
                return create_error_response(ERROR_CUSTOM_PLAN_PRICING_NOT_FOUND)
            
            success = self.pricing_repo.delete_custom_plan_pricing(pricing.id)
            if not success:
                return create_error_response(
                    "INTERNAL_SERVER_ERROR",
                    "Failed to delete custom plan pricing"
                )
            
            return {
                "success": True,
                "message": "Custom plan pricing deleted successfully"
            }
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to delete custom plan pricing: {str(e)}"
            ) 