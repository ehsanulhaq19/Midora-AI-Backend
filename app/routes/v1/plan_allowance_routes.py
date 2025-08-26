from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.auth_service import AuthService
from app.services.plan_allowance_service import PlanAllowanceService
from app.schemas.plan_allowance import PlanAllowanceCreate, PlanAllowanceUpdate, PlanAllowanceResponse
from app.constants.error_types import ERROR_ADMIN_ACCESS_REQUIRED

router = APIRouter(prefix="/plan-allowances", tags=["Plan Allowance Management"])
security = HTTPBearer()

@router.post("", response_model=PlanAllowanceResponse, summary="Create a new plan allowance")
async def create_plan_allowance(
    allowance_data: PlanAllowanceCreate,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Create a new plan allowance.
    
    Only admin users can create plan allowances.
    
    Args:
        allowance_data: Plan allowance creation data
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Created allowance data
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
                    "message": "Admin access required to create plan allowances",
                    "status_code": 403,
                    "error_id": "PLAN_ALLOWANCE_CREATE_001"
                }
            }
        )
    
    allowance_service = PlanAllowanceService(db)
    result = allowance_service.create_plan_allowance(allowance_data)
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 500),
            detail=error.get("message", "Failed to create plan allowance")
        )
    
    return result["data"]

@router.get("/{allowance_uuid}", response_model=PlanAllowanceResponse, summary="Get a specific plan allowance")
async def get_plan_allowance(
    allowance_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get a specific plan allowance by UUID.
    
    Only admin users can view plan allowances.
    
    Args:
        allowance_uuid: Encoded UUID of the allowance
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Plan allowance data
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
                    "message": "Admin access required to view plan allowances",
                    "status_code": 403,
                    "error_id": "PLAN_ALLOWANCE_GET_001"
                }
            }
        )
    
    allowance_service = PlanAllowanceService(db)
    result = allowance_service.get_plan_allowance_by_uuid(allowance_uuid)
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 404),
            detail=error.get("message", "Plan allowance not found")
        )
    
    return result["data"]

@router.get("/plan/{plan_uuid}", response_model=PlanAllowanceResponse, summary="Get allowance for a specific plan")
async def get_allowance_by_plan(
    plan_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get allowance for a specific plan.
    
    Only admin users can view plan allowances.
    
    Args:
        plan_uuid: Encoded UUID of the plan
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Plan allowance data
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
                    "message": "Admin access required to view plan allowances",
                    "status_code": 403,
                    "error_id": "PLAN_ALLOWANCE_GET_002"
                }
            }
        )
    
    allowance_service = PlanAllowanceService(db)
    result = allowance_service.get_allowance_by_plan_uuid(plan_uuid)
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 404),
            detail=error.get("message", "Plan allowance not found")
        )
    
    return result["data"]

@router.put("/{allowance_uuid}", response_model=PlanAllowanceResponse, summary="Update a plan allowance")
async def update_plan_allowance(
    allowance_uuid: str,
    allowance_data: PlanAllowanceUpdate,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Update an existing plan allowance.
    
    Only admin users can update plan allowances.
    
    Args:
        allowance_uuid: Encoded UUID of the allowance
        allowance_data: Plan allowance update data
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Updated allowance data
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
                    "message": "Admin access required to update plan allowances",
                    "status_code": 403,
                    "error_id": "PLAN_ALLOWANCE_UPDATE_001"
                }
            }
        )
    
    allowance_service = PlanAllowanceService(db)
    result = allowance_service.update_plan_allowance(allowance_uuid, allowance_data)
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 404),
            detail=error.get("message", "Failed to update plan allowance")
        )
    
    return result["data"]

@router.delete("/{allowance_uuid}", summary="Delete a plan allowance")
async def delete_plan_allowance(
    allowance_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Delete a plan allowance.
    
    Only admin users can delete plan allowances.
    
    Args:
        allowance_uuid: Encoded UUID of the allowance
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
                    "message": "Admin access required to delete plan allowances",
                    "status_code": 403,
                    "error_id": "PLAN_ALLOWANCE_DELETE_001"
                }
            }
        )
    
    allowance_service = PlanAllowanceService(db)
    result = allowance_service.delete_plan_allowance(allowance_uuid)
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 404),
            detail=error.get("message", "Failed to delete plan allowance")
        )
    
    return {"message": result["message"]} 