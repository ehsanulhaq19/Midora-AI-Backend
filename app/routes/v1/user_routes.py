from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.auth_service import AuthService
from app.schemas.user import UserResponse
from app.constants.error_types import (
    ERROR_INVALID_TOKEN, 
    ERROR_FEATURE_NOT_AVAILABLE
)

router = APIRouter()
security = HTTPBearer()

@router.get("/profile", response_model=UserResponse)
async def get_user_profile(credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    """
    Get user profile information.
    
    Returns user profile data with encoded UUID instead of user ID for security.
    
    Args:
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        UserResponse: User profile information
    """
    auth_service = AuthService(db)
    user_info = auth_service.get_current_user(credentials.credentials)
    
    if not user_info:
        raise HTTPException(
            status_code=401,
            detail={
                "success": False,
                "error": {
                    "type": ERROR_INVALID_TOKEN,
                    "message": "Invalid or expired token",
                    "status_code": 401,
                    "error_id": "PROFILE_001"
                }
            }
        )
    
    return user_info

@router.put("/profile", response_model=UserResponse)
async def update_user_profile(credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    """
    Update user profile information.
    
    This endpoint is not yet implemented.
    
    Args:
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        UserResponse: Updated user profile information
    """
    raise HTTPException(
        status_code=501,
        detail={
            "success": False,
            "error": {
                "type": ERROR_FEATURE_NOT_AVAILABLE,
                "message": "Profile update feature is not yet implemented",
                "status_code": 501,
                "error_id": "PROFILE_UPDATE_001"
            }
        }
    ) 