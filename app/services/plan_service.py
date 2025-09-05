from sqlalchemy.orm import Session
from typing import Dict, Any
from app.repositories.plan_repository import PlanRepository
from app.schemas.plan import PlanCreate, PlanUpdate, PlanResponse, PlanListResponse
from app.utils.response_handler import create_legacy_error_response as create_error_response
from app.constants.error_types import ERROR_PLAN_NOT_FOUND, ERROR_PLAN_ALREADY_EXISTS

class PlanService:
    """
    Service class for plan management business logic.
    
    This service handles all plan-related operations including creation,
    retrieval, updates, and deletion of subscription plans.
    """
    
    def __init__(self, db: Session):
        """
        Initialize PlanService with database session and repository.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.plan_repo = PlanRepository(db)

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