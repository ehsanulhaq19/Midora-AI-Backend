from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.auth_service import AuthService
from app.services.plan_service import PlanService
from app.schemas.plan import PlanCreate, PlanUpdate, PlanResponse, PlanListResponse
from app.constants.error_types import (
    ERROR_ADMIN_ACCESS_REQUIRED,
    ERROR_INVALID_TOKEN,
    ERROR_UNAUTHORIZED
)
from app.utils.response_handler import create_legacy_error_response as create_error_response

router = APIRouter(prefix="/plans", tags=["Plan Management"])
security = HTTPBearer()

@router.post("", response_model=PlanResponse, summary="Create a new subscription plan")
async def create_plan(
    plan_data: PlanCreate,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Create a new subscription plan.
    
    Only admin users can create plans.
    
    Args:
        plan_data: Plan creation data
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Created plan data
    """
    auth_service = AuthService(db)
    user_info = auth_service.require_admin_access(credentials.credentials)
    
    if not user_info:
        raise HTTPException(
            status_code=403,
            detail={
                "success": False,
                "error": {
                    "type": ERROR_ADMIN_ACCESS_REQUIRED,
                    "message": "Admin access required to create plans",
                    "status_code": 403,
                    "error_id": "PLAN_CREATE_001"
                }
            }
        )
    
    plan_service = PlanService(db)
    result = plan_service.create_plan(plan_data)
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 500),
            detail=error.get("message", "Failed to create plan")
        )
    
    return result["data"]

@router.get("", response_model=PlanListResponse, summary="Get all subscription plans")
async def get_all_plans(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of records to return"),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get all subscription plans with pagination.
    
    Accessible by both admin and normal users.
    
    Args:
        skip: Number of records to skip
        limit: Maximum number of records to return
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        List of plans with pagination info
    """
    auth_service = AuthService(db)
    user_info = auth_service.require_admin_or_user_access(credentials.credentials)
    
    if not user_info:
        raise HTTPException(
            status_code=403,
            detail={
                "success": False,
                "error": {
                    "type": ERROR_UNAUTHORIZED,
                    "message": "Authentication required to access plans",
                    "status_code": 403,
                    "error_id": "PLAN_GET_001"
                }
            }
        )
    
    plan_service = PlanService(db)
    result = plan_service.get_all_plans(skip, limit)
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 500),
            detail=error.get("message", "Failed to retrieve plans")
        )
    
    return result["data"]

@router.get("/{plan_uuid}", response_model=PlanResponse, summary="Get a specific subscription plan")
async def get_plan(
    plan_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get a specific subscription plan by UUID.
    
    Accessible by both admin and normal users.
    
    Args:
        plan_uuid: Encoded UUID of the plan
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Plan data
    """
    auth_service = AuthService(db)
    user_info = auth_service.require_admin_or_user_access(credentials.credentials)
    
    if not user_info:
        raise HTTPException(
            status_code=403,
            detail={
                "success": False,
                "error": {
                    "type": ERROR_UNAUTHORIZED,
                    "message": "Authentication required to access plan",
                    "status_code": 403,
                    "error_id": "PLAN_GET_002"
                }
            }
        )
    
    plan_service = PlanService(db)
    result = plan_service.get_plan_by_uuid(plan_uuid)
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 404),
            detail=error.get("message", "Plan not found")
        )
    
    return result["data"]

@router.put("/{plan_uuid}", response_model=PlanResponse, summary="Update a subscription plan")
async def update_plan(
    plan_uuid: str,
    plan_data: PlanUpdate,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Update an existing subscription plan.
    
    Only admin users can update plans.
    
    Args:
        plan_uuid: Encoded UUID of the plan
        plan_data: Plan update data
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Updated plan data
    """
    auth_service = AuthService(db)
    user_info = auth_service.require_admin_access(credentials.credentials)
    
    if not user_info:
        raise HTTPException(
            status_code=403,
            detail={
                "success": False,
                "error": {
                    "type": ERROR_ADMIN_ACCESS_REQUIRED,
                    "message": "Admin access required to update plans",
                    "status_code": 403,
                    "error_id": "PLAN_UPDATE_001"
                }
            }
        )
    
    plan_service = PlanService(db)
    result = plan_service.update_plan(plan_uuid, plan_data)
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 404),
            detail=error.get("message", "Failed to update plan")
        )
    
    return result["data"]

@router.delete("/{plan_uuid}", summary="Delete a subscription plan")
async def delete_plan(
    plan_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Delete a subscription plan.
    
    Only admin users can delete plans.
    
    Args:
        plan_uuid: Encoded UUID of the plan
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Success message
    """
    auth_service = AuthService(db)
    user_info = auth_service.require_admin_access(credentials.credentials)
    
    if not user_info:
        raise HTTPException(
            status_code=403,
            detail={
                "success": False,
                "error": {
                    "type": ERROR_ADMIN_ACCESS_REQUIRED,
                    "message": "Admin access required to delete plans",
                    "status_code": 403,
                    "error_id": "PLAN_DELETE_001"
                }
            }
        )
    
    plan_service = PlanService(db)
    result = plan_service.delete_plan(plan_uuid)
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 404),
            detail=error.get("message", "Failed to delete plan")
        )
    
    return {"message": result["message"]} 