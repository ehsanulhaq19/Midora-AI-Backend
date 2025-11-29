from fastapi import APIRouter, Depends, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from datetime import datetime
from typing import Optional

from app.core.database import get_db
from app.services.auth_service import AuthService
from app.repositories.subscription_history_repository import SubscriptionHistoryRepository
from app.repositories.subscription_plan_repository import SubscriptionPlanRepository
from app.models.subscription_history import SubscriptionHistory, SubscriptionAction
from app.schemas.response import PaginatedSuccessResponse
from app.utils.response_handler import raise_http_exception, create_success_response
from app.constants.error_types import ERROR_UNAUTHORIZED, ERROR_INVALID_INPUT
from app.schemas.base import PaginatedResponse

router = APIRouter()
security = HTTPBearer()


class SubscriptionHistoryListResponse(PaginatedResponse):
    """Response schema for subscription history list with pagination."""
    pass


@router.get("", response_model=PaginatedSuccessResponse[dict])
async def get_subscription_history(
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(10, ge=1, le=100, description="Items per page"),
    user_uuid: Optional[str] = Query(None, description="Filter by user UUID"),
    plan_uuid: Optional[str] = Query(None, description="Filter by plan UUID"),
    status: Optional[str] = Query(None, description="Filter by action status (created, upgraded, downgraded, canceled, renewed)"),
    start_date: Optional[str] = Query(None, description="Filter by start date (ISO format: YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="Filter by end date (ISO format: YYYY-MM-DD)"),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get paginated subscription history with filters.
    
    Supports filtering by user, plan, action status, and date range.
    Admins can view all history, regular users can only view their own.
    
    Args:
        page: Page number for pagination (default: 1)
        per_page: Number of items per page (default: 10, max: 100)
        user_uuid: Filter by user UUID (encoded)
        plan_uuid: Filter by plan UUID (encoded)
        status: Filter by action status
        start_date: Filter by start date (ISO format)
        end_date: Filter by end date (ISO format)
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        PaginatedSuccessResponse: List of subscription history with pagination info
    """
    auth_service = AuthService(db)
    user_info = auth_service.require_admin_or_user_access(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_UNAUTHORIZED,
            custom_message="Authentication required",
            error_id="HISTORY_001"
        )
    
    is_admin = "admin" in user_info.get("roles", [])
    user_id = None if is_admin else (user_info.get("user_id") or user_info.get("id"))
    
    history_repo = SubscriptionHistoryRepository(db)
    plan_repo = SubscriptionPlanRepository(db)
    
    # Build query
    query = db.query(SubscriptionHistory)
    
    # Apply user filter (non-admin users can only see their own history)
    if not is_admin:
        query = query.filter(SubscriptionHistory.user_id == user_id)
    elif user_uuid:
        # Admin can filter by user UUID
        from app.services.uuid_service import uuid_service
        try:
            decoded_user_uuid = uuid_service.decode_uuid(user_uuid)
            from app.repositories.user_repository import UserRepository
            user_repo = UserRepository(db)
            filter_user = user_repo.get_user_by_uuid(decoded_user_uuid)
            if filter_user:
                query = query.filter(SubscriptionHistory.user_id == filter_user.id)
        except Exception:
            pass  # Invalid UUID, skip filter
    
    # Apply plan filter
    if plan_uuid:
        try:
            from app.services.uuid_service import uuid_service
            decoded_plan_uuid = uuid_service.decode_uuid(plan_uuid)
            plan = plan_repo.get_plan_by_uuid(decoded_plan_uuid)
            if plan:
                query = query.filter(SubscriptionHistory.plan_id == plan.id)
        except Exception:
            pass  # Invalid UUID, skip filter
    
    # Apply status filter
    if status:
        try:
            action = SubscriptionAction(status.lower())
            query = query.filter(SubscriptionHistory.action == action)
        except ValueError:
            pass  # Invalid status, skip filter
    
    # Apply date range filter
    if start_date:
        try:
            start_dt = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
            query = query.filter(SubscriptionHistory.created_at >= start_dt)
        except Exception:
            pass  # Invalid date, skip filter
    
    if end_date:
        try:
            end_dt = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
            query = query.filter(SubscriptionHistory.created_at <= end_dt)
        except Exception:
            pass  # Invalid date, skip filter
    
    # Get total count
    total = query.count()
    
    # Apply pagination
    offset = (page - 1) * per_page
    histories = query.order_by(SubscriptionHistory.created_at.desc()).offset(offset).limit(per_page).all()
    
    # Format response data
    history_list = []
    for history in histories:
        history_dict = history.to_dict()
        # Include plan name if available
        if history.plan:
            history_dict["plan_name"] = history.plan.name
        if history.old_plan:
            history_dict["old_plan_name"] = history.old_plan.name
        history_list.append(history_dict)
    
    # Calculate pagination metadata
    total_pages = (total + per_page - 1) // per_page if total > 0 else 0
    
    return create_success_response({
        "items": history_list,
        "total": total,
        "page": page,
        "per_page": per_page,
        "total_pages": total_pages,
        "has_next": page < total_pages,
        "has_prev": page > 1
    })

