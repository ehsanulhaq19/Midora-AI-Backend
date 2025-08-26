from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.auth_service import AuthService
from app.services.custom_plan_pricing_service import CustomPlanPricingService
from app.schemas.custom_plan_pricing import CustomPlanPricingCreate, CustomPlanPricingUpdate, CustomPlanPricingResponse
from app.constants.error_types import ERROR_ADMIN_ACCESS_REQUIRED

router = APIRouter(prefix="/custom-plan-pricing", tags=["Custom Plan Pricing Management"])
security = HTTPBearer()

@router.post("", response_model=CustomPlanPricingResponse, summary="Create custom plan pricing")
async def create_custom_plan_pricing(
    pricing_data: CustomPlanPricingCreate,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Create custom plan pricing configuration.
    
    Only admin users can create custom plan pricing.
    
    Args:
        pricing_data: Custom plan pricing creation data
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Created pricing data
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
                    "message": "Admin access required to create custom plan pricing",
                    "status_code": 403,
                    "error_id": "CUSTOM_PRICING_CREATE_001"
                }
            }
        )
    
    pricing_service = CustomPlanPricingService(db)
    result = pricing_service.create_custom_plan_pricing(pricing_data)
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 500),
            detail=error.get("message", "Failed to create custom plan pricing")
        )
    
    return result["data"]

@router.get("", response_model=CustomPlanPricingResponse, summary="Get latest custom plan pricing")
async def get_custom_plan_pricing(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get the latest custom plan pricing configuration.
    
    Only admin users can view custom plan pricing.
    
    Args:
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Custom plan pricing data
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
                    "message": "Admin access required to view custom plan pricing",
                    "status_code": 403,
                    "error_id": "CUSTOM_PRICING_GET_001"
                }
            }
        )
    
    pricing_service = CustomPlanPricingService(db)
    result = pricing_service.get_latest_custom_plan_pricing()
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 404),
            detail=error.get("message", "Custom plan pricing not found")
        )
    
    return result["data"]

@router.get("/{pricing_uuid}", response_model=CustomPlanPricingResponse, summary="Get a specific custom plan pricing")
async def get_custom_plan_pricing_by_uuid(
    pricing_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get a specific custom plan pricing by UUID.
    
    Only admin users can view custom plan pricing.
    
    Args:
        pricing_uuid: Encoded UUID of the pricing
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Custom plan pricing data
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
                    "message": "Admin access required to view custom plan pricing",
                    "status_code": 403,
                    "error_id": "CUSTOM_PRICING_GET_002"
                }
            }
        )
    
    pricing_service = CustomPlanPricingService(db)
    result = pricing_service.get_custom_plan_pricing_by_uuid(pricing_uuid)
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 404),
            detail=error.get("message", "Custom plan pricing not found")
        )
    
    return result["data"]

@router.put("/{pricing_uuid}", response_model=CustomPlanPricingResponse, summary="Update custom plan pricing")
async def update_custom_plan_pricing(
    pricing_uuid: str,
    pricing_data: CustomPlanPricingUpdate,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Update existing custom plan pricing.
    
    Only admin users can update custom plan pricing.
    
    Args:
        pricing_uuid: Encoded UUID of the pricing
        pricing_data: Custom plan pricing update data
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Updated pricing data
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
                    "message": "Admin access required to update custom plan pricing",
                    "status_code": 403,
                    "error_id": "CUSTOM_PRICING_UPDATE_001"
                }
            }
        )
    
    pricing_service = CustomPlanPricingService(db)
    result = pricing_service.update_custom_plan_pricing(pricing_uuid, pricing_data)
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 404),
            detail=error.get("message", "Failed to update custom plan pricing")
        )
    
    return result["data"]

@router.delete("/{pricing_uuid}", summary="Delete custom plan pricing")
async def delete_custom_plan_pricing(
    pricing_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Delete custom plan pricing.
    
    Only admin users can delete custom plan pricing.
    
    Args:
        pricing_uuid: Encoded UUID of the pricing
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
                    "message": "Admin access required to delete custom plan pricing",
                    "status_code": 403,
                    "error_id": "CUSTOM_PRICING_DELETE_001"
                }
            }
        )
    
    pricing_service = CustomPlanPricingService(db)
    result = pricing_service.delete_custom_plan_pricing(pricing_uuid)
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 404),
            detail=error.get("message", "Failed to delete custom plan pricing")
        )
    
    return {"message": result["message"]} 