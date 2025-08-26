from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.auth_service import AuthService
from app.services.custom_plan_rule_service import CustomPlanRuleService
from app.schemas.custom_plan_rule import CustomPlanRuleCreate, CustomPlanRuleUpdate, CustomPlanRuleResponse
from app.constants.error_types import ERROR_ADMIN_ACCESS_REQUIRED

router = APIRouter(prefix="/custom-plan-rules", tags=["Custom Plan Rule Management"])
security = HTTPBearer()

@router.post("", response_model=CustomPlanRuleResponse, summary="Create custom plan rule")
async def create_custom_plan_rule(
    rule_data: CustomPlanRuleCreate,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Create a new custom plan rule for abuse prevention.
    
    Only admin users can create custom plan rules.
    
    Args:
        rule_data: Custom plan rule creation data
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Created rule data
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
                    "message": "Admin access required to create custom plan rules",
                    "status_code": 403,
                    "error_id": "CUSTOM_RULE_CREATE_001"
                }
            }
        )
    
    rule_service = CustomPlanRuleService(db)
    result = rule_service.create_custom_plan_rule(rule_data)
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 500),
            detail=error.get("message", "Failed to create custom plan rule")
        )
    
    return result["data"]

@router.get("/{rule_uuid}", response_model=CustomPlanRuleResponse, summary="Get a specific custom plan rule")
async def get_custom_plan_rule(
    rule_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get a specific custom plan rule by UUID.
    
    Only admin users can view custom plan rules.
    
    Args:
        rule_uuid: Encoded UUID of the rule
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Custom plan rule data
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
                    "message": "Admin access required to view custom plan rules",
                    "status_code": 403,
                    "error_id": "CUSTOM_RULE_GET_001"
                }
            }
        )
    
    rule_service = CustomPlanRuleService(db)
    result = rule_service.get_custom_plan_rule_by_uuid(rule_uuid)
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 404),
            detail=error.get("message", "Custom plan rule not found")
        )
    
    return result["data"]

@router.get("/check/price", summary="Check custom plan rule by price")
async def check_custom_plan_rule(
    price: float = Query(..., ge=0, description="Price to check against rules"),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Check custom plan rule that matches the given price range.
    
    Only admin users can check custom plan rules.
    
    Args:
        price: Price to check against rule ranges
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Matching rule data if found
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
                    "message": "Admin access required to check custom plan rules",
                    "status_code": 403,
                    "error_id": "CUSTOM_RULE_CHECK_001"
                }
            }
        )
    
    rule_service = CustomPlanRuleService(db)
    result = rule_service.get_custom_plan_rule_by_price(price)
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 404),
            detail=error.get("message", "No matching rule found")
        )
    
    return result["data"]

@router.put("/{rule_uuid}", response_model=CustomPlanRuleResponse, summary="Update custom plan rule")
async def update_custom_plan_rule(
    rule_uuid: str,
    rule_data: CustomPlanRuleUpdate,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Update an existing custom plan rule.
    
    Only admin users can update custom plan rules.
    
    Args:
        rule_uuid: Encoded UUID of the rule
        rule_data: Custom plan rule update data
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Updated rule data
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
                    "message": "Admin access required to update custom plan rules",
                    "status_code": 403,
                    "error_id": "CUSTOM_RULE_UPDATE_001"
                }
            }
        )
    
    rule_service = CustomPlanRuleService(db)
    result = rule_service.update_custom_plan_rule(rule_uuid, rule_data)
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 404),
            detail=error.get("message", "Failed to update custom plan rule")
        )
    
    return result["data"]

@router.delete("/{rule_uuid}", summary="Delete custom plan rule")
async def delete_custom_plan_rule(
    rule_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Delete a custom plan rule.
    
    Only admin users can delete custom plan rules.
    
    Args:
        rule_uuid: Encoded UUID of the rule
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
                    "message": "Admin access required to delete custom plan rules",
                    "status_code": 403,
                    "error_id": "CUSTOM_RULE_DELETE_001"
                }
            }
        )
    
    rule_service = CustomPlanRuleService(db)
    result = rule_service.delete_custom_plan_rule(rule_uuid)
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 404),
            detail=error.get("message", "Failed to delete custom plan rule")
        )
    
    return {"message": result["message"]} 