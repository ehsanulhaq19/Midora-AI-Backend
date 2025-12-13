import logging
from sqlalchemy.orm import Session
from typing import Dict, Any, Tuple
from app.core.database import SessionLocal
from app.services.query_category_service import QueryCategoryService
from app.services.ai_model_query_category_service import AiModelQueryCategoryService
from app.services.ai_model_service import AiModelService
from app.services.ai_service_provider_service import AiServiceProviderService
from app.repositories.ai_model_repository import AiModelRepository
from app.repositories.ai_service_provider_repository import AiServiceProviderRepository
from app.repositories.query_category_repository import QueryCategoryRepository
from app.schemas.query_category import QueryCategoryCreate
from app.schemas.ai_model_query_category import AiModelQueryCategoryCreate
from app.constants.model_constants import QUERY_CATEGORIES, CATEGORY_AI_MAPPING
from app.utils.response_handler import create_error_response

logger = logging.getLogger(__name__)

def seed_query_category_data_command():
    """
    Seed QueryCategory and AiModelQueryCategory data on application startup.
    This command should be called during application initialization.
    Maps CATEGORY_AI_MAPPING data to ai_model_query_category relationships.
    """
    try:
        db = SessionLocal()
        seeder = QueryCategoryDataSeeder(db)
        result = seeder.seed_data()

        if result.get("success"):
            data = result.get("data", {})
            logger.info(f"Query Category data seeding: {result.get('message')}")
            logger.info(f"Cleaned {data.get('categories_cleaned', 0)} old query categories")
            logger.info(f"Created {data.get('categories_created', 0)} query categories")
            logger.info(f"Relationships: {data.get('relationships_created', 0)} created, "
                       f"{data.get('relationships_updated', 0)} updated, "
                       f"{data.get('relationships_removed', 0)} removed")
            if data.get('errors'):
                logger.warning(f"Encountered {len(data.get('errors', []))} errors during seeding")
        else:
            logger.error(f"Query Category data seeding failed: {result.get('error_message', 'Unknown error')}")

    except Exception as e:
        logger.error(f"Error during Query Category data seeding: {e}")
    finally:
        db.close()


