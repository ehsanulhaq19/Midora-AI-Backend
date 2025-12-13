"""
Command to update query usages with missing AI model IDs.

This command:
- Finds all query usages where ai_model_id is null
- For each query usage, finds the AI model by selected_model field
- Updates the query usage's ai_model_id with the found model's id
"""

from sqlalchemy.orm import Session
from app.core.database import SessionLocal
from app.models.query_usage import QueryUsage
from app.models.ai_model import AiModel
import logging

logger = logging.getLogger(__name__)


def update_query_usage_ai_model_ids():
    """
    Update query usages with missing AI model IDs.
    
    For each query usage with null ai_model_id:
    - Gets the selected_model field
    - Finds the AI model by model_name
    - Updates the query usage's ai_model_id if model is found
    """
    db: Session = SessionLocal()
    try:
        query_usages = db.query(QueryUsage).filter(
            QueryUsage.ai_model_id.is_(None)
        ).all()
        
        logger.info(f"Found {len(query_usages)} query usages with null ai_model_id")
        
        updated_count = 0
        skipped_count = 0
        error_count = 0
        
        for query_usage in query_usages:
            try:
                if not query_usage.selected_model:
                    logger.warning(f"Query usage {query_usage.id} has no selected_model, skipping")
                    skipped_count += 1
                    continue
                
                ai_model = db.query(AiModel).filter(
                    AiModel.model_name == query_usage.selected_model
                ).first()
                
                if not ai_model:
                    logger.warning(f"AI model with name '{query_usage.selected_model}' not found for query usage {query_usage.id}, skipping")
                    skipped_count += 1
                    continue
                
                query_usage.ai_model_id = ai_model.id
                db.commit()
                db.refresh(query_usage)
                updated_count += 1
                
                logger.info(f"Updated query usage {query_usage.id}: set ai_model_id={ai_model.id} for model '{query_usage.selected_model}'")
                
            except Exception as e:
                error_count += 1
                db.rollback()
                logger.error(f"Error updating query usage {query_usage.id}: {str(e)}")
        
        result = {
            "success": True,
            "message": f"Updated query usage AI model IDs. Updated: {updated_count}, Skipped: {skipped_count}, Errors: {error_count}",
            "updated_count": updated_count,
            "skipped_count": skipped_count,
            "error_count": error_count
        }
        
        logger.info(result["message"])
        return result
        
    except Exception as e:
        logger.error(f"Error in update_query_usage_ai_model_ids command: {str(e)}")
        return {
            "success": False,
            "message": f"Error: {str(e)}"
        }
    finally:
        db.close()


if __name__ == "__main__":
    result = update_query_usage_ai_model_ids()
    print(result)

