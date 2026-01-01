from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserUpdate
from app.services.auth_service import AuthService
from app.services.uuid_service import uuid_service
from app.utils.response_handler import create_error_response, create_success_response
from app.constants.error_types import (
    ERROR_USER_NOT_FOUND,
    ERROR_INVALID_TOKEN,
    ERROR_PASSWORD_TOO_WEAK,
    ERROR_INTERNAL_SERVER_ERROR,
    ERROR_INVALID_INPUT
)
from app.constants.user import is_valid_language, ALLOWED_LANGUAGE_NAMES

class UserService:
    """
    User service for handling user-related business logic.
    
    This service handles user profile updates and other user operations.
    """
    
    def __init__(self, db: Session):
        """
        Initialize UserService with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.user_repository = UserRepository(db)
        self.auth_service = AuthService(db)

    def update_user_profile(self, access_token: str, update_data: UserUpdate) -> Dict[str, Any]:
        """
        Update user profile information.
        
        Args:
            access_token: User's access token for authentication
            update_data: User update data with optional fields
            
        Returns:
            dict: Success response with updated user data or error response
        """
        user_info = self.auth_service.get_current_user(access_token)
        if not user_info:
            return create_error_response(
                error_type=ERROR_INVALID_TOKEN,
                custom_message="Invalid or expired token",
                error_id="PROFILE_UPDATE_001"
            )
        
        user_id = user_info["id"]
        user = self.user_repository.get_user_by_id(user_id)
        if not user:
            return create_error_response(
                error_type=ERROR_USER_NOT_FOUND,
                custom_message="User not found",
                error_id="PROFILE_UPDATE_002"
            )
        
        if update_data.password:
            password_validation = self.auth_service.validate_password(update_data.password)
            if password_validation is not True:
                return password_validation
        
        if update_data.language is not None:
            if not is_valid_language(update_data.language):
                return create_error_response(
                    error_type=ERROR_INVALID_INPUT,
                    custom_message=f"Invalid language. Supported languages are: {', '.join(ALLOWED_LANGUAGE_NAMES)}",
                    error_id="PROFILE_UPDATE_004"
                )
        
        updated_user = self.user_repository.update_user_profile(
            user_id=user_id,
            first_name=update_data.first_name,
            last_name=update_data.last_name,
            password=update_data.password,
            profile_picture=update_data.profile_picture,
            language=update_data.language
        )
        
        if not updated_user:
            return create_error_response(
                error_type=ERROR_INTERNAL_SERVER_ERROR,
                custom_message="Failed to update user profile",
                error_id="PROFILE_UPDATE_003"
            )
        
        user_dict = updated_user.to_dict()
        return create_success_response({
            "uuid": user_dict["encoded_uuid"],
            "email": updated_user.email,
            "username": updated_user.username,
            "first_name": updated_user.first_name,
            "last_name": updated_user.last_name,
            "is_active": updated_user.is_active,
            "is_verified": updated_user.is_verified,
            "is_onboarded": updated_user.is_onboarded,
            "profile_picture": updated_user.profile_picture,
            "language": updated_user.language,
            "created_at": user_dict["created_at"],
            "updated_at": user_dict["updated_at"]
        })

