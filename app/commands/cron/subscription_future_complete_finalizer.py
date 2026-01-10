"""
Subscription Future Complete Finalizer Cron Job
Finalizes subscriptions marked as FUTURE_COMPLETE by changing their status to CANCELED
when their subscription period has ended.
"""

import logging
from sqlalchemy.orm import Session
from app.core.database import SessionLocal
from app.repositories.subscription_repository import SubscriptionRepository
from app.models.subscription import SubscriptionStatus
from app.schemas.subscription import SubscriptionUpdate

logger = logging.getLogger(__name__)


def subscription_future_complete_finalizer_command():
    """
    Finalize subscriptions with FUTURE_COMPLETE status.
    
    Checks all FUTURE_COMPLETE subscriptions and marks those whose
    current_period_end has passed as CANCELED.
    """
    try:
        db = SessionLocal()
        subscription_repo = SubscriptionRepository(db)
        
        subscriptions = subscription_repo.get_future_complete_subscriptions_ready_to_cancel()
        
        updated_count = 0
        
        for subscription in subscriptions:
            try:
                update_data = SubscriptionUpdate(status=SubscriptionStatus.CANCELED.value)
                subscription_repo.update_subscription(subscription.id, update_data)
                updated_count += 1
                logger.info(f"Subscription {subscription.id} finalized from FUTURE_COMPLETE to CANCELED")
                
            except Exception as e:
                logger.error(f"Error finalizing subscription {subscription.id}: {str(e)}")
                continue
        
        logger.info(f"Future complete subscriptions finalized: {updated_count}")
        
    except Exception as e:
        logger.error(f"Error in subscription future complete finalizer command: {str(e)}")
    finally:
        db.close()

