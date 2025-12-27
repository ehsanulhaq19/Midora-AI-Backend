from sqlalchemy.orm import Session
from typing import Dict, Any, Optional, List
from datetime import datetime

from app.repositories.user_payment_method_repository import UserPaymentMethodRepository
from app.schemas.user_payment_method import (
    UserPaymentMethodCreate,
    UserPaymentMethodUpdate,
    UserPaymentMethodResponse
)
from app.models.user_payment_method import PaymentMethodType
from app.services.uuid_service import uuid_service
from app.services.payment_gateway.payment_service import PaymentService
from app.models.payment import PaymentProvider
from app.utils.response_handler import create_error_response, create_success_response
from app.constants.error_types import (
    ERROR_USER_PAYMENT_METHOD_NOT_FOUND,
    ERROR_USER_PAYMENT_METHOD_CREATION_FAILED,
    ERROR_USER_PAYMENT_METHOD_UPDATE_FAILED,
    ERROR_USER_PAYMENT_METHOD_DELETION_FAILED,
    ERROR_INVALID_ENCODED_UUID,
    ERROR_DATA_ACCESS_DENIED,
    ERROR_INVALID_INPUT,
    ERROR_PAYMENT_FAILED
)
import logging

logger = logging.getLogger(__name__)


class UserPaymentMethodService:
    """
    Service class for user payment method operations.
    
    This service handles business logic for user payment method management,
    including creation, retrieval, update, and deletion operations.
    """
    
    def __init__(self, db: Session):
        """
        Initialize UserPaymentMethodService with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.repository = UserPaymentMethodRepository(db)
        self.payment_service = PaymentService()

    def get_active_user_payment_methods(self, user_id: int) -> Dict[str, Any]:
        """
        Get all active payment methods for a user.
        
        Args:
            user_id: User ID
            
        Returns:
            Dict containing list of active payment methods or error
        """
        try:
            payment_methods = self.repository.get_active_user_payment_methods_by_user_id(user_id)
            
            payment_methods_data = [
                UserPaymentMethodResponse(**payment_method.to_dict()).model_dump()
                for payment_method in payment_methods
            ]
            
            return {
                "success": True,
                "data": payment_methods_data,
                "message": "Active payment methods retrieved successfully"
            }
        except Exception as e:
            logger.error(f"Error getting active payment methods: {str(e)}")
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to get active payment methods: {str(e)}"
            )

    def get_user_payment_method_by_uuid(
        self,
        encoded_uuid: str,
        user_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Get user payment method by encoded UUID.
        
        Args:
            encoded_uuid: Encoded payment method UUID
            user_id: User ID for ownership verification (optional)
            
        Returns:
            Dict containing payment method or error
        """
        try:
            decoded_uuid = uuid_service.decode_uuid(encoded_uuid)
            if not decoded_uuid:
                return create_error_response(
                    ERROR_INVALID_ENCODED_UUID,
                    "Invalid payment method UUID provided"
                )
            
            payment_method = self.repository.get_user_payment_method_by_uuid(decoded_uuid)
            if not payment_method:
                return create_error_response(ERROR_USER_PAYMENT_METHOD_NOT_FOUND)
            
            if payment_method.deleted_at is not None:
                return create_error_response(
                    ERROR_USER_PAYMENT_METHOD_NOT_FOUND,
                    "Payment method has been deleted"
                )
            
            if user_id and payment_method.user_id != user_id:
                return create_error_response(
                    ERROR_DATA_ACCESS_DENIED,
                    "Access denied: You can only access your own payment methods"
                )
            
            return {
                "success": True,
                "data": UserPaymentMethodResponse(**payment_method.to_dict()).model_dump(),
                "message": "Payment method retrieved successfully"
            }
        except Exception as e:
            logger.error(f"Error getting payment method by UUID: {str(e)}")
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to get payment method: {str(e)}"
            )

    def create_user_payment_method(
        self,
        payment_method_data: UserPaymentMethodCreate
    ) -> Dict[str, Any]:
        """
        Create a new user payment method.
        
        Args:
            payment_method_data: Payment method creation data
            
        Returns:
            Dict containing created payment method or error
        """
        try:
            existing_payment_method = self.repository.get_user_payment_method_by_payment_method_id(
                user_id=payment_method_data.user_id,
                payment_method_id=payment_method_data.payment_method_id,
                provider_type=payment_method_data.provider_type
            )
            
            if existing_payment_method:
                return {
                    "success": True,
                    "data": UserPaymentMethodResponse(**existing_payment_method.to_dict()).model_dump(),
                    "message": "Payment method already exists"
                }
            
            payment_method = self.repository.create_user_payment_method(payment_method_data)
            
            if not payment_method:
                return create_error_response(
                    ERROR_USER_PAYMENT_METHOD_CREATION_FAILED,
                    "Failed to create payment method"
                )
            
            return {
                "success": True,
                "data": UserPaymentMethodResponse(**payment_method.to_dict()).model_dump(),
                "message": "Payment method created successfully"
            }
        except Exception as e:
            logger.error(f"Error creating payment method: {str(e)}")
            return create_error_response(
                ERROR_USER_PAYMENT_METHOD_CREATION_FAILED,
                f"Failed to create payment method: {str(e)}"
            )

    def create_payment_method_with_stripe(
        self,
        user_id: int,
        payment_method_id: str,
        full_name: str,
        email: str,
        country: str,
        address_line_1: str,
        address_line_2: Optional[str] = None,
        city: Optional[str] = None,
        state: Optional[str] = None,
        postal_code: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create a payment method with Stripe customer creation.
        
        Args:
            user_id: User ID
            payment_method_id: Stripe payment method ID
            full_name: Full name
            email: Email address
            country: Country code
            address_line_1: Address line 1
            address_line_2: Address line 2 (optional)
            city: City (optional)
            state: State (optional)
            postal_code: Postal code (optional)
            
        Returns:
            Dict containing created payment method or error
        """
        try:
            existing_payment_method = self.repository.get_user_payment_method_by_payment_method_id(
                user_id=user_id,
                payment_method_id=payment_method_id,
                provider_type=PaymentProvider.STRIPE.value
            )
            
            if existing_payment_method:
                return {
                    "success": True,
                    "data": UserPaymentMethodResponse(**existing_payment_method.to_dict()).model_dump(),
                    "message": "Payment method already exists"
                }
            
            payment_method_result = self.payment_service.get_payment_method(
                provider=PaymentProvider.STRIPE,
                payment_method_id=payment_method_id
            )
            
            if not payment_method_result.get("success"):
                return create_error_response(
                    ERROR_PAYMENT_FAILED,
                    f"Failed to retrieve payment method: {payment_method_result.get('error')}"
                )
            
            card_name = payment_method_result.get("card_name")
            last_4_digits = payment_method_result.get("last_4_digits")
            saved_card_info = payment_method_result.get("saved_card_info", {})
            
            customer_result = self.payment_service.create_customer(
                provider=PaymentProvider.STRIPE,
                email=email,
                name=full_name,
                metadata={"user_id": str(user_id)}
            )
            
            if not customer_result.get("success"):
                return create_error_response(
                    ERROR_PAYMENT_FAILED,
                    f"Failed to create customer: {customer_result.get('error')}"
                )
            
            stripe_customer_id = customer_result["customer_id"]
            
            attach_result = self.payment_service.attach_payment_method_to_customer(
                provider=PaymentProvider.STRIPE,
                payment_method_id=payment_method_id,
                customer_id=stripe_customer_id
            )
            
            if not attach_result.get("success"):
                return create_error_response(
                    ERROR_PAYMENT_FAILED,
                    f"Failed to attach payment method: {attach_result.get('error')}"
                )
            
            payment_method_data = UserPaymentMethodCreate(
                user_id=user_id,
                type=PaymentMethodType.CARD,
                card_name=card_name,
                last_4_digits=last_4_digits,
                saved_card_info=saved_card_info,
                payment_method_id=payment_method_id,
                provider_type=PaymentProvider.STRIPE.value,
                customer_id=stripe_customer_id
            )
            
            payment_method = self.repository.create_user_payment_method(payment_method_data)
            
            if not payment_method:
                return create_error_response(
                    ERROR_USER_PAYMENT_METHOD_CREATION_FAILED,
                    "Failed to save payment method"
                )
            
            return {
                "success": True,
                "data": UserPaymentMethodResponse(**payment_method.to_dict()).model_dump(),
                "message": "Payment method created successfully"
            }
        except Exception as e:
            logger.error(f"Error creating payment method with Stripe: {str(e)}")
            return create_error_response(
                ERROR_USER_PAYMENT_METHOD_CREATION_FAILED,
                f"Failed to create payment method: {str(e)}"
            )

    def soft_delete_user_payment_method(
        self,
        encoded_uuid: str,
        user_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Soft delete a user payment method.
        
        Args:
            encoded_uuid: Encoded payment method UUID
            user_id: User ID for ownership verification (optional)
            
        Returns:
            Dict containing deletion result or error
        """
        try:
            decoded_uuid = uuid_service.decode_uuid(encoded_uuid)
            if not decoded_uuid:
                return create_error_response(
                    ERROR_INVALID_ENCODED_UUID,
                    "Invalid payment method UUID provided"
                )
            
            payment_method = self.repository.get_user_payment_method_by_uuid(decoded_uuid)
            if not payment_method:
                return create_error_response(ERROR_USER_PAYMENT_METHOD_NOT_FOUND)
            
            if payment_method.deleted_at is not None:
                return create_error_response(
                    ERROR_USER_PAYMENT_METHOD_NOT_FOUND,
                    "Payment method has already been deleted"
                )
            
            if user_id and payment_method.user_id != user_id:
                return create_error_response(
                    ERROR_DATA_ACCESS_DENIED,
                    "Access denied: You can only delete your own payment methods"
                )
            
            success = self.repository.soft_delete_user_payment_method(payment_method.id)
            
            if not success:
                return create_error_response(
                    ERROR_USER_PAYMENT_METHOD_DELETION_FAILED,
                    "Failed to delete payment method"
                )
            
            return {
                "success": True,
                "data": {"deleted": True},
                "message": "Payment method deleted successfully"
            }
        except Exception as e:
            logger.error(f"Error deleting payment method: {str(e)}")
            return create_error_response(
                ERROR_USER_PAYMENT_METHOD_DELETION_FAILED,
                f"Failed to delete payment method: {str(e)}"
            )

