from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.auth_service import AuthService
from app.services.subscription_checkout_service import SubscriptionCheckoutService
from app.schemas.subscription_checkout import SubscriptionCheckoutRequest, SubscriptionCheckoutResponse
from app.schemas.subscription import SubscriptionResponse
from app.utils.response_handler import create_success_response, raise_http_exception
from app.constants.error_types import ERROR_UNAUTHORIZED, ERROR_SUBSCRIPTION_NOT_FOUND, ERROR_INVALID_INPUT

router = APIRouter()
security = HTTPBearer()


@router.post("/", response_model=SubscriptionCheckoutResponse, summary="Create subscription checkout")
async def user_subscription_checkout(
    checkout_data: SubscriptionCheckoutRequest,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Process user subscription checkout.
    
    This endpoint handles the subscription checkout process including payment processing.
    Creates a new subscription for the authenticated user.
    
    Args:
        checkout_data: Checkout request data including plan, billing cycle, and payment info
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        SubscriptionCheckoutResponse: Checkout response with subscription details
    """
    auth_service = AuthService(db)
    user_info = auth_service.get_current_user_with_roles(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_UNAUTHORIZED,
            custom_message="Authentication required",
            error_id="CHECKOUT_001"
        )
    
    checkout_service = SubscriptionCheckoutService(db)
    
    metadata = {
        "user_email": checkout_data.email,
        "user_name": checkout_data.full_name,
        "country": checkout_data.country,
        "address_line_1": checkout_data.address_line_1
    }
    
    if checkout_data.address_line_2:
        metadata["address_line_2"] = checkout_data.address_line_2
    if checkout_data.city:
        metadata["city"] = checkout_data.city
    if checkout_data.state:
        metadata["state"] = checkout_data.state
    if checkout_data.postal_code:
        metadata["postal_code"] = checkout_data.postal_code
    
    result = checkout_service.start_subscription(
        user_id=user_info.get("user_id") or user_info.get("id"),
        plan_uuid=checkout_data.plan_uuid,
        billing_cycle=checkout_data.billing_cycle,
        payment_method_id=checkout_data.payment_method_id,
        stripe_customer_id=checkout_data.stripe_customer_id,
        metadata=metadata
    )
    
    if not result.get("success"):
        print("--------result--------", result)
        error = result.get("error", {})
        raise_http_exception(
            error_type=error.get("type", ERROR_INVALID_INPUT),
            custom_message=error.get("message", "Failed to create subscription"),
            error_id=error.get("error_id", "CHECKOUT_002")
        )
    
    subscription_data = result["data"]
    response_data = SubscriptionCheckoutResponse(
        success=True,
        message=result.get("message", "Subscription created successfully"),
        subscription=SubscriptionResponse(**subscription_data)
    )
    
    return response_data


@router.post("/{subscription_uuid}/cancel", summary="Cancel subscription")
async def cancel_subscription(
    subscription_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Cancel a user subscription.
    
    Args:
        subscription_uuid: Encoded subscription UUID
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Dict containing cancellation result
    """
    auth_service = AuthService(db)
    user_info = auth_service.require_admin_or_user_access(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_UNAUTHORIZED,
            custom_message="Authentication required",
            error_id="CANCEL_001"
        )
    
    checkout_service = SubscriptionCheckoutService(db)
    
    is_admin = "admin" in user_info.get("roles", [])
    user_id = None if is_admin else (user_info.get("user_id") or user_info.get("id"))
    
    result = checkout_service.cancel_subscription(
        subscription_uuid=subscription_uuid,
        user_id=user_id
    )
    
    if not result.get("success"):
        error = result.get("error", {})
        raise_http_exception(
            error_type=error.get("type", ERROR_INVALID_INPUT),
            custom_message=error.get("message", "Failed to cancel subscription"),
            error_id=error.get("error_id", "CANCEL_002")
        )
    
    return create_success_response(result["data"])


@router.get("/active", summary="Get user active subscription")
async def get_active_subscription(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get the active subscription for the authenticated user.
    
    Args:
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Dict containing active subscription details
    """
    auth_service = AuthService(db)
    user_info = auth_service.require_admin_or_user_access(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_UNAUTHORIZED,
            custom_message="Authentication required",
            error_id="GET_ACTIVE_001"
        )
    
    checkout_service = SubscriptionCheckoutService(db)
    
    result = checkout_service.get_active_subscription(user_id=user_info.get("user_id") or user_info.get("id"))
    
    if not result.get("success"):
        error = result.get("error", {})
        raise_http_exception(
            error_type=error.get("type", ERROR_SUBSCRIPTION_NOT_FOUND),
            custom_message=error.get("message", "No active subscription found"),
            error_id=error.get("error_id", "GET_ACTIVE_002")
        )
    
    return create_success_response(result["data"])

