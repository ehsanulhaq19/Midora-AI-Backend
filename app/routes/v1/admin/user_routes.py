from fastapi import APIRouter, Depends, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import desc, and_
from app.core.database import get_db
from app.services.auth_service import AuthService
from app.services.uuid_service import uuid_service
from app.schemas.response import SuccessResponse, SimpleSuccessResponse
from app.utils.response_handler import raise_http_exception, handle_service_response, create_success_response
from app.constants.error_types import ERROR_INVALID_TOKEN, ERROR_INVALID_ENCODED_UUID
from app.repositories.subscription_repository import SubscriptionRepository
from app.repositories.query_usage_repository import QueryUsageRepository
from app.repositories.payment_repository import PaymentRepository
from app.repositories.user_repository import UserRepository
from app.repositories.user_payment_method_repository import UserPaymentMethodRepository
from app.models.subscription import Subscription, SubscriptionStatus
from app.models.query_usage import QueryUsage
from app.models.user import User, USER_TYPE_USER

router = APIRouter()
security = HTTPBearer()

def _get_user_with_details(user, db: Session):
    """
    Enhance user data with subscription, query, and payment information.
    Handles both dict and User model objects.
    """
    if isinstance(user, dict):
        user_dict = user.copy()
        user_email = user.get("email")
        user_repo = UserRepository(db)
        user_model = user_repo.get_user_by_email(user_email)
        user_id = user_model.id
        user_uuid = user_model.uuid
    else:
        user_dict = user.to_dict()
        user_id = user.id
        user_uuid = user.uuid
    
    active_plan = None
    active_since = None
    total_queries_consumed = 0
    recent_payment = None
    recent_payment_status = None
    active_subscription_status = None
    
    try:
        if user_id and user_uuid:
            query_repo = QueryUsageRepository(db)
            payment_repo = PaymentRepository(db)
            
            # Directly query for active subscription with plan loaded
            active_subscription = db.query(Subscription).options(
                joinedload(Subscription.plan)
            ).filter(
                Subscription.user_id == user_id,
                Subscription.status == SubscriptionStatus.ACTIVE
            ).first()
            
            # If no active subscription, get the most recent one with plan loaded
            if not active_subscription:
                active_subscription = db.query(Subscription).options(
                    joinedload(Subscription.plan)
                ).filter(
                    Subscription.user_id == user_id
                ).order_by(Subscription.created_at.desc()).first()
            
            if active_subscription:
                # Get plan name
                try:
                    if active_subscription.plan:
                        active_plan = active_subscription.plan.name
                except Exception as e:
                    pass
                
                # Get subscription start date
                try:
                    if active_subscription.created_at:
                        active_since = active_subscription.created_at.isoformat()
                except Exception as e:
                    pass
                
                # Get subscription status
                try:
                    if active_subscription.status:
                        active_subscription_status = active_subscription.status.value
                except Exception as e:
                    pass
                
                # Get recent payments for this subscription
                try:
                    recent_payments = payment_repo.get_payments_by_subscription_id(active_subscription.id)
                    if recent_payments and len(recent_payments) > 0:
                        recent_payment = recent_payments[0].to_dict()
                        if recent_payments[0].status:
                            recent_payment_status = recent_payments[0].status.value
                except Exception as e:
                    pass
            
            # Get total query count for user
            try:
                total_queries = query_repo.get_total_query_usages_by_user(user_uuid)
                total_queries_consumed = int(total_queries) if total_queries else 0
            except Exception as e:
                pass
            
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
    
    user_dict["active_plan"] = active_plan
    user_dict["active_since"] = active_since
    user_dict["total_queries_consumed"] = total_queries_consumed
    user_dict["recent_payment"] = recent_payment
    user_dict["recent_payment_status"] = recent_payment_status
    user_dict["active_subscription_status"] = active_subscription_status
    
    return user_dict

