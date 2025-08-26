from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.auth_service import AuthService
from app.services.user_subscription_service import UserSubscriptionService
from app.schemas.user_subscription import UserSubscriptionCreate, UserSubscriptionUpdate, UserSubscriptionResponse
from app.constants.error_types import (
    ERROR_ADMIN_ACCESS_REQUIRED,
    ERROR_UNAUTHORIZED,
    ERROR_DATA_ACCESS_DENIED
)

router = APIRouter(prefix="/user-subscriptions", tags=["User Subscription Management"])
security = HTTPBearer()

@router.post("", response_model=UserSubscriptionResponse, summary="Create user subscription")
async def create_user_subscription(
    subscription_data: UserSubscriptionCreate,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Create a new user subscription.
    
    Accessible by both admin and normal users.
    
    Args:
        subscription_data: User subscription creation data
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Created subscription data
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
                    "message": "Authentication required to create user subscriptions",
                    "status_code": 403,
                    "error_id": "USER_SUB_CREATE_001"
                }
            }
        )
    
    subscription_service = UserSubscriptionService(db)
    result = subscription_service.create_user_subscription(subscription_data)
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 500),
            detail=error.get("message", "Failed to create user subscription")
        )
    
    return result["data"]

@router.get("/{subscription_uuid}", response_model=UserSubscriptionResponse, summary="Get a specific user subscription")
async def get_user_subscription(
    subscription_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get a specific user subscription by UUID.
    
    Accessible by both admin and normal users. Normal users can only access their own subscriptions.
    
    Args:
        subscription_uuid: Encoded UUID of the subscription
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        User subscription data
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
                    "message": "Authentication required to access user subscriptions",
                    "status_code": 403,
                    "error_id": "USER_SUB_GET_001"
                }
            }
        )
    
    subscription_service = UserSubscriptionService(db)
    
    # Check if user is admin or if they're accessing their own subscription
    is_admin = "admin" in user_info.get("roles", [])
    
    if is_admin:
        # Admin can access any subscription
        result = subscription_service.get_user_subscription_by_uuid(subscription_uuid)
    else:
        # Normal user can only access their own subscription
        result = subscription_service.get_user_subscription_by_uuid_for_user(
            subscription_uuid, user_info["id"]
        )
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 404),
            detail=error.get("message", "User subscription not found")
        )
    
    return result["data"]

@router.get("/user/{user_id}/active", response_model=UserSubscriptionResponse, summary="Get user active subscription")
async def get_user_active_subscription(
    user_id: int,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get active subscription for a user.
    
    Accessible by both admin and normal users. Normal users can only access their own subscriptions.
    
    Args:
        user_id: User ID
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        User subscription data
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
                    "message": "Authentication required to access user subscriptions",
                    "status_code": 403,
                    "error_id": "USER_SUB_GET_002"
                }
            }
        )
    
    # Check if user is admin or if they're accessing their own subscription
    is_admin = "admin" in user_info.get("roles", [])
    
    if not is_admin and user_info["id"] != user_id:
        raise HTTPException(
            status_code=403,
            detail={
                "success": False,
                "error": {
                    "type": ERROR_DATA_ACCESS_DENIED,
                    "message": "Access denied: You can only access your own subscriptions",
                    "status_code": 403,
                    "error_id": "USER_SUB_GET_003"
                }
            }
        )
    
    subscription_service = UserSubscriptionService(db)
    result = subscription_service.get_user_active_subscription(user_id)
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 404),
            detail=error.get("message", "User subscription not found")
        )
    
    return result["data"]

@router.put("/{subscription_uuid}", response_model=UserSubscriptionResponse, summary="Update user subscription")
async def update_user_subscription(
    subscription_uuid: str,
    subscription_data: UserSubscriptionUpdate,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Update an existing user subscription.
    
    Accessible by both admin and normal users. Normal users can only update their own subscriptions.
    
    Args:
        subscription_uuid: Encoded UUID of the subscription
        subscription_data: User subscription update data
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Updated subscription data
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
                    "message": "Authentication required to update user subscriptions",
                    "status_code": 403,
                    "error_id": "USER_SUB_UPDATE_001"
                }
            }
        )
    
    subscription_service = UserSubscriptionService(db)
    
    # Check if user is admin or if they're updating their own subscription
    is_admin = "admin" in user_info.get("roles", [])
    
    if is_admin:
        # Admin can update any subscription
        result = subscription_service.update_user_subscription(subscription_uuid, subscription_data)
    else:
        # Normal user can only update their own subscription
        result = subscription_service.update_user_subscription_for_user(
            subscription_uuid, subscription_data, user_info["id"]
        )
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 404),
            detail=error.get("message", "Failed to update user subscription")
        )
    
    return result["data"]

@router.delete("/{subscription_uuid}", summary="Delete user subscription")
async def delete_user_subscription(
    subscription_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Delete a user subscription.
    
    Accessible by both admin and normal users. Normal users can only delete their own subscriptions.
    
    Args:
        subscription_uuid: Encoded UUID of the subscription
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Success message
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
                    "message": "Authentication required to delete user subscriptions",
                    "status_code": 403,
                    "error_id": "USER_SUB_DELETE_001"
                }
            }
        )
    
    subscription_service = UserSubscriptionService(db)
    
    # Check if user is admin or if they're deleting their own subscription
    is_admin = "admin" in user_info.get("roles", [])
    
    if is_admin:
        # Admin can delete any subscription
        result = subscription_service.delete_user_subscription(subscription_uuid)
    else:
        # Normal user can only delete their own subscription
        result = subscription_service.delete_user_subscription_for_user(
            subscription_uuid, user_info["id"]
        )
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 404),
            detail=error.get("message", "Failed to delete user subscription")
        )
    
    return {"message": result["message"]}

@router.post("/{subscription_uuid}/deactivate", summary="Deactivate user subscription")
async def deactivate_user_subscription(
    subscription_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Deactivate a user subscription.
    
    Accessible by both admin and normal users. Normal users can only deactivate their own subscriptions.
    
    Args:
        subscription_uuid: Encoded UUID of the subscription
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Success message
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
                    "message": "Authentication required to deactivate user subscriptions",
                    "status_code": 403,
                    "error_id": "USER_SUB_DEACTIVATE_001"
                }
            }
        )
    
    subscription_service = UserSubscriptionService(db)
    
    # Check if user is admin or if they're deactivating their own subscription
    is_admin = "admin" in user_info.get("roles", [])
    
    if is_admin:
        # Admin can deactivate any subscription
        result = subscription_service.deactivate_user_subscription(subscription_uuid)
    else:
        # Normal user can only deactivate their own subscription
        result = subscription_service.deactivate_user_subscription_for_user(
            subscription_uuid, user_info["id"]
        )
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 404),
            detail=error.get("message", "Failed to deactivate user subscription")
        )
    
    return {"message": result["message"]} 