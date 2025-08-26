from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.auth_service import AuthService
from app.services.subscription_business_service import SubscriptionBusinessService
from app.constants.error_types import ERROR_ADMIN_ACCESS_REQUIRED

router = APIRouter(prefix="/subscription-business", tags=["Subscription Business Logic"])
security = HTTPBearer()

@router.post("/usage/check-limits", summary="Check usage limits")
async def check_usage_limits(
    user_id: int = Query(..., description="User ID"),
    plan_id: int = Query(..., description="Plan ID"),
    sm_usage: int = Query(0, ge=0, description="Standard messages usage to check"),
    upm_usage: int = Query(0, ge=0, description="UPM messages usage to check"),
    images_usage: int = Query(0, ge=0, description="Images usage to check"),
    audio_usage: int = Query(0, ge=0, description="Audio minutes usage to check"),
    docs_usage: int = Query(0, ge=0, description="Document pages usage to check"),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Check if user has sufficient allowance for the requested usage.
    
    Only admin users can check usage limits.
    
    Args:
        user_id: User ID
        plan_id: Plan ID
        sm_usage: Standard messages usage to check
        upm_usage: UPM messages usage to check
        images_usage: Images usage to check
        audio_usage: Audio minutes usage to check
        docs_usage: Document pages usage to check
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Usage limits check result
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
                    "message": "Admin access required to check usage limits",
                    "status_code": 403,
                    "error_id": "SUBSCRIPTION_BUSINESS_CHECK_001"
                }
            }
        )
    
    business_service = SubscriptionBusinessService(db)
    result = business_service.check_usage_limits(
        user_id, plan_id, sm_usage, upm_usage, images_usage, audio_usage, docs_usage
    )
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 402),
            detail=error.get("message", "Insufficient allowance")
        )
    
    return result["data"]

@router.post("/custom-plan/calculate-cost", summary="Calculate custom plan cost")
async def calculate_custom_plan_cost(
    sm_count: int = Query(0, ge=0, description="Number of standard messages"),
    upm_count: int = Query(0, ge=0, description="Number of UPM messages"),
    images_count: int = Query(0, ge=0, description="Number of images"),
    audio_minutes: int = Query(0, ge=0, description="Number of audio minutes"),
    doc_pages: int = Query(0, ge=0, description="Number of document pages"),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Calculate cost for custom plan usage.
    
    Only admin users can calculate custom plan costs.
    
    Args:
        sm_count: Number of standard messages
        upm_count: Number of UPM messages
        images_count: Number of images
        audio_minutes: Number of audio minutes
        doc_pages: Number of document pages
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Cost calculation result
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
                    "message": "Admin access required to calculate custom plan costs",
                    "status_code": 403,
                    "error_id": "SUBSCRIPTION_BUSINESS_CALCULATE_001"
                }
            }
        )
    
    business_service = SubscriptionBusinessService(db)
    result = business_service.calculate_custom_plan_cost(
        sm_count, upm_count, images_count, audio_minutes, doc_pages
    )
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 500),
            detail=error.get("message", "Failed to calculate cost")
        )
    
    return result["data"] 