from sqlalchemy.orm import Session
from typing import Dict, Any
from app.repositories.subscription_repository import SubscriptionRepository
from app.schemas.subscription import SubscriptionCreate, SubscriptionUpdate, SubscriptionResponse
from app.utils.response_handler import create_error_response
from app.constants.error_types import (
    ERROR_SUBSCRIPTION_NOT_FOUND
)
from app.services.uuid_service import uuid_service


class SubscriptionService:
    """
    Service class for subscription management business logic.
    
    This service handles all subscription-related operations including creation,
    retrieval, updates, and deletion of subscriptions.
    """
    
    def __init__(self, db: Session):
        """
        Initialize SubscriptionService with database session and repository.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.subscription_repo = SubscriptionRepository(db)

    def get_subscription_by_uuid(self, encoded_uuid: str) -> Dict[str, Any]:
        """
        Get subscription by encoded UUID.
        
        Args:
            encoded_uuid: Encoded UUID of the subscription
            
        Returns:
            Dict containing success status and subscription data or error information
        """
        try:
            decoded_uuid = uuid_service.decode_uuid(encoded_uuid)
            if not decoded_uuid:
                return create_error_response(
                    "INVALID_ENCODED_UUID",
                    "Invalid encoded UUID provided"
                )

            subscription = self.subscription_repo.get_subscription_by_uuid(decoded_uuid)
            if not subscription:
                return create_error_response(
                    ERROR_SUBSCRIPTION_NOT_FOUND,
                    "Subscription not found"
                )

            return {
                "success": True,
                "data": SubscriptionResponse(**subscription.to_dict())
            }
        except Exception as e:
            return create_error_response(
                ERROR_SUBSCRIPTION_NOT_FOUND,
                f"Failed to retrieve subscription: {str(e)}"
            )

