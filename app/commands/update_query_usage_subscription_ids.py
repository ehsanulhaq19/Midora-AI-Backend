"""
Command to update query usages with missing subscription IDs.

This command:
- Finds all query usages where subscription_id is null
- For each query usage, gets the related user
- Gets the user's active subscription
- Updates the query usage's subscription_id with the active subscription's id
"""

from sqlalchemy.orm import Session
from app.core.database import SessionLocal
from app.models.query_usage import QueryUsage
from app.models.subscription import Subscription, SubscriptionStatus
import logging

logger = logging.getLogger(__name__)


def update_query_usage_subscription_ids():
    """
    Update query usages with missing subscription IDs.
    
    For each query usage with null subscription_id:
    - Gets the related user
    - Gets the user's active subscription
    - Updates the query usage's subscription_id with the active subscription's id
    
    Returns:
        dict: Result dictionary with success status and statistics
    """
    db: Session = SessionLocal()
    try:
        query_usages = db.query(QueryUsage).filter(
            QueryUsage.subscription_id.is_(None)
        ).all()
        
        logger.info(f"Found {len(query_usages)} query usages with null subscription_id")
        
        updated_count = 0
        skipped_count = 0
        error_count = 0
        
        for query_usage in query_usages:
            try:
                user_id = query_usage.user_id
                
                active_subscription = db.query(Subscription).filter(
                    Subscription.user_id == user_id,
                    Subscription.status == SubscriptionStatus.ACTIVE
                ).first()
                
                if not active_subscription:
                    logger.warning(f"User {user_id} has no active subscription for query usage {query_usage.id}, skipping")
                    skipped_count += 1
                    continue
                
                query_usage.subscription_id = active_subscription.id
                db.commit()
                db.refresh(query_usage)
                updated_count += 1
                
                logger.info(f"Updated query usage {query_usage.id}: set subscription_id={active_subscription.id} for user {user_id}")
                
            except Exception as e:
                error_count += 1
                db.rollback()
                logger.error(f"Error updating query usage {query_usage.id}: {str(e)}")
        
        result = {
            "success": True,
            "message": f"Updated query usage subscription IDs. Updated: {updated_count}, Skipped: {skipped_count}, Errors: {error_count}",
            "updated_count": updated_count,
            "skipped_count": skipped_count,
            "error_count": error_count
        }
        
        logger.info(result["message"])
        return result
        
    except Exception as e:
        logger.error(f"Error in update_query_usage_subscription_ids command: {str(e)}")
        return {
            "success": False,
            "message": f"Error: {str(e)}"
        }
    finally:
        db.close()


if __name__ == "__main__":
    result = update_query_usage_subscription_ids()
    print(result)