@router.get("/users", response_model=SuccessResponse)
async def get_all_users(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    email_search: str = Query(None),
    status: str = Query(None, description="Filter by user status: 'active', 'inactive', 'paid', 'unpaid'"),
    order_by: str = Query("-created_at", description="Order by field: 'created_at', 'email', 'first_name', 'last_name' (prefix with '-' for descending)"),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get all regular users (USER_TYPE_USER) with role='user' with pagination, email search, status filtering, sorting, and detailed subscription/payment information (admin only).
    
    Status filters:
    - 'active': Users with is_active = true and not deleted
    - 'inactive': Users with is_active = false and not deleted
    - 'paid': Users with active subscription and successful payment in current period
    - 'unpaid': Users with active subscription but no successful payment in current period
    
    Includes for each user:
    - active_plan: Name of the active subscription plan
    - active_since: When the subscription started
    - total_queries_consumed: Total number of queries made
    - recent_payment_status: Status of the most recent payment
    - active_subscription_status: Current subscription status
    
    Args:
        page: Page number (1-based)
        limit: Number of records per page (max 100)
        email_search: Optional email search term
        status: Optional status filter ('active', 'inactive', 'paid', 'unpaid')
        order_by: Field to order by with optional '-' prefix for descending (default: -created_at)
        credentials: JWT access token
        db: Database session
        
    Returns:
        SuccessResponse: Paginated list of users with detailed information
    """
    auth_service = AuthService(db)
    admin_info = auth_service.require_admin_access(credentials.credentials)
    
    if not admin_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Admin access required",
            error_id="GET_USERS_002"
        )
    
    user_repo = UserRepository(db)
    skip = (page - 1) * limit
    
    try:
        users_data, total = user_repo.get_users_by_type_and_role_paginated(
            user_type=USER_TYPE_USER,
            role_name="user",
            skip=skip,
            limit=limit,
            email_search=email_search,
            status=status,
            order_by=order_by
        )
        
        enriched_users = []
        for user_model in users_data:
            enriched_user = _get_user_with_details(user_model, db)
            enriched_users.append(enriched_user)
        
        total_pages = (total + limit - 1) // limit
        
        return {
            "success": True,
            "data": {
                "data": enriched_users,
                "total": total,
                "page": page,
                "limit": limit,
                "total_pages": total_pages
            }
        }
    except Exception as e:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message=f"Failed to fetch users: {str(e)}",
            error_id="GET_USERS_003"
        )

@router.get("/user/{user_uuid}", response_model=SuccessResponse)
async def get_user_details(
    user_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get detailed information for a specific user including subscription, payment, and query data (admin only).
    
    Returns user information with:
    - Basic user details (email, username, name, status)
    - Subscription information (plan, status, active since)
    - Payment information (recent payment details and status)
    - Query usage (total queries consumed)
    
    Args:
        user_uuid: Encoded user UUID
        credentials: JWT access token
        db: Database session
        
    Returns:
        SuccessResponse: User details with subscription and payment information
    """
    auth_service = AuthService(db)
    admin_info = auth_service.require_admin_access(credentials.credentials)
    
    if not admin_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Admin access required",
            error_id="GET_USER_DETAILS_001"
        )
    
    try:
        # Decode the encoded UUID
        try:
            decoded_uuid = uuid_service.decode_uuid(user_uuid)
        except ValueError:
            raise_http_exception(
                error_type=ERROR_INVALID_ENCODED_UUID,
                custom_message="Invalid user UUID format",
                error_id="GET_USER_DETAILS_002"
            )
        
        user_repo = UserRepository(db)
        user_model = user_repo.get_user_by_uuid(decoded_uuid)
        
        if not user_model:
            raise_http_exception(
                error_type=ERROR_INVALID_TOKEN,
                custom_message="User not found",
                error_id="GET_USER_DETAILS_003"
            )
        
        # Get enriched user details
        user_dict = user_model.to_dict()
        
        # Initialize enrichment fields
        active_plan = None
        active_since = None
        total_queries_consumed = 0
        recent_payment_status = None
        active_subscription_status = None
        next_payment_date = None
        next_payment_amount = None
        total_amount_paid = None
        active_card = None
        
        try:
            query_repo = QueryUsageRepository(db)
            payment_repo = PaymentRepository(db)
            
            # Get active subscription with plan
            active_subscription = db.query(Subscription).options(
                joinedload(Subscription.plan)
            ).filter(
                Subscription.user_id == user_model.id,
                Subscription.status == SubscriptionStatus.ACTIVE
            ).first()
            
            # If no active subscription, get the most recent one
            if not active_subscription:
                active_subscription = db.query(Subscription).options(
                    joinedload(Subscription.plan)
                ).filter(
                    Subscription.user_id == user_model.id
                ).order_by(Subscription.created_at.desc()).first()
            
            if active_subscription:
                try:
                    if active_subscription.plan:
                        active_plan = active_subscription.plan.name
                except Exception:
                    pass
                
                try:
                    if active_subscription.created_at:
                        active_since = active_subscription.created_at.isoformat()
                except Exception:
                    pass
                
                try:
                    if active_subscription.status:
                        active_subscription_status = active_subscription.status.value
                except Exception:
                    pass
                
                # Get next payment date
                try:
                    if active_subscription.current_period_end:
                        next_payment_date = active_subscription.current_period_end.isoformat()
                except Exception:
                    pass
                
                # Get payment status and amount details
                try:
                    recent_payments = payment_repo.get_payments_by_subscription_id(active_subscription.id)
                    if recent_payments and len(recent_payments) > 0:
                        # Only return payment status, not full payment object
                        if recent_payments[0].status:
                            recent_payment_status = recent_payments[0].status.value
                        
                        # Calculate next payment amount (same as recent payment or plan amount)
                        try:
                            if recent_payments[0].amount:
                                next_payment_amount = recent_payments[0].amount
                        except Exception:
                            pass
                        
                        # Calculate total amount paid
                        try:
                            total_paid = sum([p.amount for p in recent_payments if p.amount])
                            total_amount_paid = total_paid
                        except Exception:
                            pass
                except Exception:
                    pass
            
            # Get total query count
            try:
                total_queries = query_repo.get_total_query_usages_by_user(user_model.uuid)
                total_queries_consumed = int(total_queries) if total_queries else 0
            except Exception:
                pass
            
            # Get active card information
            try:
                user_payment_method_repo = UserPaymentMethodRepository(db)
                active_cards = user_payment_method_repo.get_active_user_payment_methods_by_user_id(user_model.id)
                if active_cards and len(active_cards) > 0:
                    # Get the first active card
                    card = active_cards[0]
                    active_card = {
                        "card_name": card.card_name,
                        "last_4_digits": card.last_4_digits,
                        "type": card.type.value if card.type else None
                    }
            except Exception:
                pass
            
        except Exception as e:
            print(f"Error enriching user details: {e}")
            import traceback
            traceback.print_exc()
        
        # Add enriched data to user dict
        user_dict["active_plan"] = active_plan
        user_dict["active_since"] = active_since
        user_dict["total_queries_consumed"] = total_queries_consumed
        user_dict["recent_payment_status"] = recent_payment_status
        user_dict["active_subscription_status"] = active_subscription_status
        user_dict["next_payment_date"] = next_payment_date
        user_dict["next_payment_amount"] = next_payment_amount
        user_dict["total_amount_paid"] = total_amount_paid
        user_dict["active_card"] = active_card
        
        return create_success_response(user_dict)
        
    except Exception as e:
        print(f"Error getting user details: {e}")
        import traceback
        traceback.print_exc()
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Failed to retrieve user details",
            error_id="GET_USER_DETAILS_004"
        )

