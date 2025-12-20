from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.auth_service import AuthService
from app.services.user_service import UserService
from app.schemas.user import UserResponse, UserUpdate
from app.schemas.response import SuccessResponse
from app.utils.response_handler import raise_http_exception, handle_service_response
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
async def update_user_profile(
    update_data: UserUpdate,
    credentials: HTTPAuthorizationCredentials = Depends(security), 
    db: Session = Depends(get_db)
):
    """
    Update user profile information.
    
    Updates user profile with provided fields. All fields are optional.
    Only provided fields will be updated.
    
    Args:
        update_data: User update data with optional fields (first_name, last_name, password, profile_picture)
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        SuccessResponse[UserResponse]: Updated user profile information
    """
    user_service = UserService(db)
    result = user_service.update_user_profile(
        access_token=credentials.credentials,
        update_data=update_data
    )
    
    if isinstance(result, dict) and "success" in result and not result["success"]:
        error_type = result.get("error_type", "ERROR_INTERNAL_SERVER_ERROR")
        custom_message = result.get("error_message")
        additional_data = result.get("details")
        error_id = result.get("error_id")
        
        raise_http_exception(
            error_type=error_type,
            custom_message=custom_message,
            additional_data=additional_data,
            error_id=error_id
        )
    
    return result
