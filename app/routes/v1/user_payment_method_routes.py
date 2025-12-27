from fastapi import APIRouter, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from app.core.database import get_db
from app.services.auth_service import AuthService
from app.services.user_payment_method_service import UserPaymentMethodService
from app.utils.response_handler import create_success_response, raise_http_exception
from app.constants.error_types import ERROR_UNAUTHORIZED
from typing import List
from app.schemas.user_payment_method import UserPaymentMethodResponse

router = APIRouter()
security = HTTPBearer()


class CreatePaymentMethodRequest(BaseModel):
    """
    Create payment method request schema.
    """
    payment_method_id: str
    full_name: str
    email: str
    country: str
    address_line_1: str
    address_line_2: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    postal_code: Optional[str] = None


@router.get("", response_model=dict, summary="Get user active payment methods")
async def get_active_payment_methods(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get all active payment methods for the authenticated user.
    
    Args:
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Dict containing list of active payment methods
    """
    auth_service = AuthService(db)
    user_info = auth_service.require_admin_or_user_access(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_UNAUTHORIZED,
            custom_message="Authentication required",
            error_id="PAYMENT_METHOD_001"
        )
    
    payment_method_service = UserPaymentMethodService(db)
    
    user_id = user_info.get("user_id") or user_info.get("id")
    result = payment_method_service.get_active_user_payment_methods(user_id=user_id)
    
    if not result.get("success"):
        error = result.get("error", {})
        raise_http_exception(
            error_type=error.get("type", "INTERNAL_SERVER_ERROR"),
            custom_message=error.get("message", "Failed to get payment methods"),
            error_id=error.get("error_id", "PAYMENT_METHOD_002")
        )
    
    return create_success_response(result["data"])


@router.post("", response_model=dict, summary="Create payment method with Stripe")
async def create_payment_method(
    request_data: CreatePaymentMethodRequest,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Create a payment method with Stripe customer creation.
    
    Args:
        request_data: Payment method creation data
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Dict containing created payment method
    """
    auth_service = AuthService(db)
    user_info = auth_service.require_admin_or_user_access(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_UNAUTHORIZED,
            custom_message="Authentication required",
            error_id="PAYMENT_METHOD_CREATE_001"
        )
    
    payment_method_service = UserPaymentMethodService(db)
    
    user_id = user_info.get("user_id") or user_info.get("id")
    result = payment_method_service.create_payment_method_with_stripe(
        user_id=user_id,
        payment_method_id=request_data.payment_method_id,
        full_name=request_data.full_name,
        email=request_data.email,
        country=request_data.country,
        address_line_1=request_data.address_line_1,
        address_line_2=request_data.address_line_2,
        city=request_data.city,
        state=request_data.state,
        postal_code=request_data.postal_code
    )
    
    if not result.get("success"):
        error = result.get("error", {})
        raise_http_exception(
            error_type=error.get("type", "INTERNAL_SERVER_ERROR"),
            custom_message=error.get("message", "Failed to create payment method"),
            error_id=error.get("error_id", "PAYMENT_METHOD_CREATE_002")
        )
    
    return create_success_response(result["data"])


@router.delete("/{payment_method_uuid}", summary="Soft delete user payment method")
async def delete_payment_method(
    payment_method_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Soft delete a user payment method.
    
    Args:
        payment_method_uuid: Encoded payment method UUID
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Dict containing deletion result
    """
    auth_service = AuthService(db)
    user_info = auth_service.require_admin_or_user_access(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_UNAUTHORIZED,
            custom_message="Authentication required",
            error_id="PAYMENT_METHOD_DELETE_001"
        )
    
    payment_method_service = UserPaymentMethodService(db)
    
    user_id = user_info.get("user_id") or user_info.get("id")
    result = payment_method_service.soft_delete_user_payment_method(
        encoded_uuid=payment_method_uuid,
        user_id=user_id
    )
    
    if not result.get("success"):
        error = result.get("error", {})
        raise_http_exception(
            error_type=error.get("type", "INTERNAL_SERVER_ERROR"),
            custom_message=error.get("message", "Failed to delete payment method"),
            error_id=error.get("error_id", "PAYMENT_METHOD_DELETE_002")
        )
    
    return create_success_response(result["data"])

