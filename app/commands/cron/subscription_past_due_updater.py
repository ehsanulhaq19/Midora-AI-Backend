"""
Subscription Past Due Updater Cron Job
Updates subscription status to past_due for subscriptions whose period has ended
"""

import logging
from sqlalchemy.orm import Session
from app.core.database import SessionLocal
from app.repositories.subscription_repository import SubscriptionRepository
from app.models.subscription import SubscriptionStatus
from app.schemas.subscription import SubscriptionUpdate

logger = logging.getLogger(__name__)


def subscription_past_due_updater_command():
    """
    Update active subscriptions to past_due status if their current_period_end has passed.
    
    Skips subscriptions with FUTURE_COMPLETE status as they are handled separately by the finalizer.
    """
    try:
        db = SessionLocal()
        subscription_repo = SubscriptionRepository(db)
        
        from app.models.subscription import SubscriptionStatus
        
        subscriptions = subscription_repo.get_active_subscriptions_past_period_end()
        
        updated_count = 0
        
        for subscription in subscriptions:
            if subscription.status == SubscriptionStatus.FUTURE_COMPLETE.value:
                logger.info(f"Skipping past due update for FUTURE_COMPLETE subscription {subscription.id}")
                continue
            try:
                update_data = SubscriptionUpdate(status=SubscriptionStatus.PAST_DUE.value)
                subscription_repo.update_subscription(subscription.id, update_data)
                updated_count += 1
                logger.info(f"Subscription {subscription.id} updated to past_due status")
                
            except Exception as e:
                logger.error(f"Error updating subscription {subscription.id}: {str(e)}")
                continue
        
        logger.info(f"Subscriptions updated to past_due: {updated_count}")
        
    except Exception as e:
        logger.error(f"Error in subscription past due updater command: {str(e)}")
    finally:
        db.close()



