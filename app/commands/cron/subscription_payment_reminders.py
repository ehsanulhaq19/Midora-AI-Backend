"""
Subscription Payment Reminders Cron Job
Sends payment reminder emails to users whose subscriptions are expiring soon
"""

import logging
from sqlalchemy.orm import Session
from app.core.database import SessionLocal
from app.repositories.subscription_repository import SubscriptionRepository
from app.repositories.subscription_plan_repository import SubscriptionPlanRepository
from app.repositories.user_repository import UserRepository
from app.services.email_service import EmailService
from app.services.subscription_email_service import get_subscription_email_template
from app.models.subscription import BillingCycle

logger = logging.getLogger(__name__)


def subscription_payment_reminders_command():
    """
    Send payment reminder emails to users whose subscriptions are expiring in 7, 3, or 1 days.
    
    Skips subscriptions with FUTURE_COMPLETE status as they are marked for cancellation.
    """
    try:
        db = SessionLocal()
        subscription_repo = SubscriptionRepository(db)
        plan_repo = SubscriptionPlanRepository(db)
        user_repo = UserRepository(db)
        email_service = EmailService(db)
        
        from app.models.subscription import SubscriptionStatus
        
        reminder_days = [7, 3, 1]
        total_sent = 0
        
        for days in reminder_days:
            subscriptions = subscription_repo.get_subscriptions_expiring_in_days(days)
            
            for subscription in subscriptions:
                if subscription.status == SubscriptionStatus.FUTURE_COMPLETE.value:
                    logger.info(f"Skipping payment reminder for FUTURE_COMPLETE subscription {subscription.id}")
                    continue
                try:
                    user = user_repo.get_user_by_id(subscription.user_id)
                    if not user:
                        logger.warning(f"User not found for subscription: {subscription.id}")
                        continue
                    
                    plan = plan_repo.get_plan_by_id(subscription.plan_id)
                    if not plan:
                        logger.warning(f"Plan not found for subscription: {subscription.id}")
                        continue
                    
                    plan_name = plan.name
                    
                    def safe_float(value):
                        """Safely convert value to float, defaulting to 0.0 if None or invalid."""
                        if value is None:
                            return 0.0
                        try:
                            return float(value)
                        except (ValueError, TypeError):
                            return 0.0
                    
                    is_free_plan = False
                    if subscription.billing_cycle == BillingCycle.MONTHLY:
                        monthly_price = safe_float(plan.monthly_price)
                        if monthly_price == 0.0:
                            is_free_plan = True
                    elif subscription.billing_cycle == BillingCycle.ANNUAL:
                        annual_price = safe_float(plan.annual_price)
                        if annual_price == 0.0:
                            is_free_plan = True
                    
                    if is_free_plan:
                        logger.info(f"Skipping payment reminder for free plan subscription {subscription.id} (user {user.id})")
                        continue
                    
                    from datetime import datetime, date
                    period_end = subscription.current_period_end
                    if isinstance(period_end, datetime):
                        period_end = period_end.date()
                    
                    email_content = get_subscription_email_template(
                        template_name="payment_reminder",
                        user_name=user.first_name or user.email,
                        plan_name=plan_name,
                        subscription=type('obj', (object,), {
                            'billing_cycle': subscription.billing_cycle,
                            'current_period_start': subscription.current_period_start,
                            'current_period_end': period_end,
                            'days_remaining': str(days) if days > 1 else "1"
                        })()
                    )
                    
                    subject = f"Payment Reminder: Your {plan_name} subscription renews in {days} day{'s' if days > 1 else ''}"
                    
                    email_service.send_email(
                        to_email=user.email,
                        subject=subject,
                        message=email_content
                    )
                    
                    total_sent += 1
                    logger.info(f"Payment reminder sent to user {user.id} for subscription {subscription.id} ({days} days remaining)")
                    
                except Exception as e:
                    logger.error(f"Error sending payment reminder for subscription {subscription.id}: {str(e)}")
                    continue
        
        logger.info(f"Payment reminder emails sent: {total_sent}")
        
    except Exception as e:
        logger.error(f"Error in subscription payment reminders command: {str(e)}")
    finally:
        db.close()

