"""
Command to update query usages with missing cost and credits.

This command:
- Finds all query usages where total_cost or total_credits is 0 or null
- Calculates cost and credits using the calculate_credits_and_cost function
- Updates the query usage records with calculated values
"""

from sqlalchemy.orm import Session
from sqlalchemy import or_
from app.core.database import SessionLocal
from app.models.query_usage import QueryUsage
from app.models.ai_model import AiModel
from app.services.query_usage_service import QueryUsageService
import logging

logger = logging.getLogger(__name__)


def update_query_usage_costs():
    """
    Update query usages with missing cost and credits.
    
    For each query usage with missing cost/credits:
    - Calculates cost and credits using calculate_credits_and_cost
    - Updates the query usage record with calculated values
    """
    db: Session = SessionLocal()
    try:
        query_usages = db.query(QueryUsage).all()
        
        logger.info(f"Found {len(query_usages)} query usages to update")
        
        updated_count = 0
        error_count = 0
        
        query_usage_service = QueryUsageService(db)
        
        for query_usage in query_usages:
            try:
                base_input_tokens = query_usage.input_tokens_count or 0
                base_output_tokens = query_usage.output_tokens_count or 0
                extra_input_tokens = query_usage.extra_input_tokens_count or 0
                extra_output_tokens = query_usage.extra_output_tokens_count or 0
                
                if not query_usage.ai_model_id:
                    logger.warning(f"Query usage {query_usage.id} has no ai_model_id, setting cost and credits to 0")
                    base_cost = 0.0
                    base_credits = 0.0
                    extra_cost = 0.0
                    extra_credits = 0.0
                else:
                    ai_model = db.query(AiModel).filter(AiModel.id == query_usage.ai_model_id).first()
                    if not ai_model:
                        logger.warning(f"AI model with id {query_usage.ai_model_id} not found for query usage {query_usage.id}, setting cost and credits to 0")
                        base_cost = 0.0
                        base_credits = 0.0
                        extra_cost = 0.0
                        extra_credits = 0.0
                    else:
                        base_cost, base_credits = query_usage_service.calculate_credits_and_cost(
                            query_usage.user_id,
                            query_usage.ai_model_id,
                            base_input_tokens,
                            base_output_tokens
                        )
                        
                        extra_cost = 0.0
                        extra_credits = 0.0
                        if extra_input_tokens > 0 or extra_output_tokens > 0:
                            extra_cost, extra_credits = query_usage_service.calculate_credits_and_cost(
                                query_usage.user_id,
                                query_usage.ai_model_id,
                                extra_input_tokens,
                                extra_output_tokens
                            )
                
                total_cost = base_cost + extra_cost
                total_credits = base_credits + extra_credits
                
                query_usage.cost = base_cost
                query_usage.credits = base_credits
                query_usage.extra_cost = extra_cost
                query_usage.extra_credits = extra_credits
                query_usage.total_cost = total_cost
                query_usage.total_credits = total_credits
                
                db.commit()
                db.refresh(query_usage)
                updated_count += 1
                
                logger.info(f"Updated query usage {query_usage.id}: cost={base_cost}, credits={base_credits}, total_cost={total_cost}, total_credits={total_credits}")
                
            except Exception as e:
                error_count += 1
                db.rollback()
                logger.error(f"Error updating query usage {query_usage.id}: {str(e)}")
        
        result = {
            "success": True,
            "message": f"Updated query usage costs. Updated: {updated_count}, Errors: {error_count}",
            "updated_count": updated_count,
            "error_count": error_count
        }
        
        logger.info(result["message"])
        return result
        
    except Exception as e:
        logger.error(f"Error in update_query_usage_costs command: {str(e)}")
        return {
            "success": False,
            "message": f"Error: {str(e)}"
        }
    finally:
        db.close()


if __name__ == "__main__":
    result = update_query_usage_costs()
    print(result)

