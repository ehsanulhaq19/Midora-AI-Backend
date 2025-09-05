"""
Bot User Service
Handles business logic for bot user operations
"""

from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from app.repositories.user_repository import UserRepository
from app.models.user import USER_TYPE_BOT
from app.utils.response_handler import create_legacy_error_response as create_error_response
from app.constants.error_types import (
    ERROR_BOT_USER_CREATION_FAILED,
    ERROR_BOT_USER_NOT_FOUND
)

class BotUserService:
    """
    Service for managing bot user operations.
    
    This service handles all business logic related to bot users including
    creation and retrieval of bot users.
    """
    
    def __init__(self, db: Session):
        """
        Initialize the bot user service with database session.
        
        Args:
            db: Database session
        """
        self.db = db
        self.user_repository = UserRepository(db)

    def create_bot_user_if_not_exists(self) -> Dict[str, Any]:
        """
        Create a bot user if it doesn't exist in the database.
        
        Returns:
            Dict containing bot user data or error response
        """
        try:
            # Check if bot user already exists
            bot_user = self.user_repository.get_user_by_email("bot@midora.ai")
            
            if bot_user:
                return {
                    "success": True,
                    "data": bot_user.to_dict(),
                    "message": "Bot user already exists"
                }
            
            # Create bot user
            bot_user_data = {
                "email": "bot@midora.ai",
                "username": "midora_bot",
                "first_name": "Midora",
                "last_name": "Bot",
                "hashed_password": self.user_repository.get_password_hash("bot_password_123"),
                "is_active": True,
                "is_verified": True,
                "user_type": USER_TYPE_BOT
            }
            
            bot_user = self.user_repository.create_user_with_data(bot_user_data)
            self.db.commit()
            
            return {
                "success": True,
                "data": bot_user.to_dict(),
                "message": "Bot user created successfully"
            }
            
        except Exception as e:
            self.db.rollback()
            return create_error_response(
                ERROR_BOT_USER_CREATION_FAILED,
                error_id="BOT_CREATE_001"
            )

    def get_bot_user(self) -> Optional[Dict[str, Any]]:
        """
        Get the bot user from the database.
        
        Returns:
            Dict containing bot user data or None if not found
        """
        try:
            bot_user = self.user_repository.get_user_by_email("bot@midora.ai")
            
            if not bot_user:
                return None
            
            return bot_user.to_dict()
            
        except Exception:
            return None 