from sqlalchemy.orm import Session
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
from decimal import Decimal

from app.repositories.subscription_repository import SubscriptionRepository
from app.repositories.subscription_plan_repository import SubscriptionPlanRepository
from app.repositories.payment_repository import PaymentRepository
from app.repositories.subscription_history_repository import SubscriptionHistoryRepository
from app.repositories.user_credits_repository import UserCreditsRepository
from app.repositories.user_payment_method_repository import UserPaymentMethodRepository
from app.services.payment_gateway.payment_service import PaymentService
from app.services.email_service import EmailService
from app.services.uuid_service import uuid_service
from app.schemas.user_payment_method import UserPaymentMethodCreate
from app.models.user_payment_method import PaymentMethodType
from app.constants.error_types import (
    ERROR_SUBSCRIPTION_NOT_FOUND,
    ERROR_SUBSCRIPTION_PLAN_NOT_FOUND,
    ERROR_PAYMENT_FAILED,
    ERROR_INVALID_INPUT,
    ERROR_USER_PAYMENT_METHOD_NOT_FOUND
)
from app.schemas.subscription import SubscriptionCreate, SubscriptionUpdate, SubscriptionResponse
from app.schemas.subscription_plan import SubscriptionPlanResponse
from app.schemas.payment import PaymentCreate
from app.schemas.subscription_history import SubscriptionHistoryCreate
from app.schemas.user_credits import UserCreditsCreate
from app.models.subscription import SubscriptionStatus, BillingCycle
from app.models.payment import PaymentStatus, PaymentMethod, PaymentProvider
from app.models.subscription_history import SubscriptionAction
from app.utils.response_handler import create_error_response
from app.constants.error_types import (
    ERROR_SUBSCRIPTION_NOT_FOUND,
    ERROR_SUBSCRIPTION_PLAN_NOT_FOUND,
    ERROR_PAYMENT_FAILED,
    ERROR_INVALID_INPUT
)
import logging

logger = logging.getLogger(__name__)


