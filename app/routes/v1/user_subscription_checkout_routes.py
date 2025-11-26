from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.auth_service import AuthService
from app.schemas.response import SuccessResponse
from app.utils.response_handler import create_success_response, raise_http_exception
from app.constants.error_types import ERROR_UNAUTHORIZED
from pydantic import BaseModel
from typing import Optional

router = APIRouter()
security = HTTPBearer()


class SubscriptionCheckoutRequest(BaseModel):
    """
    Subscription checkout request model.
    """
    plan_uuid: str
    billing_cycle: str  # 'monthly' or 'annual'
    full_name: str
    email: str
    country: str
    address_line_1: str
    address_line_2: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    postal_code: Optional[str] = None
    payment_method_id: str
    stripe_customer_id: Optional[str] = None


class SubscriptionCheckoutResponse(BaseModel):
    """
    Subscription checkout response model.
    """
    success: bool
    message: str
    subscription_id: Optional[str] = None


@router.post("/", response_model=SuccessResponse[SubscriptionCheckoutResponse])
async def user_subscription_checkout(
    checkout_data: SubscriptionCheckoutRequest,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Process user subscription checkout.
    
    This endpoint handles the subscription checkout process including payment processing.
    Currently, it prints the request data and returns success.
    
    Args:
        checkout_data: Checkout request data including plan, billing cycle, and payment info
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        SuccessResponse: Checkout response with success status
    """
    # Authenticate user
    auth_service = AuthService(db)
    user_info = auth_service.verify_token(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_UNAUTHORIZED,
            custom_message="Authentication required",
            error_id="CHECKOUT_001"
        )
    
    # Print request data for debugging
    print("=" * 80)
    print("SUBSCRIPTION CHECKOUT REQUEST")
    print("=" * 80)
    print(f"User ID: {user_info.get('user_id')}")
    print(f"User Email: {user_info.get('email')}")
    print(f"Plan UUID: {checkout_data.plan_uuid}")
    print(f"Billing Cycle: {checkout_data.billing_cycle}")
    print(f"Full Name: {checkout_data.full_name}")
    print(f"Email: {checkout_data.email}")
    print(f"Country: {checkout_data.country}")
    print(f"Address Line 1: {checkout_data.address_line_1}")
    if checkout_data.address_line_2:
        print(f"Address Line 2: {checkout_data.address_line_2}")
    if checkout_data.city:
        print(f"City: {checkout_data.city}")
    if checkout_data.state:
        print(f"State: {checkout_data.state}")
    if checkout_data.postal_code:
        print(f"Postal Code: {checkout_data.postal_code}")
    print(f"Payment Method ID: {checkout_data.payment_method_id}")
    if checkout_data.stripe_customer_id:
        print(f"Stripe Customer ID: {checkout_data.stripe_customer_id}")
    print("=" * 80)
    
    # TODO: Implement actual subscription creation and payment processing
    # - Create subscription record
    # - Process payment with Stripe
    # - Create payment record
    # - Create subscription history record
    # - Send confirmation email
    
    response_data = SubscriptionCheckoutResponse(
        success=True,
        message="Subscription checkout processed successfully",
        subscription_id=None  # Will be populated when actual subscription is created
    )
    
    return create_success_response(response_data)

