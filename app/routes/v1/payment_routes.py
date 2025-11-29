from fastapi import APIRouter, Depends, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from datetime import datetime
from typing import Optional

from app.core.database import get_db
from app.services.auth_service import AuthService
from app.repositories.payment_repository import PaymentRepository
from app.repositories.subscription_plan_repository import SubscriptionPlanRepository
from app.models.payment import Payment, PaymentStatus
from app.schemas.response import PaginatedSuccessResponse
from app.utils.response_handler import raise_http_exception, create_success_response
from app.constants.error_types import ERROR_UNAUTHORIZED

router = APIRouter()
security = HTTPBearer()


@router.get("", response_model=PaginatedSuccessResponse[dict])
async def get_payments(
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(10, ge=1, le=100, description="Items per page"),
    user_uuid: Optional[str] = Query(None, description="Filter by user UUID"),
    plan_uuid: Optional[str] = Query(None, description="Filter by plan UUID"),
    status: Optional[str] = Query(None, description="Filter by payment status (pending, succeeded, failed, refunded)"),
    start_date: Optional[str] = Query(None, description="Filter by start date (ISO format: YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="Filter by end date (ISO format: YYYY-MM-DD)"),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get paginated payment history with filters.
    
    Supports filtering by user, plan, payment status, and date range.
    Admins can view all payments, regular users can only view their own.
    
    Args:
        page: Page number for pagination (default: 1)
        per_page: Number of items per page (default: 10, max: 100)
        user_uuid: Filter by user UUID (encoded)
        plan_uuid: Filter by plan UUID (encoded)
        status: Filter by payment status
        start_date: Filter by start date (ISO format)
        end_date: Filter by end date (ISO format)
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        PaginatedSuccessResponse: List of payments with pagination info
    """
    auth_service = AuthService(db)
    user_info = auth_service.require_admin_or_user_access(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_UNAUTHORIZED,
            custom_message="Authentication required",
            error_id="PAYMENT_001"
        )
    
    is_admin = "admin" in user_info.get("roles", [])
    user_id = None if is_admin else (user_info.get("user_id") or user_info.get("id"))
    
    payment_repo = PaymentRepository(db)
    plan_repo = SubscriptionPlanRepository(db)
    
    # Build query
    query = db.query(Payment)
    
    # Apply user filter (non-admin users can only see their own payments)
    if not is_admin:
        query = query.filter(Payment.user_id == user_id)
    elif user_uuid:
        # Admin can filter by user UUID
        from app.services.uuid_service import uuid_service
        try:
            decoded_user_uuid = uuid_service.decode_uuid(user_uuid)
            from app.repositories.user_repository import UserRepository
            user_repo = UserRepository(db)
            filter_user = user_repo.get_user_by_uuid(decoded_user_uuid)
            if filter_user:
                query = query.filter(Payment.user_id == filter_user.id)
        except Exception:
            pass  # Invalid UUID, skip filter
    
    # Apply plan filter (through subscription)
    if plan_uuid:
        try:
            from app.services.uuid_service import uuid_service
            from app.repositories.subscription_repository import SubscriptionRepository
            decoded_plan_uuid = uuid_service.decode_uuid(plan_uuid)
            plan = plan_repo.get_plan_by_uuid(decoded_plan_uuid)
            if plan:
                subscription_repo = SubscriptionRepository(db)
                # Get all subscriptions with this plan
                if is_admin:
                    from app.models.subscription import Subscription
                    subscriptions = db.query(Subscription).filter(Subscription.plan_id == plan.id).all()
                else:
                    subscriptions = subscription_repo.get_subscriptions_by_user_id(user_id)
                    subscriptions = [s for s in subscriptions if s.plan_id == plan.id]
                
                subscription_ids = [s.id for s in subscriptions]
                if subscription_ids:
                    query = query.filter(Payment.subscription_id.in_(subscription_ids))
                else:
                    # No subscriptions found, return empty
                    query = query.filter(Payment.id == -1)  # Impossible condition
        except Exception:
            pass  # Invalid UUID, skip filter
    
    # Apply status filter
    if status:
        try:
            payment_status = PaymentStatus(status.lower())
            query = query.filter(Payment.status == payment_status)
        except ValueError:
            pass  # Invalid status, skip filter
    
    # Apply date range filter
    if start_date:
        try:
            start_dt = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
            query = query.filter(Payment.created_at >= start_dt)
        except Exception:
            pass  # Invalid date, skip filter
    
    if end_date:
        try:
            end_dt = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
            query = query.filter(Payment.created_at <= end_dt)
        except Exception:
            pass  # Invalid date, skip filter
    
    # Get total count
    total = query.count()
    
    # Apply pagination
    offset = (page - 1) * per_page
    payments = query.order_by(Payment.created_at.desc()).offset(offset).limit(per_page).all()
    
    # Format response data
    payment_list = []
    for payment in payments:
        payment_dict = payment.to_dict()
        # Include plan name if subscription and plan available
        if payment.subscription and payment.subscription.plan:
            payment_dict["plan_name"] = payment.subscription.plan.name
        payment_list.append(payment_dict)
    
    # Calculate pagination metadata
    total_pages = (total + per_page - 1) // per_page if total > 0 else 0
    
    return create_success_response({
        "items": payment_list,
        "total": total,
        "page": page,
        "per_page": per_page,
        "total_pages": total_pages,
        "has_next": page < total_pages,
        "has_prev": page > 1
    })

