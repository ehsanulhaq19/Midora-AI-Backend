from fastapi import APIRouter, Depends, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from datetime import datetime
from app.core.database import get_db
from app.services.auth_service import AuthService
from app.services.payment_service import PaymentService
from app.schemas.response import SuccessResponse, PaginatedSuccessResponse, PaginatedData
from app.schemas.payment import AdminPaymentResponse
from app.utils.response_handler import raise_http_exception, create_success_response
from app.constants.error_types import ERROR_INVALID_TOKEN, ERROR_INVALID_PARAMETER

router = APIRouter()
security = HTTPBearer()


@router.get("/payments", response_model=PaginatedSuccessResponse[AdminPaymentResponse])
async def get_payments(
    page: int = Query(1, ge=1, description="Page number starting from 1"),
    per_page: int = Query(20, ge=1, le=100, description="Number of records per page"),
    status: str = Query(None, description="Filter by payment status (pending, succeeded, failed, refunded)"),
    payment_method: str = Query(None, description="Filter by payment method (card, paypal, other)"),
    start_date: str = Query(None, description="Start date in ISO format (YYYY-MM-DD or ISO datetime)"),
    end_date: str = Query(None, description="End date in ISO format (YYYY-MM-DD or ISO datetime)"),
    user_id: int = Query(None, description="Filter by user ID"),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get all payments with filtering and pagination (admin only).
    
    This endpoint retrieves payments with optional filters for status, payment method, and date range.
    Supports pagination with customizable page size (max 100 records per page).
    
    Query Parameters:
        page: Page number starting from 1
        per_page: Number of records per page (1-100, default 20)
        status: Optional filter by payment status (pending, succeeded, failed, refunded)
        payment_method: Optional filter by payment method (card, paypal, other)
        start_date: Optional start date in ISO format
        end_date: Optional end date in ISO format
        user_id: Optional filter by user ID
        
    Returns:
        PaginatedSuccessResponse: Paginated list of payments with metadata
    """
    auth_service = AuthService(db)
    admin_info = auth_service.require_admin_access(credentials.credentials)
    
    if not admin_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Admin access required",
            error_id="GET_PAYMENTS_001"
        )
    
    parsed_start_date = None
    parsed_end_date = None
    
    try:
        if start_date:
            parsed_start_date = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
        if end_date:
            parsed_end_date = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
    except ValueError as e:
        raise_http_exception(
            error_type=ERROR_INVALID_PARAMETER,
            custom_message=f"Invalid date format: {str(e)}",
            error_id="GET_PAYMENTS_002"
        )
    
    if status and status not in ["pending", "succeeded", "failed", "refunded"]:
        raise_http_exception(
            error_type=ERROR_INVALID_PARAMETER,
            custom_message="Invalid payment status. Must be one of: pending, succeeded, failed, refunded",
            error_id="GET_PAYMENTS_003"
        )
    
    if payment_method and payment_method not in ["card", "paypal", "other"]:
        raise_http_exception(
            error_type=ERROR_INVALID_PARAMETER,
            custom_message="Invalid payment method. Must be one of: card, paypal, other",
            error_id="GET_PAYMENTS_004"
        )
    
    payment_service = PaymentService(db)
    
    skip = (page - 1) * per_page
    result = payment_service.get_payments_with_filters(
        skip=skip,
        limit=per_page,
        status=status,
        payment_method=payment_method,
        start_date=parsed_start_date,
        end_date=parsed_end_date,
        user_id=user_id
    )
    
    if isinstance(result, dict) and result.get("success") is False:
        raise_http_exception(
            error_type=result.get("error_type", ERROR_INVALID_PARAMETER),
            custom_message=result.get("error_message", "An error occurred"),
            error_id=result.get("error_id")
        )
    
    paginated_data = PaginatedData[AdminPaymentResponse](
        items=result["data"]["items"],
        total=result["data"]["total"],
        page=result["data"]["page"],
        per_page=result["data"]["per_page"],
        total_pages=result["data"]["total_pages"]
    )
    
    return {
        "success": True,
        "data": paginated_data
    }

