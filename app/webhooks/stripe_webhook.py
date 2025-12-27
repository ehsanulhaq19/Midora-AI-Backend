from fastapi import APIRouter, Request, HTTPException, Header, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.subscription_checkout_service import SubscriptionCheckoutService
from app.services.invoice_service import InvoiceService
from app.repositories.subscription_repository import SubscriptionRepository
from app.repositories.payment_repository import PaymentRepository
from app.repositories.subscription_history_repository import SubscriptionHistoryRepository
from app.repositories.subscription_plan_repository import SubscriptionPlanRepository
from app.repositories.user_credits_repository import UserCreditsRepository
from app.schemas.user_credits import UserCreditsCreate
from app.models.subscription import SubscriptionStatus
from app.models.payment import PaymentStatus, PaymentProvider, PaymentMethod
from app.models.subscription_history import SubscriptionAction
from app.schemas.payment import PaymentCreate
from app.schemas.subscription_history import SubscriptionHistoryCreate
from app.schemas.subscription import SubscriptionUpdate
from app.core.config import settings
from app.utils.response_handler import create_error_response
import stripe
import logging
import json

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/stripe", summary="Stripe webhook endpoint")
async def stripe_webhook(
    request: Request,
    db: Session = Depends(get_db),
    stripe_signature: str = Header(None, alias="stripe-signature")
):
    """
    Handle Stripe webhook events.
    
    This endpoint processes Stripe webhook events related to subscriptions
    and updates the local database accordingly.
    
    Args:
        request: FastAPI request object
        db: Database session
        stripe_signature: Stripe signature header for webhook verification
        
    Returns:
        Dict containing webhook processing result
    """
    try:
        payload = await request.body()
        
        if not settings.stripe_webhook_secret:
            logger.warning("Stripe webhook secret not configured, skipping signature verification")
            event = json.loads(payload)
        else:
            try:
                event = stripe.Webhook.construct_event(
                    payload, stripe_signature, settings.stripe_webhook_secret
                )
            except ValueError as e:
                logger.error(f"Invalid payload: {str(e)}")
                raise HTTPException(status_code=400, detail="Invalid payload")
            except stripe.error.SignatureVerificationError as e:
                logger.error(f"Invalid signature: {str(e)}")
                raise HTTPException(status_code=400, detail="Invalid signature")
        
        event_type = event.get("type")
        data = event.get("data", {})
        event_object = data.get("object", {})
        
        subscription_repo = SubscriptionRepository(db)
        payment_repo = PaymentRepository(db)
        history_repo = SubscriptionHistoryRepository(db)
        plan_repo = SubscriptionPlanRepository(db)
        credits_repo = UserCreditsRepository(db)
        checkout_service = SubscriptionCheckoutService(db)
        
        if event_type == "customer.subscription.created":
            stripe_subscription_id = event_object.get("id")
            subscription = subscription_repo.get_subscription_by_stripe_id(stripe_subscription_id)
            
            if subscription:
                subscription.status = SubscriptionStatus.ACTIVE.value
                db.commit()
                logger.info(f"Subscription activated: {subscription.id}")
        
        elif event_type == "customer.subscription.updated":
            stripe_subscription_id = event_object.get("id")
            subscription = subscription_repo.get_subscription_by_stripe_id(stripe_subscription_id)
            
            if subscription:
                stripe_status = event_object.get("status")
                
                status_mapping = {
                    "active": SubscriptionStatus.ACTIVE.value,
                    "canceled": SubscriptionStatus.CANCELED.value,
                    "past_due": SubscriptionStatus.PAST_DUE.value,
                    "trialing": SubscriptionStatus.TRIALING.value,
                    "paused": SubscriptionStatus.PAUSED.value
                }
                
                if stripe_status in status_mapping:
                    subscription.status = status_mapping[stripe_status]
                    from datetime import datetime
                    if event_object.get("current_period_start"):
                        from datetime import timezone
                        subscription.current_period_start = datetime.fromtimestamp(event_object["current_period_start"], tz=timezone.utc)
                    if event_object.get("current_period_end"):
                        from datetime import timezone
                        subscription.current_period_end = datetime.fromtimestamp(event_object["current_period_end"], tz=timezone.utc)
                    subscription.cancel_at_period_end = event_object.get("cancel_at_period_end", False)
                    
                    if stripe_status == "canceled":
                        subscription.canceled_at = event_object.get("canceled_at")
                    
                    db.commit()
                    logger.info(f"Subscription updated: {subscription.id}, status: {stripe_status}")
        
        elif event_type == "customer.subscription.deleted":
            stripe_subscription_id = event_object.get("id")
            subscription = subscription_repo.get_subscription_by_stripe_id(stripe_subscription_id)
            
            if subscription:
                subscription.status = SubscriptionStatus.CANCELED.value
                from datetime import datetime
                if event_object.get("canceled_at"):
                    from datetime import timezone
                    subscription.canceled_at = datetime.fromtimestamp(event_object["canceled_at"], tz=timezone.utc)
                db.commit()
                logger.info(f"Subscription deleted: {subscription.id}")
        
        elif event_type == "invoice.payment_succeeded":
            stripe_subscription_id = event_object.get("subscription")
            invoice_id = event_object.get("id")
            amount_paid = float(event_object.get("amount_paid", 0)) / 100
            
            subscription = subscription_repo.get_subscription_by_stripe_id(stripe_subscription_id)
            
            if subscription:
                subscription.status = SubscriptionStatus.ACTIVE.value
                from datetime import datetime
                if event_object.get("period_start"):
                    from datetime import timezone
                    subscription.current_period_start = datetime.fromtimestamp(event_object["period_start"], tz=timezone.utc)
                if event_object.get("period_end"):
                    from datetime import timezone
                    subscription.current_period_end = datetime.fromtimestamp(event_object["period_end"], tz=timezone.utc)
                db.commit()
                
                payment_data = PaymentCreate(
                    user_id=subscription.user_id,
                    subscription_id=subscription.id,
                    amount=amount_paid,
                    currency=event_object.get("currency", "usd").upper(),
                    status=PaymentStatus.SUCCEEDED.value,
                    payment_method=PaymentMethod.CARD.value,
                    payment_provider_invoice_id=invoice_id,
                    discount_applied=None,
                    provider_type=PaymentProvider.STRIPE.value,
                    provider_subscription_id=stripe_subscription_id,
                    provider_status="succeeded",
                    response_payload=event_object
                )
                
                payment = payment_repo.create_payment(payment_data)
                
                history_data = SubscriptionHistoryCreate(
                    user_id=subscription.user_id,
                    subscription_id=subscription.id,
                    plan_id=subscription.plan_id,
                    action=SubscriptionAction.RENEWED.value,
                    old_plan_id=None,
                    billing_cycle=subscription.billing_cycle,
                    amount_paid=amount_paid
                )
                
                history_repo.create_history(history_data)
                
                # Update user credits on subscription renewal
                credits_repo.soft_delete_all_user_credits(subscription.user_id)
                
                # Get subscription plan
                plan = plan_repo.get_plan_by_id(subscription.plan_id)
                if plan:
                    credits_per_month = int(plan.credits_per_month) if plan.credits_per_month else 0
                    credits_data = UserCreditsCreate(
                        user_id=subscription.user_id,
                        subscription_id=subscription.id,
                        credits_available=float(credits_per_month),
                        credits_used=0.0
                    )
                    credits_repo.create_credits(credits_data)
                    logger.info(f"Created user credits for subscription renewal: user_id={subscription.user_id}, subscription_id={subscription.id}")
                
                checkout_service._send_subscription_email(
                    user_id=subscription.user_id,
                    subscription=subscription,
                    event_type="renewal_success"
                )
                
                invoice_service = InvoiceService(db)
                invoice_result = invoice_service.create_invoice_for_subscription(
                    subscription_id=subscription.id,
                    payment_id=payment.id
                )
                
                if invoice_result.get("success"):
                    logger.info(f"Invoice created successfully for subscription: {subscription.id}")
                else:
                    logger.error(f"Failed to create invoice for subscription {subscription.id}: {invoice_result.get('error_message', 'Unknown error')}")
                
                logger.info(f"Subscription renewal successful: {subscription.id}")
        
        elif event_type == "invoice.payment_failed":
            stripe_subscription_id = event_object.get("subscription")
            invoice_id = event_object.get("id")
            amount_due = float(event_object.get("amount_due", 0)) / 100
            
            subscription = subscription_repo.get_subscription_by_stripe_id(stripe_subscription_id)
            
            if subscription:
                subscription.status = SubscriptionStatus.PAST_DUE.value
                db.commit()
                
                payment_data = PaymentCreate(
                    user_id=subscription.user_id,
                    subscription_id=subscription.id,
                    amount=amount_due,
                    currency=event_object.get("currency", "usd").upper(),
                    status=PaymentStatus.FAILED.value,
                    payment_method=PaymentMethod.CARD.value,
                    payment_provider_invoice_id=invoice_id,
                    discount_applied=None,
                    provider_type=PaymentProvider.STRIPE.value,
                    provider_subscription_id=stripe_subscription_id,
                    provider_status="failed",
                    response_payload=event_object
                )
                
                payment_repo.create_payment(payment_data)
                
                checkout_service._send_subscription_email(
                    user_id=subscription.user_id,
                    subscription=subscription,
                    event_type="renewal_failure"
                )
                
                logger.info(f"Subscription renewal failed: {subscription.id}")
        
        return {"success": True, "message": "Webhook processed successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing Stripe webhook: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Webhook processing failed: {str(e)}"
        )

