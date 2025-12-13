"""
Command to sync subscription settings from subscription plans.

This command:
- Gets all subscription plans
- Calculates credits_limit_cost as monthly_price / 2
- Creates or updates SubscriptionSetting records for each plan
"""

from sqlalchemy.orm import Session
from app.core.database import SessionLocal
import logging

logger = logging.getLogger(__name__)


def sync_subscription_settings():
    """
    Sync subscription settings from subscription plans.
    
    For each subscription plan:
    - Calculates credits_limit_cost = monthly_price / 2
    - Creates or updates SubscriptionSetting record
    """
    from app.models.subscription_plan import SubscriptionPlan
    from app.models.subscription_setting import SubscriptionSetting
    
    db: Session = SessionLocal()
    try:
        plans = db.query(SubscriptionPlan).all()
        logger.info(f"Found {len(plans)} subscription plans to process")
        
        created_count = 0
        updated_count = 0
        error_count = 0
        
        for plan in plans:
            try:
                monthly_price = float(plan.monthly_price) if plan.monthly_price else 0.0
                credits_limit_cost = round(monthly_price / 2.0, 0)
                
                existing_setting = db.query(SubscriptionSetting).filter(
                    SubscriptionSetting.subscription_plan_id == plan.id,
                    SubscriptionSetting.deleted_at.is_(None)
                ).first()
                
                if existing_setting:
                    existing_setting.credits_limit_cost = credits_limit_cost
                    db.commit()
                    db.refresh(existing_setting)
                    updated_count += 1
                    logger.info(f"Updated subscription setting for plan '{plan.name}' (ID: {plan.id}): credits_limit_cost = {credits_limit_cost}")
                else:
                    new_setting = SubscriptionSetting(
                        subscription_plan_id=plan.id,
                        credits_limit_cost=credits_limit_cost
                    )
                    db.add(new_setting)
                    db.commit()
                    db.refresh(new_setting)
                    created_count += 1
                    logger.info(f"Created subscription setting for plan '{plan.name}' (ID: {plan.id}): credits_limit_cost = {credits_limit_cost}")
                        
            except Exception as e:
                error_count += 1
                db.rollback()
                logger.error(f"Error processing plan '{plan.name}' (ID: {plan.id}): {str(e)}")
        
        result = {
            "success": True,
            "message": f"Synced subscription settings. Created: {created_count}, Updated: {updated_count}, Errors: {error_count}",
            "created_count": created_count,
            "updated_count": updated_count,
            "error_count": error_count
        }
        
        logger.info(result["message"])
        return result
        
    except Exception as e:
        logger.error(f"Error in sync_subscription_settings command: {str(e)}")
        return {
            "success": False,
            "message": f"Error: {str(e)}"
        }
    finally:
        db.close()


if __name__ == "__main__":
    result = sync_subscription_settings()
    print(result)

