from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.auth_service import AuthService
from app.services.user_usage_service import UserUsageService
from app.services.user_credits_service import UserCreditsService
from app.schemas.user_usage import UserUsageCreate, UserUsageUpdate, UserUsageResponse
from app.utils.response_handler import create_success_response
from app.constants.error_types import (
    ERROR_ADMIN_ACCESS_REQUIRED,
    ERROR_UNAUTHORIZED,
    ERROR_DATA_ACCESS_DENIED
)
from jinja2 import Environment, FileSystemLoader
from datetime import datetime
import os

router = APIRouter()
security = HTTPBearer()

@router.post("", response_model=UserUsageResponse, summary="Create user usage record")
async def create_user_usage(
    usage_data: UserUsageCreate,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Create a new user usage record.
    
    Accessible by both admin and normal users.
    
    Args:
        usage_data: User usage creation data
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Created usage data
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
                    "message": "Authentication required to create user usage records",
                    "status_code": 403,
                    "error_id": "USER_USAGE_CREATE_001"
                }
            }
        )
    
    usage_service = UserUsageService(db)
    result = usage_service.create_user_usage(usage_data)
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 500),
            detail=error.get("message", "Failed to create user usage")
        )
    
    return result["data"]

@router.get("/credits-and-subscription", summary="Get user credits and subscription info")
async def get_user_credits_and_subscription(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get user credits and subscription information.
    
    Returns:
        - User available credits
        - User used credits
        - User current plan name
        - User next billing date
        - User active subscription plan details
    
    Accessible by both admin and normal users. Normal users can only access their own information.
    
    Args:
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Dict containing user credits and subscription information
    """
    auth_service = AuthService(db)
    user_info = auth_service.require_user_access(credentials.credentials)
    print("------user_info------", user_info)
    if not user_info:
        raise HTTPException(
            status_code=403,
            detail={
                "success": False,
                "error": {
                    "type": ERROR_UNAUTHORIZED,
                    "message": "Authentication required to access user credits and subscription info",
                    "status_code": 403,
                    "error_id": "USER_CREDITS_GET_001"
                }
            }
        )
    
    credits_service = UserCreditsService(db)
    result = credits_service.get_user_credits_and_subscription_info(user_info["id"])
    
    if not result.get("success"):
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 500),
            detail=error.get("message", "Failed to retrieve user credits and subscription info")
        )
    
    return create_success_response(result["data"])

@router.get("/{usage_uuid}", response_model=UserUsageResponse, summary="Get a specific user usage record")
async def get_user_usage(
    usage_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get a specific user usage record by UUID.
    
    Accessible by both admin and normal users. Normal users can only access their own usage records.
    
    Args:
        usage_uuid: Encoded UUID of the usage record
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        User usage data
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
                    "message": "Authentication required to access user usage records",
                    "status_code": 403,
                    "error_id": "USER_USAGE_GET_001"
                }
            }
        )
    
    usage_service = UserUsageService(db)
    
    # Check if user is admin or if they're accessing their own usage record
    is_admin = "admin" in user_info.get("roles", [])
    
    if is_admin:
        # Admin can access any usage record
        result = usage_service.get_user_usage_by_uuid(usage_uuid)
    else:
        # Normal user can only access their own usage record
        result = usage_service.get_user_usage_by_uuid_for_user(usage_uuid, user_info["id"])
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 404),
            detail=error.get("message", "User usage not found")
        )
    
    return result["data"]

@router.get("/user/{user_id}/plan/{plan_id}/current", response_model=UserUsageResponse, summary="Get user current usage")
async def get_user_current_usage(
    user_id: int,
    plan_id: int,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get current usage for a user and plan.
    
    Accessible by both admin and normal users. Normal users can only access their own usage records.
    
    Args:
        user_id: User ID
        plan_id: Plan ID
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        User usage data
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
                    "message": "Authentication required to access user usage records",
                    "status_code": 403,
                    "error_id": "USER_USAGE_GET_002"
                }
            }
        )
    
    # Check if user is admin or if they're accessing their own usage record
    is_admin = "admin" in user_info.get("roles", [])
    
    if not is_admin and user_info["id"] != user_id:
        raise HTTPException(
            status_code=403,
            detail={
                "success": False,
                "error": {
                    "type": ERROR_DATA_ACCESS_DENIED,
                    "message": "Access denied: You can only access your own usage records",
                    "status_code": 403,
                    "error_id": "USER_USAGE_GET_003"
                }
            }
        )
    
    usage_service = UserUsageService(db)
    result = usage_service.get_user_current_usage(user_id, plan_id)
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 404),
            detail=error.get("message", "User usage not found")
        )
    
    return result["data"]

@router.put("/{usage_uuid}", response_model=UserUsageResponse, summary="Update user usage record")
async def update_user_usage(
    usage_uuid: str,
    usage_data: UserUsageUpdate,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Update an existing user usage record.
    
    Accessible by both admin and normal users. Normal users can only update their own usage records.
    
    Args:
        usage_uuid: Encoded UUID of the usage record
        usage_data: User usage update data
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Updated usage data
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
                    "message": "Authentication required to update user usage records",
                    "status_code": 403,
                    "error_id": "USER_USAGE_UPDATE_001"
                }
            }
        )
    
    usage_service = UserUsageService(db)
    
    # Check if user is admin or if they're updating their own usage record
    is_admin = "admin" in user_info.get("roles", [])
    
    if is_admin:
        # Admin can update any usage record
        result = usage_service.update_user_usage(usage_uuid, usage_data)
    else:
        # Normal user can only update their own usage record
        result = usage_service.update_user_usage_for_user(usage_uuid, usage_data, user_info["id"])
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 404),
            detail=error.get("message", "Failed to update user usage")
        )
    
    return result["data"]

@router.post("/{usage_uuid}/increment", response_model=UserUsageResponse, summary="Increment user usage")
async def increment_user_usage(
    usage_uuid: str,
    sm_increment: int = Query(0, ge=0, description="Standard messages increment"),
    upm_increment: int = Query(0, ge=0, description="UPM messages increment"),
    images_increment: int = Query(0, ge=0, description="Images increment"),
    audio_increment: int = Query(0, ge=0, description="Audio minutes increment"),
    docs_increment: int = Query(0, ge=0, description="Document pages increment"),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Increment usage counters for a user usage record.
    
    Accessible by both admin and normal users. Normal users can only increment their own usage records.
    
    Args:
        usage_uuid: Encoded UUID of the usage record
        sm_increment: Standard messages increment
        upm_increment: UPM messages increment
        images_increment: Images increment
        audio_increment: Audio minutes increment
        docs_increment: Document pages increment
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Updated usage data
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
                    "message": "Authentication required to increment user usage records",
                    "status_code": 403,
                    "error_id": "USER_USAGE_INCREMENT_001"
                }
            }
        )
    
    usage_service = UserUsageService(db)
    
    # Check if user is admin or if they're incrementing their own usage record
    is_admin = "admin" in user_info.get("roles", [])
    
    if is_admin:
        # Admin can increment any usage record
        result = usage_service.increment_user_usage(
            usage_uuid, sm_increment, upm_increment, images_increment, audio_increment, docs_increment
        )
    else:
        # Normal user can only increment their own usage record
        result = usage_service.increment_user_usage_for_user(
            usage_uuid, user_info["id"], sm_increment, upm_increment, images_increment, audio_increment, docs_increment
        )
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 404),
            detail=error.get("message", "Failed to increment user usage")
        )
    
    return result["data"]

@router.delete("/{usage_uuid}", summary="Delete user usage record")
async def delete_user_usage(
    usage_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Delete a user usage record.
    
    Accessible by both admin and normal users. Normal users can only delete their own usage records.
    
    Args:
        usage_uuid: Encoded UUID of the usage record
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
                    "message": "Authentication required to delete user usage records",
                    "status_code": 403,
                    "error_id": "USER_USAGE_DELETE_001"
                }
            }
        )
    
    usage_service = UserUsageService(db)
    
    # Check if user is admin or if they're deleting their own usage record
    is_admin = "admin" in user_info.get("roles", [])
    
    if is_admin:
        # Admin can delete any usage record
        result = usage_service.delete_user_usage(usage_uuid)
    else:
        # Normal user can only delete their own usage record
        result = usage_service.delete_user_usage_for_user(usage_uuid, user_info["id"])
    
    if not result["success"]:
        error = result.get("error", {})
        raise HTTPException(
            status_code=error.get("status_code", 404),
            detail=error.get("message", "Failed to delete user usage")
        )
    
    return {"message": result["message"]}
