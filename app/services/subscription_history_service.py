from sqlalchemy.orm import Session
from typing import Dict, Any
from app.repositories.subscription_history_repository import SubscriptionHistoryRepository
from app.schemas.subscription_history import SubscriptionHistoryCreate, SubscriptionHistoryUpdate, SubscriptionHistoryResponse
from app.utils.response_handler import create_error_response
from app.constants.error_types import (
    ERROR_SUBSCRIPTION_NOT_FOUND
)
from app.services.uuid_service import uuid_service


class SubscriptionHistoryService:
    """
    Service class for subscription history management business logic.
    
    This service handles all subscription history-related operations including creation,
    retrieval, updates, and deletion of subscription history.
    """
    
    def __init__(self, db: Session):
        """
        Initialize SubscriptionHistoryService with database session and repository.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.history_repo = SubscriptionHistoryRepository(db)

    def get_history_by_uuid(self, encoded_uuid: str) -> Dict[str, Any]:
        """
        Get subscription history by encoded UUID.
        
        Args:
            encoded_uuid: Encoded UUID of the history entry
            
        Returns:
            Dict containing success status and history data or error information
        """
        try:
            decoded_uuid = uuid_service.decode_uuid(encoded_uuid)
            if not decoded_uuid:
                return create_error_response(
                    "INVALID_ENCODED_UUID",
                    "Invalid encoded UUID provided"
                )

            history = self.history_repo.get_history_by_uuid(decoded_uuid)
            if not history:
                return create_error_response(
                    ERROR_SUBSCRIPTION_NOT_FOUND,
                    "Subscription history not found"
                )

            return {
                "success": True,
                "data": SubscriptionHistoryResponse(**history.to_dict())
            }
        except Exception as e:
            return create_error_response(
                ERROR_SUBSCRIPTION_NOT_FOUND,
                f"Failed to retrieve subscription history: {str(e)}"
            )

