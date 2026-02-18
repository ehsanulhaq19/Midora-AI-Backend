from sqlalchemy.orm import Session
from app.repositories.marketing_email_repository import MarketingEmailRepository
from app.schemas.marketing_email import MarketingEmailCreate, MarketingEmailResponse
from app.utils.response_handler import handle_validation_error, handle_database_error
from app.constants.error_types import (
    ERROR_MARKETING_EMAIL_ALREADY_EXISTS,
    ERROR_MARKETING_EMAIL_CREATION_FAILED
)
from typing import Dict, Any

class MarketingEmailService:
    """
    Service class for marketing email business logic.
    
    This service handles business logic for marketing email creation,
    including validation, error handling, and data transformation.
    """
    
    def __init__(self, db: Session):
        """
        Initialize MarketingEmailService with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.repository = MarketingEmailRepository(db)

    def create_marketing_email(self, marketing_email_data: MarketingEmailCreate) -> Dict[str, Any]:
        """
        Create a new marketing email record.
        
        Args:
            marketing_email_data: Marketing email creation data
            
        Returns:
            Dict[str, Any]: Success response with created marketing email data
        """
        try:
            # Check if email already exists
            existing_email = self.repository.get_marketing_email_by_email(marketing_email_data.email)
            if existing_email:
                return handle_validation_error(
                    ERROR_MARKETING_EMAIL_ALREADY_EXISTS,
                    f"Email {marketing_email_data.email} is already registered for marketing updates"
                )

            # Create marketing email
            marketing_email = self.repository.create_marketing_email(marketing_email_data)
            
            # Convert to response format
            marketing_email_dict = marketing_email.to_dict()
            response_data = MarketingEmailResponse(**marketing_email_dict)
            
            return {
                "success": True,
                "data": response_data.model_dump(),
                "message": "Marketing email saved successfully"
            }
            
        except Exception as e:
            return handle_database_error(
                ERROR_MARKETING_EMAIL_CREATION_FAILED,
                f"Failed to create marketing email: {str(e)}"
            )
