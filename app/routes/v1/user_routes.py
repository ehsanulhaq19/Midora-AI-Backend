from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.auth_service import AuthService
from app.schemas.user import UserResponse
from app.schemas.response import SuccessResponse
from app.utils.response_handler import raise_http_exception
from app.constants.error_types import (
    ERROR_INVALID_TOKEN, 
    ERROR_FEATURE_NOT_AVAILABLE
)

router = APIRouter()
security = HTTPBearer()

@router.get("/profile", response_model=SuccessResponse[UserResponse])
async def get_user_profile(credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    """
    Get user profile information.
    
    Returns user profile data with encoded UUID instead of user ID for security.
    
    Args:
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        SuccessResponse[UserResponse]: User profile information
    """
    auth_service = AuthService(db)
    user_info = auth_service.get_current_user(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="PROFILE_001"
        )
    
    return {
        "success": True,
        "data": user_info
    }

@router.put("/profile", response_model=SuccessResponse[UserResponse])
async def update_user_profile(credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    """
    Update user profile information.
    
    This endpoint is not yet implemented.
    
    Args:
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        SuccessResponse[UserResponse]: Updated user profile information
    """
    raise_http_exception(
        error_type=ERROR_FEATURE_NOT_AVAILABLE,
        custom_message="Profile update feature is not yet implemented",
        error_id="PROFILE_UPDATE_001"
    ) 