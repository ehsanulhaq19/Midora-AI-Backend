from sqlalchemy.orm import Session
from typing import Dict, Any, Optional, List
from datetime import datetime
from app.repositories.payment_repository import PaymentRepository
from app.schemas.payment import PaymentCreate, PaymentUpdate, PaymentResponse, AdminPaymentResponse
from app.utils.response_handler import create_error_response
from app.constants.error_types import (
    ERROR_PAYMENT_FAILED,
    ERROR_INVALID_PARAMETER
)
from app.services.uuid_service import uuid_service


class PaymentService:
    """
    Service class for payment management business logic.
    
    This service handles all payment-related operations including creation,
    retrieval, updates, and deletion of payments with filtering capabilities.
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

    def get_payments_with_filters(
        self,
        skip: int = 0,
        limit: int = 20,
        status: Optional[str] = None,
        payment_method: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        user_id: Optional[int] = None,
        admin_response: bool = True
    ) -> Dict[str, Any]:
        """
        Get paginated payments with optional filters for status, payment method, and date range.
        
        Args:
            skip: Number of records to skip for pagination
            limit: Number of records to return (max 100)
            status: Filter by payment status (pending, succeeded, failed, refunded)
            payment_method: Filter by payment method (card, paypal, other)
            start_date: Filter payments created on or after this date
            end_date: Filter payments created on or before this date
            user_id: Filter by user ID
            admin_response: If True, returns AdminPaymentResponse (excludes user_id, subscription_id)
            
        Returns:
            Dict containing success status, payments data with pagination info
        """
        try:
            if limit > 100:
                limit = 100
            if limit < 1:
                limit = 1
            
            payments, total_count = self.payment_repo.get_payments_with_filters(
                skip=skip,
                limit=limit,
                status=status,
                payment_method=payment_method,
                start_date=start_date,
                end_date=end_date,
                user_id=user_id
            )
            
            response_class = AdminPaymentResponse if admin_response else PaymentResponse
            payment_list = [response_class(**payment.to_dict()) for payment in payments]
            
            total_pages = (total_count + limit - 1) // limit
            current_page = (skip // limit) + 1
            
            return {
                "success": True,
                "data": {
                    "items": payment_list,
                    "total": total_count,
                    "page": current_page,
                    "per_page": limit,
                    "total_pages": total_pages
                }
            }
        except ValueError as e:
            return create_error_response(
                ERROR_INVALID_PARAMETER,
                f"Invalid filter parameters: {str(e)}"
            )
        except Exception as e:
            return create_error_response(
                ERROR_PAYMENT_FAILED,
                f"Failed to retrieve payments: {str(e)}"
            )