class SubscriptionCheckoutService:
    """
    Service class for subscription checkout and management operations.
    
    This service handles subscription lifecycle operations including creation,
    cancellation, pausing, resuming, and upgrades/downgrades.
    """
    
    def __init__(self, db: Session):
        """
        Initialize SubscriptionCheckoutService with database session and dependencies.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.subscription_repo = SubscriptionRepository(db)
        self.plan_repo = SubscriptionPlanRepository(db)
        self.payment_repo = PaymentRepository(db)
        self.history_repo = SubscriptionHistoryRepository(db)
        self.credits_repo = UserCreditsRepository(db)
        self.payment_method_repo = UserPaymentMethodRepository(db)
        self.payment_service = PaymentService()
        self.email_service = EmailService(db)
    
    def start_subscription(
        self,
        user_id: int,
        plan_uuid: str,
        billing_cycle: str,
        payment_method_id: Optional[str] = None,
        user_payment_method_uuid: Optional[str] = None,
        stripe_customer_id: Optional[str] = None,
        metadata: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        Start a new subscription for a user.
        
        Args:
            user_id: User ID
            plan_uuid: Encoded plan UUID
            billing_cycle: Billing cycle (monthly or annual)
            payment_method_id: Payment method ID from payment gateway (optional if user_payment_method_uuid provided)
            user_payment_method_uuid: Encoded user payment method UUID (optional if payment_method_id provided)
            stripe_customer_id: Stripe customer ID (optional)
            metadata: Additional metadata (optional)
            
        Returns:
            Dict containing subscription creation result
        """
        try:
            user_payment_method_id = None
            saved_customer_id = None
            
            if user_payment_method_uuid:
                decoded_uuid = uuid_service.decode_uuid(user_payment_method_uuid)
                if not decoded_uuid:
                    return create_error_response(
                        "INVALID_ENCODED_UUID",
                        "Invalid user payment method UUID provided"
                    )
                
                user_payment_method = self.payment_method_repo.get_user_payment_method_by_uuid(decoded_uuid)
                if not user_payment_method:
                    return create_error_response(ERROR_USER_PAYMENT_METHOD_NOT_FOUND)
                
                if user_payment_method.deleted_at is not None:
                    return create_error_response(
                        ERROR_USER_PAYMENT_METHOD_NOT_FOUND,
                        "Payment method has been deleted"
                    )
                
                if user_payment_method.user_id != user_id:
                    return create_error_response(
                        "DATA_ACCESS_DENIED",
                        "Access denied: You can only use your own payment methods"
                    )
                
                payment_method_id = user_payment_method.payment_method_id
                user_payment_method_id = user_payment_method.id
                saved_customer_id = user_payment_method.customer_id
            elif payment_method_id:
                existing_payment_method = self.payment_method_repo.get_user_payment_method_by_payment_method_id(
                    user_id=user_id,
                    payment_method_id=payment_method_id,
                    provider_type=PaymentProvider.STRIPE.value
                )
                
                if existing_payment_method:
                    user_payment_method_id = existing_payment_method.id
                    saved_customer_id = existing_payment_method.customer_id
                else:
                    try:
                        payment_method_result = self.payment_service.get_payment_method(
                            provider=PaymentProvider.STRIPE,
                            payment_method_id=payment_method_id
                        )
                        
                        if not payment_method_result.get("success"):
                            logger.warning(f"Failed to retrieve payment method: {payment_method_result.get('error')}")
                        else:
                            card_name = payment_method_result.get("card_name")
                            last_4_digits = payment_method_result.get("last_4_digits")
                            saved_card_info = payment_method_result.get("saved_card_info", {})
                            
                            payment_method_data = UserPaymentMethodCreate(
                                user_id=user_id,
                                type=PaymentMethodType.CARD,
                                card_name=card_name,
                                last_4_digits=last_4_digits,
                                saved_card_info=saved_card_info,
                                payment_method_id=payment_method_id,
                                provider_type=PaymentProvider.STRIPE.value,
                                customer_id=None
                            )
                            
                            saved_payment_method = self.payment_method_repo.create_user_payment_method(payment_method_data)
                            user_payment_method_id = saved_payment_method.id
                    except Exception as e:
                        logger.warning(f"Failed to save payment method: {str(e)}")
            else:
                return create_error_response(
                    ERROR_INVALID_INPUT,
                    "Either payment_method_id or user_payment_method_uuid must be provided"
                )
            decoded_plan_uuid = uuid_service.decode_uuid(plan_uuid)
            if not decoded_plan_uuid:
                return create_error_response(
                    "INVALID_ENCODED_UUID",
                    "Invalid plan UUID provided"
                )
            
            plan = self.plan_repo.get_plan_by_uuid(decoded_plan_uuid)
            if not plan:
                return create_error_response(ERROR_SUBSCRIPTION_PLAN_NOT_FOUND)
            
            # Normalize billing_cycle to uppercase to match enum values
            billing_cycle = billing_cycle.upper()
            
            # Validate billing cycle
            if billing_cycle not in [BillingCycle.MONTHLY.value, BillingCycle.ANNUAL.value]:
                return create_error_response(
                    ERROR_INVALID_INPUT,
                    f"Invalid billing cycle: {billing_cycle}. Must be {BillingCycle.MONTHLY.value} or {BillingCycle.ANNUAL.value}"
                )
            
            existing_subscription = self.subscription_repo.get_active_subscription_by_user_id(user_id)
            
            # Check if existing subscription is free plan
            if existing_subscription:
                # If active subscription is free plan, mark it as PAUSED
                if existing_subscription.plan and existing_subscription.plan.name.lower() == "free":
                    existing_subscription.status = SubscriptionStatus.PAUSED.value
                    self.db.commit()
                    self.db.refresh(existing_subscription)
                else:
                    # For paid subscriptions, cancel the existing subscription to activate the new one
                    existing_subscription.status = SubscriptionStatus.CANCELED.value
                    existing_subscription.canceled_at = datetime.utcnow()
                    existing_subscription.cancel_at_period_end = True
                    self.db.commit()
                    self.db.refresh(existing_subscription)
                    
                    # Create history entry for cancellation
                    history_data = SubscriptionHistoryCreate(
                        user_id=existing_subscription.user_id,
                        subscription_id=existing_subscription.id,
                        plan_id=existing_subscription.plan_id,
                        action=SubscriptionAction.CANCELED.value,
                        old_plan_id=None,
                        billing_cycle=BillingCycle(existing_subscription.billing_cycle),
                        amount_paid=None
                    )
                    self.history_repo.create_history(history_data)
            
            most_recent = self.subscription_repo.get_most_recent_subscription_by_user_id(user_id)
            # Skip checking most_recent since we're handling active subscription cancellation above
            
            price = float(plan.monthly_price) if billing_cycle == BillingCycle.MONTHLY.value else float(plan.annual_price)
            
            current_time = datetime.utcnow()
            if billing_cycle == BillingCycle.MONTHLY.value:
                period_end = current_time + timedelta(days=30)
            else:
                period_end = current_time + timedelta(days=365)
            
            subscription_data = SubscriptionCreate(
                user_id=user_id,
                plan_id=plan.id,
                status=SubscriptionStatus.PENDING.value,
                billing_cycle=billing_cycle,
                current_period_start=current_time,
                current_period_end=period_end,
                cancel_at_period_end=False,
                canceled_at=None,
                stripe_subscription_id=None,
                stripe_customer_id=stripe_customer_id
            )
            
            db_subscription = self.subscription_repo.create_subscription(subscription_data)
            
            if saved_customer_id:
                stripe_customer_id = saved_customer_id
                db_subscription.stripe_customer_id = stripe_customer_id
                self.db.commit()
            elif not stripe_customer_id:
                customer_result = self.payment_service.create_customer(
                    provider=PaymentProvider.STRIPE,
                    email=metadata.get("user_email", "") if metadata else "",
                    name=metadata.get("user_name", "") if metadata else None,
                    metadata=metadata or {}
                )
                
                if not customer_result.get("success"):
                    db_subscription.status = SubscriptionStatus.FAILURE.value
                    self.db.commit()
                    return create_error_response(
                        ERROR_PAYMENT_FAILED,
                        f"Failed to create customer: {customer_result.get('error')}"
                    )
                
                stripe_customer_id = customer_result["customer_id"]
                db_subscription.stripe_customer_id = stripe_customer_id
                self.db.commit()
                
                if user_payment_method_id and not saved_customer_id:
                    try:
                        from app.schemas.user_payment_method import UserPaymentMethodUpdate
                        update_data = UserPaymentMethodUpdate()
                        update_data_dict = update_data.dict(exclude_unset=True)
                        update_data_dict["customer_id"] = stripe_customer_id
                        update_data = UserPaymentMethodUpdate(**update_data_dict)
                        self.payment_method_repo.update_user_payment_method(
                            payment_method_id=user_payment_method_id,
                            update_data=update_data
                        )
                    except Exception as e:
                        logger.warning(f"Failed to update payment method with customer_id: {str(e)}")
            
            attach_result = self.payment_service.attach_payment_method_to_customer(
                provider=PaymentProvider.STRIPE,
                payment_method_id=payment_method_id,
                customer_id=stripe_customer_id
            )
            
            if not attach_result.get("success"):
                db_subscription.status = SubscriptionStatus.FAILURE.value
                self.db.commit()
                return create_error_response(
                    ERROR_PAYMENT_FAILED,
                    f"Failed to attach payment method: {attach_result.get('error')}"
                )
            
            price_result = self.payment_service.stripe_service.create_price(
                amount=price,
                currency="usd",
                interval="month" if billing_cycle == BillingCycle.MONTHLY.value else "year",
                product_name=plan.name,
                metadata={"plan_uuid": plan.uuid, "billing_cycle": billing_cycle}
            )
            
            if not price_result.get("success"):
                db_subscription.status = SubscriptionStatus.FAILURE.value
                self.db.commit()
                return create_error_response(
                    ERROR_PAYMENT_FAILED,
                    f"Failed to create price: {price_result.get('error')}"
                )
            
            stripe_price_id = price_result["price_id"]
            
            subscription_metadata = {
                "user_id": str(user_id),
                "plan_id": str(plan.id),
                "plan_uuid": plan.uuid,
                **(metadata or {})
            }
            
            stripe_result = self.payment_service.create_subscription(
                provider=PaymentProvider.STRIPE,
                customer_id=stripe_customer_id,
                price_id=stripe_price_id,
                payment_method_id=payment_method_id,
                metadata=subscription_metadata
            )
            
            if not stripe_result.get("success"):
                db_subscription.status = SubscriptionStatus.FAILURE.value
                self.db.commit()
                
                self._send_subscription_email(
                    user_id=user_id,
                    subscription=db_subscription,
                    event_type="failure",
                    error_message=stripe_result.get("error")
                )
                
                return create_error_response(
                    ERROR_PAYMENT_FAILED,
                    f"Failed to create subscription: {stripe_result.get('error')}"
                )
            
            db_subscription.stripe_subscription_id = stripe_result["subscription_id"]
            db_subscription.status = SubscriptionStatus.ACTIVE.value
            db_subscription.current_period_start = stripe_result["current_period_start"]
            db_subscription.current_period_end = stripe_result["current_period_end"]
            self.db.commit()
            
            payment_data = PaymentCreate(
                user_id=user_id,
                subscription_id=db_subscription.id,
                amount=Decimal(str(price)),
                currency="USD",
                status=PaymentStatus.SUCCEEDED.value,
                payment_method=PaymentMethod.CARD.value,
                payment_provider_invoice_id=None,
                discount_applied=None,
                provider_type=PaymentProvider.STRIPE.value,
                provider_subscription_id=stripe_result["subscription_id"],
                provider_status="active",
                response_payload=stripe_result.get("subscription", {}),
                user_payment_method_id=user_payment_method_id
            )
            
            self.payment_repo.create_payment(payment_data)
            
            history_data = SubscriptionHistoryCreate(
                user_id=user_id,
                subscription_id=db_subscription.id,
                plan_id=plan.id,
                action=SubscriptionAction.CREATED.value,
                old_plan_id=None,
                billing_cycle=BillingCycle(billing_cycle),
                amount_paid=Decimal(str(price))
            )
            
            self.history_repo.create_history(history_data)
            
            self._create_user_credits_for_subscription(
                user_id=user_id,
                subscription_id=db_subscription.id,
                plan_id=plan.id
            )
            
            self._send_subscription_email(
                user_id=user_id,
                subscription=db_subscription,
                event_type="created"
            )
            
            from app.services.invoice_service import InvoiceService
            invoice_service = InvoiceService(self.db)
            payments = self.payment_repo.get_payments_by_subscription_id(db_subscription.id)
            payment_id = payments[0].id if payments else None
            invoice_result = invoice_service.create_invoice_for_subscription(
                subscription_id=db_subscription.id,
                payment_id=payment_id
            )
            
            if not invoice_result.get("success"):
                logger.warning(f"Failed to create invoice for subscription {db_subscription.id}: {invoice_result.get('error_message')}")
            
            return {
                "success": True,
                "data": SubscriptionResponse(**db_subscription.to_dict()),
                "message": "Subscription created successfully"
            }
            
        except Exception as e:
            logger.error(f"Error starting subscription: {str(e)}")
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to start subscription: {str(e)}"
            )
    
    def cancel_subscription(self, subscription_uuid: str, user_id: Optional[int] = None) -> Dict[str, Any]:
        """
        Cancel a subscription.
        
        If the subscription period has not ended, mark it as FUTURE_COMPLETE so the user
        can complete their current plan duration. When the period ends, the subscription
        status will be changed to CANCELED by the cron job.
        
        Args:
            subscription_uuid: Encoded subscription UUID
            user_id: User ID (optional, for ownership verification)
            
        Returns:
            Dict containing cancellation result
        """
        try:
            decoded_uuid = uuid_service.decode_uuid(subscription_uuid)
            if not decoded_uuid:
                return create_error_response(
                    "INVALID_ENCODED_UUID",
                    "Invalid subscription UUID provided"
                )
            
            subscription = self.subscription_repo.get_subscription_by_uuid(decoded_uuid)
            if not subscription:
                return create_error_response(ERROR_SUBSCRIPTION_NOT_FOUND)
            
            if user_id and subscription.user_id != user_id:
                return create_error_response(
                    "DATA_ACCESS_DENIED",
                    "Access denied: You can only cancel your own subscription"
                )
            
            if subscription.status != SubscriptionStatus.ACTIVE.value:
                return create_error_response(
                    "INVALID_SUBSCRIPTION_STATUS",
                    f"Cannot cancel subscription with status: {subscription.status}",
                    additional_data={
                        "subscription": subscription.to_dict()
                    }
                )
            if subscription.stripe_subscription_id:
                cancel_result = self.payment_service.cancel_subscription(
                    provider=PaymentProvider.STRIPE,
                    subscription_id=subscription.stripe_subscription_id,
                    cancel_at_period_end=True
                )
                if not cancel_result.get("success"):
                    return create_error_response(
                        ERROR_PAYMENT_FAILED,
                        f"Failed to cancel subscription: {cancel_result.get('error')}"
                    )
            
            from datetime import timezone
            current_time = datetime.now(timezone.utc)
            
            if subscription.current_period_end <= current_time:
                subscription.status = SubscriptionStatus.CANCELED.value
                subscription.canceled_at = current_time
                subscription.cancel_at_period_end = True
            else:
                subscription.status = SubscriptionStatus.FUTURE_COMPLETE.value
                subscription.canceled_at = current_time
                subscription.cancel_at_period_end = True
            
            self.db.commit()
            
            history_data = SubscriptionHistoryCreate(
                user_id=subscription.user_id,
                subscription_id=subscription.id,
                plan_id=subscription.plan_id,
                action=SubscriptionAction.CANCELED.value,
                old_plan_id=None,
                billing_cycle=BillingCycle(subscription.billing_cycle),
                amount_paid=None
            )
            
            self.history_repo.create_history(history_data)
            
            if subscription.status == SubscriptionStatus.FUTURE_COMPLETE.value:
                logger.info(f"Subscription {subscription.id} marked as FUTURE_COMPLETE. User can complete current plan duration.")
            else:
                logger.info(f"Subscription {subscription.id} marked as CANCELED. Current period has ended.")
                
                self.credits_repo.soft_delete_all_user_credits(subscription.user_id)
                
                free_plan = self.plan_repo.get_plan_by_name("Free")
                if free_plan:
                    free_subscription = self.subscription_repo.get_free_plan_subscription_by_user_id(subscription.user_id)
                    if free_subscription:
                        free_subscription.status = SubscriptionStatus.ACTIVE.value
                        self.db.commit()
                        self.db.refresh(free_subscription)
                    else:
                        current_period_end = datetime.utcnow()
                        free_subscription_data = SubscriptionCreate(
                            user_id=subscription.user_id,
                            plan_id=free_plan.id,
                            status=SubscriptionStatus.ACTIVE.value,
                            billing_cycle=BillingCycle.MONTHLY.value,
                            current_period_start=current_period_end,
                            current_period_end=current_period_end + timedelta(days=365),
                            cancel_at_period_end=False,
                            canceled_at=None,
                            stripe_subscription_id=None,
                            stripe_customer_id=None
                        )
                        free_subscription = self.subscription_repo.create_subscription(free_subscription_data)
                    
                    from app.models.user_credits import UserCredits
                    
                    existing_free_credits = self.db.query(UserCredits).filter(
                        UserCredits.user_id == subscription.user_id,
                        UserCredits.subscription_id == free_subscription.id
                    ).first()
                    
                    if existing_free_credits:
                        existing_free_credits.deleted_at = None
                        self.db.commit()
                        self.db.refresh(existing_free_credits)
                        logger.info(f"Restored user credits for free plan: user_id={subscription.user_id}")
                    else:
                        credits_per_month = int(free_plan.credits_per_month) if free_plan.credits_per_month else 0
                        free_credits_data = UserCreditsCreate(
                            user_id=subscription.user_id,
                            subscription_id=free_subscription.id,
                            credits_available=float(credits_per_month),
                            credits_used=0.0
                        )
                        self.credits_repo.create_credits(free_credits_data)
                        logger.info(f"Created user credits for free plan: user_id={subscription.user_id}")
                
                self._send_subscription_email(
                    user_id=subscription.user_id,
                    subscription=subscription,
                    event_type="canceled"
                )
            
            return {
                "success": True,
                "data": SubscriptionResponse(**subscription.to_dict()),
                "message": "Subscription canceled successfully"
            }
            
        except Exception as e:
            logger.error(f"Error canceling subscription: {str(e)}")
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to cancel subscription: {str(e)}"
            )
    
    def pause_subscription(self, subscription_uuid: str, user_id: Optional[int] = None) -> Dict[str, Any]:
        """
        Pause a subscription.
        
        Args:
            subscription_uuid: Encoded subscription UUID
            user_id: User ID (optional, for ownership verification)
            
        Returns:
            Dict containing pause result
        """
        try:
            decoded_uuid = uuid_service.decode_uuid(subscription_uuid)
            if not decoded_uuid:
                return create_error_response(
                    "INVALID_ENCODED_UUID",
                    "Invalid subscription UUID provided"
                )
            
            subscription = self.subscription_repo.get_subscription_by_uuid(decoded_uuid)
            if not subscription:
                return create_error_response(ERROR_SUBSCRIPTION_NOT_FOUND)
            
            if user_id and subscription.user_id != user_id:
                return create_error_response(
                    "DATA_ACCESS_DENIED",
                    "Access denied: You can only pause your own subscription"
                )
            
            if subscription.status != SubscriptionStatus.ACTIVE.value:
                return create_error_response(
                    "INVALID_SUBSCRIPTION_STATUS",
                    f"Cannot pause subscription with status: {subscription.status}"
                )
            
            if subscription.stripe_subscription_id:
                pause_result = self.payment_service.pause_subscription(
                    provider=PaymentProvider.STRIPE,
                    subscription_id=subscription.stripe_subscription_id
                )
                
                if not pause_result.get("success"):
                    return create_error_response(
                        ERROR_PAYMENT_FAILED,
                        f"Failed to pause subscription: {pause_result.get('error')}"
                    )
            
            subscription.status = SubscriptionStatus.PAUSED.value
            self.db.commit()
            
            self._send_subscription_email(
                user_id=subscription.user_id,
                subscription=subscription,
                event_type="paused"
            )
            
            return {
                "success": True,
                "data": SubscriptionResponse(**subscription.to_dict()),
                "message": "Subscription paused successfully"
            }
            
        except Exception as e:
            logger.error(f"Error pausing subscription: {str(e)}")
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to pause subscription: {str(e)}"
            )
    
    def resume_subscription(self, subscription_uuid: str, user_id: Optional[int] = None) -> Dict[str, Any]:
        """
        Resume a paused subscription.
        
        Args:
            subscription_uuid: Encoded subscription UUID
            user_id: User ID (optional, for ownership verification)
            
        Returns:
            Dict containing resume result
        """
        try:
            decoded_uuid = uuid_service.decode_uuid(subscription_uuid)
            if not decoded_uuid:
                return create_error_response(
                    "INVALID_ENCODED_UUID",
                    "Invalid subscription UUID provided"
                )
            
            subscription = self.subscription_repo.get_subscription_by_uuid(decoded_uuid)
            if not subscription:
                return create_error_response(ERROR_SUBSCRIPTION_NOT_FOUND)
            
            if user_id and subscription.user_id != user_id:
                return create_error_response(
                    "DATA_ACCESS_DENIED",
                    "Access denied: You can only resume your own subscription"
                )
            
            if subscription.status != SubscriptionStatus.PAUSED.value:
                return create_error_response(
                    "INVALID_SUBSCRIPTION_STATUS",
                    f"Cannot resume subscription with status: {subscription.status}"
                )
            
            if subscription.stripe_subscription_id:
                resume_result = self.payment_service.resume_subscription(
                    provider=PaymentProvider.STRIPE,
                    subscription_id=subscription.stripe_subscription_id
                )
                
                if not resume_result.get("success"):
                    return create_error_response(
                        ERROR_PAYMENT_FAILED,
                        f"Failed to resume subscription: {resume_result.get('error')}"
                    )
            
            subscription.status = SubscriptionStatus.ACTIVE.value
            self.db.commit()
            
            self._send_subscription_email(
                user_id=subscription.user_id,
                subscription=subscription,
                event_type="resumed"
            )
            
            return {
                "success": True,
                "data": SubscriptionResponse(**subscription.to_dict()),
                "message": "Subscription resumed successfully"
            }
            
        except Exception as e:
            logger.error(f"Error resuming subscription: {str(e)}")
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to resume subscription: {str(e)}"
            )
    
    def upgrade_subscription(
        self,
        subscription_uuid: str,
        new_plan_uuid: str,
        user_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Upgrade a subscription to a higher tier plan.
        
        Args:
            subscription_uuid: Encoded subscription UUID
            new_plan_uuid: Encoded new plan UUID
            user_id: User ID (optional, for ownership verification)
            
        Returns:
            Dict containing upgrade result
        """
        try:
            decoded_sub_uuid = uuid_service.decode_uuid(subscription_uuid)
            decoded_plan_uuid = uuid_service.decode_uuid(new_plan_uuid)
            
            if not decoded_sub_uuid or not decoded_plan_uuid:
                return create_error_response(
                    "INVALID_ENCODED_UUID",
                    "Invalid UUID provided"
                )
            
            subscription = self.subscription_repo.get_subscription_by_uuid(decoded_sub_uuid)
            if not subscription:
                return create_error_response(ERROR_SUBSCRIPTION_NOT_FOUND)
            
            if user_id and subscription.user_id != user_id:
                return create_error_response(
                    "DATA_ACCESS_DENIED",
                    "Access denied: You can only upgrade your own subscription"
                )
            
            if subscription.status != SubscriptionStatus.ACTIVE.value:
                return create_error_response(
                    "INVALID_SUBSCRIPTION_STATUS",
                    f"Cannot upgrade subscription with status: {subscription.status}"
                )
            
            new_plan = self.plan_repo.get_plan_by_uuid(decoded_plan_uuid)
            if not new_plan:
                return create_error_response(ERROR_SUBSCRIPTION_PLAN_NOT_FOUND)
            
            old_plan_id = subscription.plan_id
            
            price = float(new_plan.monthly_price) if subscription.billing_cycle == BillingCycle.MONTHLY.value else float(new_plan.annual_price)
            
            if subscription.stripe_subscription_id:
                price_result = self.payment_service.stripe_service.create_price(
                    amount=price,
                    currency="usd",
                    interval="month" if subscription.billing_cycle == BillingCycle.MONTHLY.value else "year",
                    product_name=new_plan.name,
                    metadata={"plan_uuid": new_plan.uuid, "billing_cycle": subscription.billing_cycle}
                )
                
                if not price_result.get("success"):
                    return create_error_response(
                        ERROR_PAYMENT_FAILED,
                        f"Failed to create price: {price_result.get('error')}"
                    )
                
                update_result = self.payment_service.update_subscription(
                    provider=PaymentProvider.STRIPE,
                    subscription_id=subscription.stripe_subscription_id,
                    price_id=price_result["price_id"]
                )
                
                if not update_result.get("success"):
                    return create_error_response(
                        ERROR_PAYMENT_FAILED,
                        f"Failed to update subscription: {update_result.get('error')}"
                    )
            
            subscription.plan_id = new_plan.id
            self.db.commit()
            
            history_data = SubscriptionHistoryCreate(
                user_id=subscription.user_id,
                subscription_id=subscription.id,
                plan_id=new_plan.id,
                action=SubscriptionAction.UPGRADED.value,
                old_plan_id=old_plan_id,
                billing_cycle=BillingCycle(subscription.billing_cycle),
                amount_paid=Decimal(str(price))
            )
            
            self.history_repo.create_history(history_data)
            
            self._send_subscription_email(
                user_id=subscription.user_id,
                subscription=subscription,
                event_type="upgraded",
                old_plan_id=old_plan_id
            )
            
            return {
                "success": True,
                "data": SubscriptionResponse(**subscription.to_dict()),
                "message": "Subscription upgraded successfully"
            }
            
        except Exception as e:
            logger.error(f"Error upgrading subscription: {str(e)}")
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to upgrade subscription: {str(e)}"
            )
    
    def downgrade_subscription(
        self,
        subscription_uuid: str,
        new_plan_uuid: str,
        user_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Downgrade a subscription to a lower tier plan.
        
        Args:
            subscription_uuid: Encoded subscription UUID
            new_plan_uuid: Encoded new plan UUID
            user_id: User ID (optional, for ownership verification)
            
        Returns:
            Dict containing downgrade result
        """
        try:
            decoded_sub_uuid = uuid_service.decode_uuid(subscription_uuid)
            decoded_plan_uuid = uuid_service.decode_uuid(new_plan_uuid)
            
            if not decoded_sub_uuid or not decoded_plan_uuid:
                return create_error_response(
                    "INVALID_ENCODED_UUID",
                    "Invalid UUID provided"
                )
            
            subscription = self.subscription_repo.get_subscription_by_uuid(decoded_sub_uuid)
            if not subscription:
                return create_error_response(ERROR_SUBSCRIPTION_NOT_FOUND)
            
            if user_id and subscription.user_id != user_id:
                return create_error_response(
                    "DATA_ACCESS_DENIED",
                    "Access denied: You can only downgrade your own subscription"
                )
            
            if subscription.status != SubscriptionStatus.ACTIVE.value:
                return create_error_response(
                    "INVALID_SUBSCRIPTION_STATUS",
                    f"Cannot downgrade subscription with status: {subscription.status}"
                )
            
            new_plan = self.plan_repo.get_plan_by_uuid(decoded_plan_uuid)
            if not new_plan:
                return create_error_response(ERROR_SUBSCRIPTION_PLAN_NOT_FOUND)
            
            old_plan_id = subscription.plan_id
            
            price = float(new_plan.monthly_price) if subscription.billing_cycle == BillingCycle.MONTHLY.value else float(new_plan.annual_price)
            
            if subscription.stripe_subscription_id:
                price_result = self.payment_service.stripe_service.create_price(
                    amount=price,
                    currency="usd",
                    interval="month" if subscription.billing_cycle == BillingCycle.MONTHLY.value else "year",
                    product_name=new_plan.name,
                    metadata={"plan_uuid": new_plan.uuid, "billing_cycle": subscription.billing_cycle}
                )
                
                if not price_result.get("success"):
                    return create_error_response(
                        ERROR_PAYMENT_FAILED,
                        f"Failed to create price: {price_result.get('error')}"
                    )
                
                update_result = self.payment_service.update_subscription(
                    provider=PaymentProvider.STRIPE,
                    subscription_id=subscription.stripe_subscription_id,
                    price_id=price_result["price_id"]
                )
                
                if not update_result.get("success"):
                    return create_error_response(
                        ERROR_PAYMENT_FAILED,
                        f"Failed to update subscription: {update_result.get('error')}"
                    )
            
            subscription.plan_id = new_plan.id
            self.db.commit()
            
            history_data = SubscriptionHistoryCreate(
                user_id=subscription.user_id,
                subscription_id=subscription.id,
                plan_id=new_plan.id,
                action=SubscriptionAction.DOWNGRADED.value,
                old_plan_id=old_plan_id,
                billing_cycle=BillingCycle(subscription.billing_cycle),
                amount_paid=Decimal(str(price))
            )
            
            self.history_repo.create_history(history_data)
            
            self._send_subscription_email(
                user_id=subscription.user_id,
                subscription=subscription,
                event_type="downgraded",
                old_plan_id=old_plan_id
            )
            
            return {
                "success": True,
                "data": SubscriptionResponse(**subscription.to_dict()),
                "message": "Subscription downgraded successfully"
            }
            
        except Exception as e:
            logger.error(f"Error downgrading subscription: {str(e)}")
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to downgrade subscription: {str(e)}"
            )
    
    def get_active_subscription(self, user_id: int) -> Dict[str, Any]:
        """
        Get active or future-complete subscription for a user.
        
        Returns ACTIVE subscription if available, otherwise returns FUTURE_COMPLETE subscription.
        FUTURE_COMPLETE subscriptions are marked for cancellation at the end of their period.
        
        Args:
            user_id: User ID
            
        Returns:
            Dict containing active subscription or error
        """
        try:
            subscription = self.subscription_repo.get_active_subscription_by_user_id(user_id)
            
            if not subscription:
                subscription = self.subscription_repo.get_future_complete_subscription_by_user_id(user_id)
            
            if not subscription:
                return create_error_response(
                    ERROR_SUBSCRIPTION_NOT_FOUND,
                    "No active subscription found"
                )
            
            plan = self.plan_repo.get_plan_by_id(subscription.plan_id)
            
            subscription_dict = SubscriptionResponse(**subscription.to_dict()).model_dump()
            if plan:
                subscription_dict["plan"] = SubscriptionPlanResponse(**plan.to_dict())
            
            return {
                "success": True,
                "data": subscription_dict,
                "message": "Active subscription retrieved successfully"
            }
            
        except Exception as e:
            logger.error(f"Error getting active subscription: {str(e)}")
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to get active subscription: {str(e)}"
            )
    
    def _create_user_credits_for_subscription(
        self,
        user_id: int,
        subscription_id: int,
        plan_id: int
    ) -> None:
        """
        Create user credits for a subscription.
        
        This method:
        1. Soft deletes all existing active user credits for the user
        2. Creates a new user credits record linked to the subscription
        3. Sets credits_available from the subscription plan's credits_per_month
        4. Sets credits_used to 0
        
        Args:
            user_id: User ID
            subscription_id: Subscription ID
            plan_id: Subscription plan ID
        """
        try:
            self.credits_repo.soft_delete_all_user_credits(user_id)
            
            plan = self.plan_repo.get_plan_by_id(plan_id)
            if not plan:
                logger.error(f"Plan not found for plan_id: {plan_id}")
                return
            
            credits_per_month = int(plan.credits_per_month) if plan.credits_per_month else 0
            
            credits_data = UserCreditsCreate(
                user_id=user_id,
                subscription_id=subscription_id,
                credits_available=float(credits_per_month),
                credits_used=0.0
            )
            
            self.credits_repo.create_credits(credits_data)
            logger.info(f"Created user credits for user_id: {user_id}, subscription_id: {subscription_id}")
        except Exception as e:
            logger.error(f"Error creating user credits for subscription: {str(e)}")

    def _send_subscription_email(
        self,
        user_id: int,
        subscription: Any,
        event_type: str,
        error_message: Optional[str] = None,
        old_plan_id: Optional[int] = None
    ) -> None:
        """
        Send subscription-related email to user.
        
        Args:
            user_id: User ID
            subscription: Subscription object
            event_type: Type of event (created, canceled, paused, resumed, upgraded, downgraded, failure)
            error_message: Error message (optional)
            old_plan_id: Old plan ID for upgrade/downgrade (optional)
        """
        try:
            from app.repositories.user_repository import UserRepository
            user_repo = UserRepository(self.db)
            user = user_repo.get_user_by_id(user_id)
            
            if not user:
                logger.warning(f"User not found for email: {user_id}")
                return
            
            plan = self.plan_repo.get_plan_by_id(subscription.plan_id)
            plan_name = plan.name if plan else "Unknown Plan"
            
            subject = f"Subscription {event_type.title()} - {plan_name}"
            
            if event_type == "created":
                subject = f"Welcome! Your {plan_name} subscription is active"
                template_name = "subscription_created"
            elif event_type == "canceled":
                subject = f"Your {plan_name} subscription has been canceled"
                template_name = "subscription_canceled"
            elif event_type == "paused":
                subject = f"Your {plan_name} subscription has been paused"
                template_name = "subscription_paused"
            elif event_type == "resumed":
                subject = f"Your {plan_name} subscription has been resumed"
                template_name = "subscription_resumed"
            elif event_type == "upgraded":
                subject = f"Your subscription has been upgraded to {plan_name}"
                template_name = "subscription_upgraded"
            elif event_type == "downgraded":
                subject = f"Your subscription has been downgraded to {plan_name}"
                template_name = "subscription_downgraded"
            elif event_type == "failure":
                subject = f"Subscription creation failed - {plan_name}"
                template_name = "subscription_failed"
            elif event_type == "renewal_success":
                subject = f"Your {plan_name} subscription has been renewed"
                template_name = "subscription_renewal_success"
            elif event_type == "renewal_failure":
                subject = f"Payment failed for your {plan_name} subscription"
                template_name = "subscription_renewal_failure"
            else:
                logger.warning(f"Unknown subscription event type: {event_type}")
                return
            
            from app.services.subscription_email_service import get_subscription_email_template
            
            card_last_4_digits = None
            payment_amount = None
            if hasattr(subscription, 'id'):
                payments = self.payment_repo.get_payments_by_subscription_id(subscription.id)
                if payments:
                    payment = payments[0]
                    if payment.user_payment_method_id:
                        user_payment_method = self.payment_method_repo.get_user_payment_method_by_id(
                            payment.user_payment_method_id
                        )
                        if user_payment_method:
                            card_last_4_digits = user_payment_method.last_4_digits
                    if payment.amount:
                        payment_amount = float(payment.amount)
            
            email_content = get_subscription_email_template(
                template_name=template_name,
                user_name=user.first_name or user.email,
                plan_name=plan_name,
                subscription=subscription,
                error_message=error_message,
                old_plan_id=old_plan_id,
                card_last_4_digits=card_last_4_digits,
                payment_amount=payment_amount
            )
            
            self.email_service.send_email(
                to_email=user.email,
                subject=subject,
                message=email_content
            )
            
        except Exception as e:
            logger.error(f"Error sending subscription email: {str(e)}")



