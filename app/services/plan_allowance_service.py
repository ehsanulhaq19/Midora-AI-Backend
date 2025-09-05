from sqlalchemy.orm import Session
from typing import Dict, Any
from app.repositories.plan_allowance_repository import PlanAllowanceRepository
from app.repositories.plan_repository import PlanRepository
from app.schemas.plan_allowance import PlanAllowanceCreate, PlanAllowanceUpdate, PlanAllowanceResponse
from app.utils.response_handler import create_legacy_error_response as create_error_response
from app.constants.error_types import (
    ERROR_PLAN_ALLOWANCE_NOT_FOUND, ERROR_PLAN_NOT_FOUND
)

class PlanAllowanceService:
    """
    Service class for plan allowance management business logic.
    
    This service handles all plan allowance-related operations including creation,
    retrieval, updates, and deletion of plan allowances.
    """
    
    def __init__(self, db: Session):
        """
        Initialize PlanAllowanceService with database session and repositories.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.allowance_repo = PlanAllowanceRepository(db)
        self.plan_repo = PlanRepository(db)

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

    def get_allowance_by_plan_uuid(self, plan_uuid: str) -> Dict[str, Any]:
        """
        Get allowance for a specific plan by plan UUID.
        
        Args:
            plan_uuid: Encoded UUID of the plan
            
        Returns:
            Dict containing success status and allowance data or error information
        """
        try:
            # Get plan by UUID
            plan = self.plan_repo.get_plan_by_uuid(plan_uuid)
            if not plan:
                return create_error_response(ERROR_PLAN_NOT_FOUND)
            
            # Get allowance for the plan
            allowance = self.allowance_repo.get_allowance_by_plan_id(plan.id)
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

    def update_plan_allowance(self, encoded_uuid: str, allowance_data: PlanAllowanceUpdate) -> Dict[str, Any]:
        """
        Update an existing plan allowance.
        
        Args:
            encoded_uuid: Encoded UUID string
            allowance_data: Plan allowance update data
            
        Returns:
            Dict containing success status and updated allowance data or error information
        """
        try:
            allowance = self.allowance_repo.get_allowance_by_uuid(encoded_uuid)
            if not allowance:
                return create_error_response(ERROR_PLAN_ALLOWANCE_NOT_FOUND)
            
            updated_allowance = self.allowance_repo.update_plan_allowance(allowance.id, allowance_data)
            if not updated_allowance:
                return create_error_response(ERROR_PLAN_ALLOWANCE_NOT_FOUND)
            
            return {
                "success": True,
                "data": PlanAllowanceResponse(**updated_allowance.to_dict()),
                "message": f"Allowance updated for plan ID {updated_allowance.plan_id}"
            }
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to update plan allowance: {str(e)}"
            )

    def delete_plan_allowance(self, encoded_uuid: str) -> Dict[str, Any]:
        """
        Delete a plan allowance.
        
        Args:
            encoded_uuid: Encoded UUID string
            
        Returns:
            Dict containing success status and message or error information
        """
        try:
            allowance = self.allowance_repo.get_allowance_by_uuid(encoded_uuid)
            if not allowance:
                return create_error_response(ERROR_PLAN_ALLOWANCE_NOT_FOUND)
            
            success = self.allowance_repo.delete_plan_allowance(allowance.id)
            if not success:
                return create_error_response(
                    "INTERNAL_SERVER_ERROR",
                    "Failed to delete plan allowance"
                )
            
            return {
                "success": True,
                "message": f"Allowance deleted for plan ID {allowance.plan_id}"
            }
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to delete plan allowance: {str(e)}"
            ) 