@router.post("/activate-user/{user_uuid}", response_model=SimpleSuccessResponse)
async def activate_user(
    user_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Activate a user account (admin only).
    
    Args:
        user_uuid: Encoded user UUID
        credentials: JWT access token
        db: Database session
        
    Returns:
        SimpleSuccessResponse: Success response indicating user activation
    """
    auth_service = AuthService(db)
    admin_info = auth_service.require_admin_access(credentials.credentials)
    
    if not admin_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Admin access required",
            error_id="ACTIVATE_006"
        )
    
    result = auth_service.activate_user(user_uuid)
    
    activate_data = handle_service_response(result)
    
    return create_success_response(activate_data)

@router.delete("/delete-user/{user_uuid}", response_model=SimpleSuccessResponse)
async def admin_delete_user(
    user_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Delete (deactivate) a user account (admin only).
    
    Args:
        user_uuid: Encoded user UUID
        credentials: JWT access token
        db: Database session
        
    Returns:
        SimpleSuccessResponse: Success response indicating user deletion
    """
    auth_service = AuthService(db)
    admin_info = auth_service.require_admin_access(credentials.credentials)
    
    if not admin_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Admin access required",
            error_id="ADMIN_DELETE_006"
        )
    
    result = auth_service.admin_delete_user(user_uuid, admin_info)
    
    delete_data = handle_service_response(result)
    
    return create_success_response(delete_data)

@router.get("/admins", response_model=SuccessResponse)
async def get_all_admins(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    email_search: str = Query(None),
    status: str = Query(None, description="Filter by admin status: 'active', 'inactive'"),
    order_by: str = Query("-created_at", description="Order by field: 'created_at', 'email', 'first_name', 'last_name' (prefix with '-' for descending)"),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get all admin users (USER_TYPE_USER) with role='admin' with pagination, email search, status filtering, and sorting (admin only).
    
    Status filters:
    - 'active': Admins with is_active = true and not deleted
    - 'inactive': Admins with is_active = false and not deleted
    
    Includes for each admin:
    - active_plan: Name of the active subscription plan (if applicable)
    - active_since: When the subscription started
    - total_queries_consumed: Total number of queries made
    
    Args:
        page: Page number (1-based)
        limit: Number of records per page (max 100)
        email_search: Optional email search term
        status: Optional status filter ('active', 'inactive')
        order_by: Field to order by with optional '-' prefix for descending (default: -created_at)
        credentials: JWT access token
        db: Database session
        
    Returns:
        SuccessResponse: Paginated list of admin users with detailed information
    """
    auth_service = AuthService(db)
    admin_info = auth_service.require_admin_access(credentials.credentials)
    
    if not admin_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Admin access required",
            error_id="GET_ADMINS_002"
        )
    
    user_repo = UserRepository(db)
    skip = (page - 1) * limit
    
    try:
        users_data, total = user_repo.get_users_by_type_and_role_paginated(
            user_type=USER_TYPE_USER,
            role_name="admin",
            skip=skip,
            limit=limit,
            email_search=email_search,
            status=status,
            order_by=order_by
        )
        
        enriched_users = []
        for user_model in users_data:
            enriched_user = _get_user_with_details(user_model, db)
            enriched_users.append(enriched_user)
        
        total_pages = (total + limit - 1) // limit
        
        return {
            "success": True,
            "data": {
                "data": enriched_users,
                "total": total,
                "page": page,
                "limit": limit,
                "total_pages": total_pages
            }
        }
    except Exception as e:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message=f"Failed to fetch admins: {str(e)}",
            error_id="GET_ADMINS_003"
        )

