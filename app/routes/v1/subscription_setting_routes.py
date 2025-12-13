from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.auth_service import AuthService
from app.services.subscription_setting_service import SubscriptionSettingService
from app.schemas.subscription_setting import (
    SubscriptionSettingCreate, SubscriptionSettingUpdate, SubscriptionSettingListResponse
)
from app.constants.error_types import (
    ERROR_ADMIN_ACCESS_REQUIRED,
    ERROR_UNAUTHORIZED
)
from app.utils.response_handler import (
    handle_service_response,
    create_success_response,
    raise_http_exception,
    create_error_response
)

router = APIRouter(prefix="/subscription-settings", tags=["Subscription Setting Management"])
security = HTTPBearer()


@router.get("", response_model=SubscriptionSettingListResponse)
async def get_all_subscription_settings(
    page: int = Query(1, ge=1, description="Page number (1-based)"),
    limit: int = Query(20, ge=1, le=100, description="Number of records per page"),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get all subscription settings with pagination.
    
    Only admin users can access this endpoint.
    
    Args:
        page: Page number (1-based)
        limit: Number of records per page (1-100)
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Paginated subscription settings data
    """
    auth_service = AuthService(db)
    user_info = auth_service.require_admin_access(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_ADMIN_ACCESS_REQUIRED,
            custom_message="Admin access required to view subscription settings",
            error_id="SUBSCRIPTION_SETTING_GET_001"
        )
    
    subscription_setting_service = SubscriptionSettingService(db)
    result = subscription_setting_service.get_all_settings(page=page, limit=limit)
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 500),
            detail=error
        )
    
    return SubscriptionSettingListResponse(**result)


@router.post("", response_model=dict)
async def create_subscription_setting(
    setting_data: SubscriptionSettingCreate,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Create a new subscription setting.
    
    Only admin users can access this endpoint.
    
    Args:
        setting_data: Subscription setting creation data
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Created subscription setting data
    """
    auth_service = AuthService(db)
    user_info = auth_service.require_admin_access(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_ADMIN_ACCESS_REQUIRED,
            custom_message="Admin access required to create subscription settings",
            error_id="SUBSCRIPTION_SETTING_CREATE_001"
        )
    
    subscription_setting_service = SubscriptionSettingService(db)
    result = subscription_setting_service.create_setting(setting_data)
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 500),
            detail=error
        )
    
    return create_success_response(result["data"])


@router.put("/{setting_uuid}", response_model=dict)
async def update_subscription_setting(
    setting_uuid: str,
    update_data: SubscriptionSettingUpdate,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Update an existing subscription setting.
    
    Only admin users can access this endpoint.
    
    Args:
        setting_uuid: Encoded UUID of the subscription setting
        update_data: Subscription setting update data
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Updated subscription setting data
    """
    auth_service = AuthService(db)
    user_info = auth_service.require_admin_access(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_ADMIN_ACCESS_REQUIRED,
            custom_message="Admin access required to update subscription settings",
            error_id="SUBSCRIPTION_SETTING_UPDATE_001"
        )
    
    subscription_setting_service = SubscriptionSettingService(db)
    result = subscription_setting_service.update_setting(setting_uuid, update_data)
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 500),
            detail=error
        )
    
    return create_success_response(result["data"])


@router.delete("/{setting_uuid}", response_model=dict)
async def delete_subscription_setting(
    setting_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Soft delete a subscription setting.
    
    Only admin users can access this endpoint.
    
    Args:
        setting_uuid: Encoded UUID of the subscription setting
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Success message
    """
    auth_service = AuthService(db)
    user_info = auth_service.require_admin_access(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_ADMIN_ACCESS_REQUIRED,
            custom_message="Admin access required to delete subscription settings",
            error_id="SUBSCRIPTION_SETTING_DELETE_001"
        )
    
    subscription_setting_service = SubscriptionSettingService(db)
    result = subscription_setting_service.soft_delete_setting(setting_uuid)
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 500),
            detail=error
        )
    
    return create_success_response({"message": result["message"]})

