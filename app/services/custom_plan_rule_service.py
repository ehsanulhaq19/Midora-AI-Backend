from sqlalchemy.orm import Session
from typing import Dict, Any
from app.repositories.custom_plan_rule_repository import CustomPlanRuleRepository
from app.repositories.plan_repository import PlanRepository
from app.schemas.custom_plan_rule import CustomPlanRuleCreate, CustomPlanRuleUpdate, CustomPlanRuleResponse
from app.utils.response_handler import create_legacy_error_response as create_error_response
from app.constants.error_types import (
    ERROR_CUSTOM_PLAN_RULE_NOT_FOUND, ERROR_PLAN_NOT_FOUND
)

class CustomPlanRuleService:
    """
    Service class for custom plan rule management business logic.
    
    This service handles all custom plan rule-related operations including creation,
    retrieval, updates, and deletion of custom plan rules.
    """
    
    def __init__(self, db: Session):
        """
        Initialize CustomPlanRuleService with database session and repositories.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.rule_repo = CustomPlanRuleRepository(db)
        self.plan_repo = PlanRepository(db)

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

    def get_custom_plan_rule_by_uuid(self, encoded_uuid: str) -> Dict[str, Any]:
        """
        Get a specific custom plan rule by UUID.
        
        Args:
            encoded_uuid: Encoded UUID string
            
        Returns:
            Dict containing success status and rule data or error information
        """
        try:
            rule = self.rule_repo.get_rule_by_uuid(encoded_uuid)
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

    def update_custom_plan_rule(self, encoded_uuid: str, rule_data: CustomPlanRuleUpdate) -> Dict[str, Any]:
        """
        Update an existing custom plan rule.
        
        Args:
            encoded_uuid: Encoded UUID string
            rule_data: Custom plan rule update data
            
        Returns:
            Dict containing success status and updated rule data or error information
        """
        try:
            rule = self.rule_repo.get_rule_by_uuid(encoded_uuid)
            if not rule:
                return create_error_response(ERROR_CUSTOM_PLAN_RULE_NOT_FOUND)
            
            # Check if suggested plan exists (if being updated)
            if rule_data.suggested_plan_id:
                plan = self.plan_repo.get_plan_by_id(rule_data.suggested_plan_id)
                if not plan:
                    return create_error_response(ERROR_PLAN_NOT_FOUND)
            
            updated_rule = self.rule_repo.update_custom_plan_rule(rule.id, rule_data)
            if not updated_rule:
                return create_error_response(ERROR_CUSTOM_PLAN_RULE_NOT_FOUND)
            
            return {
                "success": True,
                "data": CustomPlanRuleResponse(**updated_rule.to_dict()),
                "message": "Custom plan rule updated successfully"
            }
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to update custom plan rule: {str(e)}"
            )

    def delete_custom_plan_rule(self, encoded_uuid: str) -> Dict[str, Any]:
        """
        Delete a custom plan rule.
        
        Args:
            encoded_uuid: Encoded UUID string
            
        Returns:
            Dict containing success status and message or error information
        """
        try:
            rule = self.rule_repo.get_rule_by_uuid(encoded_uuid)
            if not rule:
                return create_error_response(ERROR_CUSTOM_PLAN_RULE_NOT_FOUND)
            
            success = self.rule_repo.delete_custom_plan_rule(rule.id)
            if not success:
                return create_error_response(
                    "INTERNAL_SERVER_ERROR",
                    "Failed to delete custom plan rule"
                )
            
            return {
                "success": True,
                "message": "Custom plan rule deleted successfully"
            }
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to delete custom plan rule: {str(e)}"
            ) 