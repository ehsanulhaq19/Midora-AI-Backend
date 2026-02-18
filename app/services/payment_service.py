from sqlalchemy.orm import Session
from typing import Dict, Any
from app.repositories.payment_repository import PaymentRepository
from app.schemas.payment import PaymentCreate, PaymentUpdate, PaymentResponse
from app.utils.response_handler import create_error_response
from app.constants.error_types import (
    ERROR_PAYMENT_FAILED
)
from app.services.uuid_service import uuid_service


class PaymentService:
    """
    Service class for payment management business logic.
    
    This service handles all payment-related operations including creation,
    retrieval, updates, and deletion of payments.
    """
    
    def __init__(self, db: Session):
        """
        Initialize PaymentService with database session and repository.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.payment_repo = PaymentRepository(db)

    def get_payment_by_uuid(self, encoded_uuid: str) -> Dict[str, Any]:
        """
        Get payment by encoded UUID.
        
        Args:
            encoded_uuid: Encoded UUID of the payment
            
        Returns:
            Dict containing success status and payment data or error information
        """
        try:
            decoded_uuid = uuid_service.decode_uuid(encoded_uuid)
            if not decoded_uuid:
                return create_error_response(
                    "INVALID_ENCODED_UUID",
                    "Invalid encoded UUID provided"
                )

            payment = self.payment_repo.get_payment_by_uuid(decoded_uuid)
            if not payment:
                return create_error_response(
                    ERROR_PAYMENT_FAILED,
                    "Payment not found"
                )

            return {
                "success": True,
                "data": PaymentResponse(**payment.to_dict())
            }
        except Exception as e:
            return create_error_response(
                ERROR_PAYMENT_FAILED,
                f"Failed to retrieve payment: {str(e)}"
            )

