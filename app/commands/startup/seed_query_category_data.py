import logging
from sqlalchemy.orm import Session
from typing import Dict, Any
from app.core.database import SessionLocal
from app.services.query_category_service import QueryCategoryService
from app.services.ai_model_query_category_service import AiModelQueryCategoryService
from app.services.ai_model_service import AiModelService
from app.schemas.query_category import QueryCategoryCreate
from app.schemas.ai_model_query_category import AiModelQueryCategoryCreate
from app.constants.model_constants import QUERY_CATEGORIES
from app.utils.response_handler import create_error_response

logger = logging.getLogger(__name__)

def seed_query_category_data_command():
    """
    Seed QueryCategory and AiModelQueryCategory data on application startup.
    This command should be called during application initialization.
    """
    try:
        db = SessionLocal()
        seeder = QueryCategoryDataSeeder(db)
        result = seeder.seed_data()

        if result.get("success"):
            data = result.get("data", {})
            logger.info(f"Query Category data seeding: {result.get('message')}")
            logger.info(f"Created {data.get('categories_created', 0)} query categories, "
                       f"{data.get('relationships_created', 0)} model-category relationships.")
        else:
            logger.error(f"Query Category data seeding failed: {result.get('error', {}).get('message', 'Unknown error')}")

    except Exception as e:
        logger.error(f"Error during Query Category data seeding: {e}")
    finally:
        db.close()


class QueryCategoryDataSeeder:
    """
    Class for seeding QueryCategory and AiModelQueryCategory data on application startup.
    """

    def __init__(self, db: Session):
        self.db = db
        self.query_category_service = QueryCategoryService(db)
        self.ai_model_query_category_service = AiModelQueryCategoryService(db)
        self.ai_model_service = AiModelService(db)

    def seed_data(self) -> Dict[str, Any]:
        """
        Seed the database with predefined query categories and model relationships.
        """
        try:
            results = {
                "categories_created": 0,
                "relationships_created": 0,
                "errors": []
            }

            # Seed Query Categories
            for category_key, category_name in QUERY_CATEGORIES.items():
                existing_category = self.query_category_service.get_query_category_by_name(category_name)
                if existing_category["success"] and existing_category["data"]:
                    logger.info(f"Query Category '{category_name}' already exists. Skipping.")
                    continue

                category_create_data = QueryCategoryCreate(name=category_name)
                category_result = self.query_category_service.create_query_category(category_create_data)

                if category_result["success"]:
                    results["categories_created"] += 1
                    logger.info(f"Created Query Category: {category_name}")
                else:
                    results["errors"].append(f"Failed to create category {category_name}: {category_result['error']['message']}")
                    continue

            # Seed AiModelQueryCategory relationships
            # Get all AI models
            all_models_result = self.ai_model_service.get_all_models()
            if not all_models_result["success"]:
                results["errors"].append("Failed to retrieve AI models for relationship seeding")
                return {
                    "success": False,
                    "data": results,
                    "message": "Query Category data seeding completed with errors"
                }

            # Get all query categories
            all_categories_result = self.query_category_service.get_all_query_categories()
            if not all_categories_result["success"]:
                results["errors"].append("Failed to retrieve query categories for relationship seeding")
                return {
                    "success": False,
                    "data": results,
                    "message": "Query Category data seeding completed with errors"
                }

            # Create relationships for each model with each category
            for model in all_models_result["data"]:
                for category in all_categories_result["data"]:
                    # Check if relationship already exists
                    existing_relationship = self.ai_model_query_category_service.get_relationship_by_model_and_category(
                        model.id, category.id
                    )
                    if existing_relationship["success"] and existing_relationship["data"]:
                        logger.info(f"Relationship between model '{model.model_name}' and category '{category.name}' already exists. Skipping.")
                        continue

                    relationship_create_data = AiModelQueryCategoryCreate(
                        ai_model_id=model.id,
                        query_category_id=category.id
                    )
                    relationship_result = self.ai_model_query_category_service.create_ai_model_query_category(relationship_create_data)

                    if relationship_result["success"]:
                        results["relationships_created"] += 1
                        logger.info(f"Created relationship: {model.model_name} <-> {category.name}")
                    else:
                        results["errors"].append(f"Failed to create relationship {model.model_name} <-> {category.name}: {relationship_result['error']['message']}")

            if results["errors"]:
                return {
                    "success": False,
                    "data": results,
                    "message": "Query Category data seeding completed with errors"
                }

            return {
                "success": True,
                "data": results,
                "message": "Query Category data seeded successfully"
            }

        except Exception as e:
            logger.exception(f"Failed to seed query category data: {str(e)}")
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to seed query category data: {str(e)}"
            )
