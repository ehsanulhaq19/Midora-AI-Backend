from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from app.repositories.user_repository import UserRepository
from app.services.auth_service import AuthService
from app.schemas.sso_onboarding import SSOOnboardingRequest
from app.utils.response_handler import create_error_response, create_success_response
from app.constants.error_types import (
    ERROR_INVALID_INPUT,
    ERROR_USER_NOT_FOUND,
    ERROR_INTERNAL_SERVER_ERROR
)

class SSOOnboardingService:
    """
    SSO onboarding service for handling user profile completion after SSO authentication.
    
    This service manages updating user profile information and marking users as onboarded.
    """
    
    def __init__(self, db: Session):
        """
        Initialize SSOOnboardingService with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.user_repository = UserRepository(db)
        self.auth_service = AuthService(db)

    def onboard_sso_user(self, token: str, onboarding_data: SSOOnboardingRequest) -> Dict[str, Any]:
        """
        Complete SSO user onboarding by updating profile information.
        
        Args:
            token: JWT access token
            onboarding_data: User onboarding data (full name and profession)
            
        Returns:
            Dict[str, Any]: Success response with onboarding status
        """
        try:
            # Get current user from token
            user_info = self.auth_service.get_current_user(token)
            if not user_info:
                return create_error_response(
                    error_type=ERROR_INVALID_INPUT,
                    custom_message="Invalid or expired token",
                    error_id="SSO_ONBOARD_001"
                )
            
            # Get user from database
            user = self.user_repository.get_user_by_id(user_info["id"])
            if not user:
                return create_error_response(
                    error_type=ERROR_USER_NOT_FOUND,
                    error_id="SSO_ONBOARD_002"
                )
            
            # Parse full name into first and last name
            full_name_parts = onboarding_data.full_name.strip().split(' ', 1)
            first_name = full_name_parts[0] if full_name_parts else ""
            last_name = full_name_parts[1] if len(full_name_parts) > 1 else ""
            
            # Update user profile
            update_data = {
                'first_name': first_name,
                'last_name': last_name,
                'is_onboarded': True
            }
            
            # Update meta_data with profession
            current_meta_data = user.meta_data or {}
            current_meta_data['profession'] = onboarding_data.profession
            update_data['meta_data'] = current_meta_data
            
            # Update user in database
            updated_user = self.user_repository.update_user(user.id, update_data)
            if not updated_user:
                return create_error_response(
                    error_type=ERROR_INTERNAL_SERVER_ERROR,
                    custom_message="Failed to update user profile",
                    error_id="SSO_ONBOARD_003"
                )
            
            return create_success_response({
                "message": "User onboarding completed successfully",
                "is_onboarded": True
            })
            
        except Exception as e:
            return create_error_response(
                error_type=ERROR_INTERNAL_SERVER_ERROR,
                custom_message=f"SSO onboarding failed: {str(e)}",
                error_id="SSO_ONBOARD_004"
            )
