"""
Command to sync user credits for all users.

This command:
- Checks if users have user_credits records, if not creates them based on active subscription plan
- Sums all query usage total_credits for each user and updates credits_used field
- Uses direct model CRUD operations (no repository functions)
"""

from sqlalchemy.orm import Session
from sqlalchemy import func
from app.core.database import SessionLocal
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


def sync_user_credits():
    """
    Sync user credits for all users.
    
    This function:
    1. Gets all users from the database
    2. For each user, checks if they have a user_credits record
    3. If not, gets their active subscription plan and creates user credits
    4. For all users, sums up all query usage total_credits and updates credits_used
    
    Returns:
        dict: Result dictionary with success status and statistics
    """
    from app.models.user import User
    from app.models.user_credits import UserCredits
    from app.models.subscription import Subscription, SubscriptionStatus
    from app.models.subscription_plan import SubscriptionPlan
    from app.models.query_usage import QueryUsage
    
    db: Session = SessionLocal()
    try:
        all_users = db.query(User).all()
        logger.info(f"Found {len(all_users)} users in database")
        
        created_count = 0
        updated_count = 0
        skipped_count = 0
        error_count = 0
        
        for user in all_users:
            try:
                existing_credits = db.query(UserCredits).filter(
                    UserCredits.user_id == user.id,
                    UserCredits.deleted_at.is_(None)
                ).first()
                
                if not existing_credits:
                    active_subscription = db.query(Subscription).join(SubscriptionPlan).filter(
                        Subscription.user_id == user.id,
                        Subscription.status == SubscriptionStatus.ACTIVE
                    ).first()
                    
                    if active_subscription:
                        credits_per_month = int(active_subscription.plan.credits_per_month) if active_subscription.plan.credits_per_month else 0
                        
                        new_credits = UserCredits(
                            user_id=user.id,
                            subscription_id=active_subscription.id,
                            credits_available=float(credits_per_month),
                            credits_used=0.0,
                            deleted_at=None
                        )
                        
                        db.add(new_credits)
                        db.commit()
                        db.refresh(new_credits)
                        
                        created_count += 1
                        logger.info(f"Created user credits for user {user.id} ({user.email})")
                    else:
                        skipped_count += 1
                        logger.debug(f"User {user.id} ({user.email}) has no active subscription, skipping credits creation")
                
                existing_credits = db.query(UserCredits).filter(
                    UserCredits.user_id == user.id,
                    UserCredits.deleted_at.is_(None)
                ).first()
                
                if existing_credits:
                    total_credits_used = db.query(
                        func.coalesce(func.sum(QueryUsage.total_credits), 0)
                    ).filter(
                        QueryUsage.user_id == user.id
                    ).scalar()
                    
                    total_credits_used = float(total_credits_used) if total_credits_used else 0.0
                    
                    if existing_credits.credits_used != total_credits_used:
                        existing_credits.credits_used = total_credits_used
                        db.commit()
                        db.refresh(existing_credits)
                        
                        updated_count += 1
                        logger.info(f"Updated credits_used for user {user.id} ({user.email}): {total_credits_used}")
                else:
                    logger.warning(f"No user credits found for user {user.id} ({user.email}) after creation attempt")
                    
            except Exception as e:
                error_count += 1
                db.rollback()
                logger.error(f"Error processing user {user.id} ({user.email}): {str(e)}")
        
        result = {
            "success": True,
            "message": f"Synced user credits. Created: {created_count}, Updated: {updated_count}, Skipped: {skipped_count}, Errors: {error_count}",
            "created_count": created_count,
            "updated_count": updated_count,
            "skipped_count": skipped_count,
            "error_count": error_count
        }
        
        logger.info(result["message"])
        return result
        
    except Exception as e:
        logger.error(f"Error in sync_user_credits command: {str(e)}")
        return {
            "success": False,
            "message": f"Error: {str(e)}"
        }
    finally:
        db.close()


if __name__ == "__main__":
    result = sync_user_credits()
    print(result)

