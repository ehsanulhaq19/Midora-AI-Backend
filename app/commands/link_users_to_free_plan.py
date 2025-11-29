"""
Command to link all users without free plan subscription to free plan.

This command:
- Finds all users without free plan subscription
- Creates free plan subscription for them
- Sets status to ACTIVE if no other active subscription exists
- Sets status to PAUSED if user has other active subscription
"""

from sqlalchemy.orm import Session
from app.core.database import SessionLocal
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


def link_users_to_free_plan():
    """
    Link all users without free plan subscription to free plan.
    """
    # Import models inside function to avoid circular import issues
    from app.models.subscription import Subscription, SubscriptionStatus, BillingCycle
    from app.models.subscription_plan import SubscriptionPlan
    from app.models.user import User
    
    db: Session = SessionLocal()
    try:
        # Get free plan directly from database
        free_plan = db.query(SubscriptionPlan).filter(SubscriptionPlan.name.ilike("Free")).first()
        if not free_plan:
            logger.error("Free plan not found in database. Please create it first.")
            return {
                "success": False,
                "message": "Free plan not found in database"
            }
        
        # Get all users directly from database
        all_users = db.query(User).all()
        logger.info(f"Found {len(all_users)} users in database")
        
        linked_count = 0
        skipped_count = 0
        error_count = 0
        
        for user in all_users:
            try:
                # Check if user already has free plan subscription (direct query with join)
                free_subscription = db.query(Subscription).join(SubscriptionPlan).filter(
                    Subscription.user_id == user.id,
                    SubscriptionPlan.name.ilike('Free')
                ).first()
                
                if free_subscription:
                    skipped_count += 1
                    logger.debug(f"User {user.id} ({user.email}) already has free plan subscription")
                    continue
                
                # Check if user has active subscription (other than free) - direct query
                active_subscription = db.query(Subscription).filter(
                    Subscription.user_id == user.id,
                    Subscription.status == SubscriptionStatus.ACTIVE
                ).first()
                
                # Determine status: PAUSED if has active subscription, ACTIVE otherwise
                status = SubscriptionStatus.PAUSED if active_subscription else SubscriptionStatus.ACTIVE
                
                # Create free plan subscription directly
                current_time = datetime.utcnow()
                new_subscription = Subscription(
                    user_id=user.id,
                    plan_id=free_plan.id,
                    status=status,
                    billing_cycle=BillingCycle.MONTHLY,
                    current_period_start=current_time,
                    current_period_end=current_time + timedelta(days=365),
                    cancel_at_period_end=False,
                    canceled_at=None,
                    stripe_subscription_id=None,
                    stripe_customer_id=None
                )
                
                db.add(new_subscription)
                db.commit()
                db.refresh(new_subscription)
                
                linked_count += 1
                logger.info(f"Linked user {user.id} ({user.email}) to free plan with status {status.value}")
                
            except Exception as e:
                error_count += 1
                db.rollback()
                logger.error(f"Error linking user {user.id} ({user.email}) to free plan: {str(e)}")
        
        result = {
            "success": True,
            "message": f"Linked {linked_count} users to free plan. Skipped {skipped_count} (already have free plan). Errors: {error_count}",
            "linked_count": linked_count,
            "skipped_count": skipped_count,
            "error_count": error_count
        }
        
        logger.info(result["message"])
        return result
        
    except Exception as e:
        logger.error(f"Error in link_users_to_free_plan command: {str(e)}")
        return {
            "success": False,
            "message": f"Error: {str(e)}"
        }
    finally:
        db.close()


if __name__ == "__main__":
    result = link_users_to_free_plan()
    print(result)

