from sqlalchemy.orm import Session
from typing import Dict, Any, Optional
from datetime import datetime
from app.repositories.invoice_subscription_log_repository import InvoiceSubscriptionLogRepository
from app.repositories.user_repository import UserRepository
from app.repositories.subscription_plan_repository import SubscriptionPlanRepository
from app.repositories.subscription_repository import SubscriptionRepository
from app.repositories.payment_repository import PaymentRepository
from app.schemas.invoice_subscription_log import InvoiceSubscriptionLogResponse
from app.schemas.user import UserResponse
from app.schemas.subscription_plan import SubscriptionPlanResponse
from app.schemas.subscription import SubscriptionResponse
from app.schemas.payment import PaymentResponse
from app.utils.response_handler import create_error_response
import logging

logger = logging.getLogger(__name__)


class InvoiceSubscriptionLogService:
    """
    Service class for invoice subscription log management operations.
    
    This service handles invoice subscription log retrieval with pagination,
    filtering, ordering, and includes related user, plan, subscription, and payment details.
    """
    
    def __init__(self, db: Session):
        """
        Initialize InvoiceSubscriptionLogService with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.invoice_subscription_log_repo = InvoiceSubscriptionLogRepository(db)
        self.user_repo = UserRepository(db)
        self.plan_repo = SubscriptionPlanRepository(db)
        self.subscription_repo = SubscriptionRepository(db)
        self.payment_repo = PaymentRepository(db)
    
    def get_invoice_subscription_logs_paginated(
        self,
        page: int = 1,
        limit: int = 20,
        order_by: str = "created_at",
        order_direction: str = "desc",
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Get paginated invoice subscription logs with optional date filtering and ordering.
        Includes full user, plan, subscription, and payment details.
        
        Args:
            page: Page number (1-based)
            limit: Number of records per page
            order_by: Field to order by (default: created_at)
            order_direction: Order direction (asc or desc, default: desc)
            start_date: Optional start date filter (ISO format string)
            end_date: Optional end date filter (ISO format string)
            
        Returns:
            Dict containing success status and paginated invoice subscription log data or error information
        """
        try:
            skip = (page - 1) * limit
            
            start_datetime = None
            if start_date:
                try:
                    start_datetime = datetime.strptime(start_date, '%Y-%m-%d')
                except ValueError:
                    return create_error_response(
                        "INVALID_INPUT",
                        "Invalid start_date format. Expected YYYY-MM-DD"
                    )
            
            end_datetime = None
            if end_date:
                try:
                    end_datetime = datetime.strptime(end_date, '%Y-%m-%d')
                    end_datetime = end_datetime.replace(hour=23, minute=59, second=59)
                except ValueError:
                    return create_error_response(
                        "INVALID_INPUT",
                        "Invalid end_date format. Expected YYYY-MM-DD"
                    )
            
            invoice_subscription_logs, total = self.invoice_subscription_log_repo.get_invoice_subscription_logs_paginated(
                skip=skip,
                limit=limit,
                order_by=order_by,
                order_direction=order_direction,
                start_date=start_datetime,
                end_date=end_datetime
            )
            
            invoice_subscription_log_responses = []
            for invoice_log in invoice_subscription_logs:
                invoice_log_dict = invoice_log.to_dict()
                
                user = None
                if invoice_log.user_id:
                    user_obj = self.user_repo.get_user_by_id(invoice_log.user_id)
                    if user_obj:
                        user_dict = user_obj.to_dict()
                        user = UserResponse(**user_dict).model_dump()
                
                plan = None
                if invoice_log.plan_id:
                    plan_obj = self.plan_repo.get_plan_by_id(invoice_log.plan_id)
                    if plan_obj:
                        plan_dict = plan_obj.to_dict()
                        plan = SubscriptionPlanResponse(**plan_dict).model_dump()
                
                subscription = None
                if invoice_log.subscription_id:
                    subscription_obj = self.subscription_repo.get_subscription_by_id(invoice_log.subscription_id)
                    if subscription_obj:
                        subscription_dict = subscription_obj.to_dict()
                        subscription = SubscriptionResponse(**subscription_dict).model_dump()
                
                payment = None
                if invoice_log.payment_id:
                    payment_obj = self.payment_repo.get_payment_by_id(invoice_log.payment_id)
                    if payment_obj:
                        payment_dict = payment_obj.to_dict()
                        payment = PaymentResponse(**payment_dict).model_dump()
                
                invoice_log_dict.pop('user_id', None)
                invoice_log_dict.pop('plan_id', None)
                invoice_log_dict.pop('subscription_id', None)
                invoice_log_dict.pop('payment_id', None)
                
                invoice_log_response = InvoiceSubscriptionLogResponse(
                    **invoice_log_dict,
                    user=user,
                    plan=plan,
                    subscription=subscription,
                    payment=payment
                )
                invoice_subscription_log_responses.append(invoice_log_response.model_dump())
            
            total_pages = (total + limit - 1) // limit if total > 0 else 1
            
            return {
                "success": True,
                "data": {
                    "items": invoice_subscription_log_responses,
                    "total": total,
                    "page": page,
                    "limit": limit,
                    "total_pages": total_pages
                },
                "message": "Invoice subscription logs retrieved successfully"
            }
            
        except Exception as e:
            logger.error(f"Error getting invoice subscription logs: {str(e)}")
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to get invoice subscription logs: {str(e)}"
            )