class QueryCategoryDataSeeder:
    """
    Class for seeding QueryCategory and AiModelQueryCategory data on application startup.
    Processes CATEGORY_AI_MAPPING to create proper category-model-provider relationships.
    """

    def __init__(self, db: Session):
        self.db = db
        self.query_category_service = QueryCategoryService(db)
        self.ai_model_query_category_service = AiModelQueryCategoryService(db)
        self.ai_model_service = AiModelService(db)
        self.ai_service_provider_service = AiServiceProviderService(db)
        self.ai_model_repo = AiModelRepository(db)
        self.ai_service_provider_repo = AiServiceProviderRepository(db)
        self.query_category_repo = QueryCategoryRepository(db)

    def seed_data(self) -> Dict[str, Any]:
        """
        Seed the database with query categories and model relationships from CATEGORY_AI_MAPPING.
        
        Flow:
        1. Clean old categories related to QUERY_CATEGORIES
        2. Process CATEGORY_AI_MAPPING data
        3. Create/update categories, providers, models, and relationships
        4. Remove relationships that exist in DB but not in CATEGORY_AI_MAPPING
        """
        try:
            results = {
                "categories_cleaned": 0,
                "categories_created": 0,
                "relationships_created": 0,
                "relationships_updated": 0,
                "relationships_removed": 0,
                "errors": []
            }

            # Step 1: Clean old categories from QUERY_CATEGORIES
            old_category_names = [name.lower() for name in QUERY_CATEGORIES.values()]
            all_existing_categories = self.query_category_repo.get_all_query_categories()
            
            for category in all_existing_categories:
                if category.name.lower() in old_category_names:
                    logger.info(f"Removing old category: {category.name}")
                    delete_result = self.query_category_service.delete_query_category(category.id)
                    if delete_result.get("success"):
                        results["categories_cleaned"] += 1
                    else:
                        logger.warning(f"Failed to delete old category {category.name}: {delete_result.get('error_message', 'Unknown error')}")

            # Get all existing relationships to track what should be removed
            all_existing_relationships = self.ai_model_query_category_service.ai_model_query_category_repo.get_all_ai_model_query_categories()
            
            # Build a set of expected relationships from CATEGORY_AI_MAPPING
            # Format: (category_name.lower(), api_model_name.lower(), service_provider_name.lower())
            expected_relationships = set()

            # Step 2: Process CATEGORY_AI_MAPPING
            for category_mapping in CATEGORY_AI_MAPPING:
                category_name = category_mapping.get("category_name")
                category_description = category_mapping.get("description", "")
                
                if not category_name:
                    results["errors"].append("Category mapping missing category_name")
                    continue

                # Step 3: Find or create category (case insensitive)
                category = self._find_or_create_category(category_name, results)
                if not category:
                    results["errors"].append(f"Failed to find or create category: {category_name}")
                    continue

                # Step 4: Process AI service providers
                ai_service_providers = category_mapping.get("ai_service_providers", [])
                for provider_data in ai_service_providers:
                    service_provider_name = provider_data.get("service_provider_name")
                    provider_rank_max = provider_data.get("rank_max", 0)
                    provider_rank_min = provider_data.get("rank_min", 0)
                    
                    if not service_provider_name:
                        results["errors"].append(f"Provider data missing service_provider_name for category {category_name}")
                        continue

                    # Step 5: Find service provider by name (case insensitive)
                    service_provider = self._find_service_provider(service_provider_name)
                    if not service_provider:
                        results["errors"].append(f"Service provider not found: {service_provider_name}")
                        logger.warning(f"Service provider '{service_provider_name}' not found. Skipping.")
                        continue

                    # Step 6: Process models
                    models = provider_data.get("models", [])
                    for model_data in models:
                        model_name = model_data.get("model_name")
                        model_rank_max = model_data.get("rank_max", 0)
                        model_rank_min = model_data.get("rank_min", 0)
                        
                        if not model_name:
                            results["errors"].append(f"Model data missing model_name for provider {service_provider_name}")
                            continue

                        # Step 7: Find model by api_model_name (case insensitive)
                        ai_model = self._find_ai_model_by_api_name(model_name)
                        if not ai_model:
                            results["errors"].append(f"AI model not found: {model_name}")
                            logger.warning(f"AI model '{model_name}' not found. Skipping.")
                            continue

                        # Track this relationship as expected
                        expected_relationships.add((
                            category_name.lower(),
                            model_name.lower(),
                            service_provider_name.lower()
                        ))

                        # Step 8: Create or update relationship
                        relationship_created, relationship_updated = self._create_or_update_relationship(
                            ai_model_id=ai_model.id,
                            query_category_id=category.id,
                            ai_service_provider_id=service_provider.id,
                            ai_provider_max_rank=provider_rank_max,
                            ai_provider_min_rank=provider_rank_min,
                            ai_model_max_rank=model_rank_max,
                            ai_model_min_rank=model_rank_min,
                            category_name=category_name,
                            model_name=model_name,
                            provider_name=service_provider_name,
                            results=results
                        )
                        
                        if relationship_created:
                            results["relationships_created"] += 1
                        elif relationship_updated:
                            results["relationships_updated"] += 1

            # Step 9: Remove relationships that exist in DB but not in CATEGORY_AI_MAPPING
            for relationship in all_existing_relationships:
                # Get category, model, and provider names
                category = relationship.query_category
                ai_model = relationship.ai_model
                service_provider = relationship.ai_service_provider
                
                if not category or not ai_model or not service_provider:
                    continue
                
                # Check if this relationship is expected
                relationship_key = (
                    category.name.lower(),
                    ai_model.api_model_name.lower(),
                    service_provider.name.lower()
                )
                
                if relationship_key not in expected_relationships:
                    # Remove this relationship
                    delete_result = self.ai_model_query_category_service.delete_ai_model_query_category(relationship.id)
                    if delete_result.get("success"):
                        results["relationships_removed"] += 1
                        logger.info(f"Removed relationship: {category.name} <-> {service_provider.name} <-> {ai_model.api_model_name}")
                    else:
                        logger.warning(f"Failed to remove relationship: {delete_result.get('error_message', 'Unknown error')}")

            # Check if there were errors
            if results["errors"]:
                logger.warning(f"Query Category data seeding completed with {len(results['errors'])} errors")
                return {
                    "success": True,
                    "data": results,
                    "message": "Query Category data seeding completed with warnings"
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

    def _find_or_create_category(self, category_name: str, results: Dict[str, Any]):
        """
        Find or create a query category by name (case insensitive).
        
        Args:
            category_name: Name of the category
            results: Results dictionary to track created categories
            
        Returns:
            QueryCategory instance or None
        """
        all_categories = self.query_category_repo.get_all_query_categories()
        
        for cat in all_categories:
            if cat.name.lower() == category_name.lower():
                logger.info(f"Query Category '{category_name}' already exists.")
                return cat

        category_create_data = QueryCategoryCreate(name=category_name)
        category_result = self.query_category_service.create_query_category(category_create_data)

        if category_result["success"]:
            results["categories_created"] += 1
            logger.info(f"Created Query Category: {category_name}")
            return category_result["data"]
        else:
            error_msg = category_result.get("error_message", "Unknown error")
            results["errors"].append(f"Failed to create category {category_name}: {error_msg}")
            logger.error(f"Failed to create category {category_name}: {error_msg}")
            return None

    def _find_service_provider(self, provider_name: str):
        """
        Find AI service provider by name (case insensitive).
        
        Args:
            provider_name: Name of the service provider
            
        Returns:
            AiServiceProvider instance or None
        """
        all_providers = self.ai_service_provider_repo.get_all_service_providers()
        
        for provider in all_providers:
            if provider.name.lower() == provider_name.lower():
                return provider
        
        return None

    def _find_ai_model_by_api_name(self, api_model_name: str):
        """
        Find AI model by API model name (case insensitive).
        
        Args:
            api_model_name: API model name
            
        Returns:
            AiModel instance or None
        """
        all_models = self.ai_model_repo.get_all_models()
        
        for model in all_models:
            if model.api_model_name.lower() == api_model_name.lower():
                return model
        
        return None

    def _create_or_update_relationship(
        self,
        ai_model_id: int,
        query_category_id: int,
        ai_service_provider_id: int,
        ai_provider_max_rank: int,
        ai_provider_min_rank: int,
        ai_model_max_rank: int,
        ai_model_min_rank: int,
        category_name: str,
        model_name: str,
        provider_name: str,
        results: Dict[str, Any]
    ) -> Tuple[bool, bool]:
        """
        Create or update AI model query category relationship.
        
        Args:
            ai_model_id: ID of the AI model
            query_category_id: ID of the query category
            ai_service_provider_id: ID of the AI service provider
            ai_provider_max_rank: Maximum rank for provider
            ai_provider_min_rank: Minimum rank for provider
            ai_model_max_rank: Maximum rank for model
            ai_model_min_rank: Minimum rank for model
            category_name: Category name for logging
            model_name: Model name for logging
            provider_name: Provider name for logging
            results: Results dictionary to track errors
            
        Returns:
            tuple[bool, bool]: (created, updated) - True if created, True if updated, both False if failed
        """
        existing_relationship = self.ai_model_query_category_service.get_relationship_by_model_category_provider(
            ai_model_id, query_category_id, ai_service_provider_id
        )
        
        if existing_relationship["success"] and existing_relationship["data"]:
            # Update existing relationship
            from app.schemas.ai_model_query_category import AiModelQueryCategoryUpdate
            
            relationship = existing_relationship["data"]
            update_data = AiModelQueryCategoryUpdate(
                ai_provider_max_rank=ai_provider_max_rank,
                ai_provider_min_rank=ai_provider_min_rank,
                ai_model_max_rank=ai_model_max_rank,
                ai_model_min_rank=ai_model_min_rank
            )
            
            update_result = self.ai_model_query_category_service.update_ai_model_query_category(
                relationship.id, update_data
            )
            
            if update_result["success"]:
                logger.info(f"Updated relationship: {category_name} <-> {provider_name} <-> {model_name} "
                           f"(Provider ranks: {ai_provider_min_rank}-{ai_provider_max_rank}, "
                           f"Model ranks: {ai_model_min_rank}-{ai_model_max_rank})")
                return (False, True)
            else:
                error_msg = update_result.get("error_message", "Unknown error")
                results["errors"].append(f"Failed to update relationship {category_name} <-> {provider_name} <-> {model_name}: {error_msg}")
                logger.error(f"Failed to update relationship: {error_msg}")
                return (False, False)

        # Create new relationship
        relationship_create_data = AiModelQueryCategoryCreate(
            ai_model_id=ai_model_id,
            query_category_id=query_category_id,
            ai_service_provider_id=ai_service_provider_id,
            ai_provider_max_rank=ai_provider_max_rank,
            ai_provider_min_rank=ai_provider_min_rank,
            ai_model_max_rank=ai_model_max_rank,
            ai_model_min_rank=ai_model_min_rank
        )
        
        relationship_result = self.ai_model_query_category_service.create_ai_model_query_category(relationship_create_data)

        if relationship_result["success"]:
            logger.info(f"Created relationship: {category_name} <-> {provider_name} <-> {model_name} "
                       f"(Provider ranks: {ai_provider_min_rank}-{ai_provider_max_rank}, "
                       f"Model ranks: {ai_model_min_rank}-{ai_model_max_rank})")
            return (True, False)
        else:
            error_msg = relationship_result.get("error_message", "Unknown error")
            results["errors"].append(f"Failed to create relationship {category_name} <-> {provider_name} <-> {model_name}: {error_msg}")
            logger.error(f"Failed to create relationship: {error_msg}")
            return (False, False)
