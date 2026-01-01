"""
AI Models Data Seeding Command
Handles AI models and service providers data seeding during application startup
"""

import logging
from sqlalchemy.orm import Session
from typing import Dict, Any
from app.core.database import SessionLocal
from app.services.ai_service_provider_service import AiServiceProviderService
from app.services.ai_model_service import AiModelService
from app.schemas.ai_service_provider import AiServiceProviderCreate
from app.schemas.ai_model import AiModelCreate
from app.constants.model_constants import (
    ALL_MODELS, DEFAULT_MODELS, FALLBACK_MODELS, PROVIDERS
)
from app.utils.response_handler import create_error_response
from app.services.uuid_service import UUIDService

logger = logging.getLogger(__name__)

def seed_ai_models_data_command():
    """
    Seed AI models and service providers data on application startup.
    This command should be called during application initialization.
    """
    try:
        db = SessionLocal()
        ai_models_seeder = AiModelsDataSeeder(db)
        
        result = ai_models_seeder.seed_ai_models_data()
        
        if result.get("success"):
            data = result.get("data", {})
            logger.info(f"AI models data seeding: {result.get('message')}")
            logger.info(f"Created {data.get('providers_created', 0)} service providers")
            logger.info(f"AI Models: {data.get('models_created', 0)} created, "
                       f"{data.get('models_updated', 0)} updated, "
                       f"{data.get('models_deactivated', 0)} deactivated")
        else:
            logger.error(f"AI models data seeding failed: {result.get('error', {}).get('message', 'Unknown error')}")
            
    except Exception as e:
        logger.error(f"Error during AI models data seeding: {e}")
    finally:
        db.close()


class AiModelsDataSeeder:
    """
    Class for seeding AI models and service providers data on application startup.
    
    This class handles the creation of predefined AI service providers and models
    during application initialization based on model_constants.py data.
    """
    
    def __init__(self, db: Session):
        """
        Initialize AiModelsDataSeeder with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.provider_service = AiServiceProviderService(db)
        self.model_service = AiModelService(db)

    def seed_ai_models_data(self) -> Dict[str, Any]:
        """
        Seed the database with predefined AI service providers and models.
        
        Returns:
            Dict containing success status and seeding results
        """
        try:
            results = {
                "providers_created": 0,
                "models_created": 0,
                "models_updated": 0,
                "models_deactivated": 0,
                "errors": []
            }
            
            # Create service providers first
            providers_result = self._create_service_providers()
            if providers_result["success"]:
                results["providers_created"] = providers_result["data"]["providers_created"]
            else:
                results["errors"].append(f"Service providers creation failed: {providers_result.get('error', {}).get('message', 'Unknown error')}")
            
            # Create/Update AI models
            models_result = self._create_ai_models()
            if models_result["success"]:
                results["models_created"] = models_result["data"]["models_created"]
                results["models_updated"] = models_result["data"]["models_updated"]
                results["models_deactivated"] = models_result["data"]["models_deactivated"]
            else:
                results["errors"].append(f"AI models creation/update failed: {models_result.get('error', {}).get('message', 'Unknown error')}")
            
            if results["errors"]:
                return {
                    "success": False,
                    "data": results,
                    "message": "AI models data seeding completed with errors"
                }
            
            return {
                "success": True,
                "data": results,
                "message": "AI models data seeded successfully"
            }
            
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to seed AI models data: {str(e)}"
            )

    def _create_service_providers(self) -> Dict[str, Any]:
        """
        Create AI service providers based on PROVIDERS constant.
        
        Returns:
            Dict containing success status and creation results
        """
        try:
            providers_created = 0
            provider_id_map = {}  # Map provider names to their IDs
            
            for provider_key, provider_name in PROVIDERS.items():
                # Check if provider already exists
                existing_provider = self.provider_service.provider_repo.get_service_provider_by_name(provider_name)
                if existing_provider:
                    provider_id_map[provider_name] = existing_provider.id
                    continue
                
                # Create provider with placeholder API key
                provider_data = AiServiceProviderCreate(
                    name=provider_name,
                    api_key=f"placeholder_api_key_{provider_key.lower()}"
                )
                
                provider_result = self.provider_service.create_service_provider(provider_data)
                if provider_result["success"]:
                    providers_created += 1
                    provider_id_map[provider_name] = provider_result["data"].id
                else:
                    logger.warning(f"Failed to create provider {provider_name}: {provider_result.get('error', {}).get('message', 'Unknown error')}")
            
            return {
                "success": True,
                "data": {
                    "providers_created": providers_created,
                    "provider_id_map": provider_id_map
                },
                "message": f"Created {providers_created} service providers"
            }
            
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to create service providers: {str(e)}"
            )

    def _create_ai_models(self) -> Dict[str, Any]:
        """
        Create or update AI models based on ALL_MODELS constant.
        
        This method ensures that all models defined in model_constants.py exist in the database:
        1. Updates existing models if they exist in the database (matched by api_model_name)
        2. Creates new models if they exist in model_constants.py but not in the database
        3. Deactivates models that exist in DB but not in model_constants.py
        
        Returns:
            Dict containing success status and creation/update results
        """
        try:
            uuid_service = UUIDService()
            
            models_created = 0
            models_updated = 0
            models_deactivated = 0
            creation_errors = []
            
            # Get provider ID mapping
            provider_id_map = {}
            for provider_name in PROVIDERS.values():
                provider = self.provider_service.provider_repo.get_service_provider_by_name(provider_name)
                if provider:
                    provider_id_map[provider_name] = provider.id
            
            # Get all existing models from database
            all_existing_models = self.model_service.model_repo.get_all_models()
            existing_models_by_api_name = {model.api_model_name.lower(): model for model in all_existing_models}
            
            # Track which models from constants are processed
            processed_api_model_names = set()
            
            # Process models from constants - ensure all models in model_constants.py exist in database
            for provider_name, models_list in ALL_MODELS.items():
                provider_id = provider_id_map.get(provider_name)
                if not provider_id:
                    logger.warning(f"Provider ID not found for {provider_name}, skipping models")
                    continue
                
                for model_data in models_list:
                    api_model_name = model_data["api_model_name"]
                    model_name = model_data["model_name"]
                    processed_api_model_names.add(api_model_name.lower())
                    
                    # Check if model already exists in database by api_model_name
                    existing_model = existing_models_by_api_name.get(api_model_name.lower())
                    
                    # Determine if this is a default or fallback model
                    is_default = DEFAULT_MODELS.get(provider_name) == model_name
                    is_fallback = FALLBACK_MODELS.get(provider_name) == model_name
                    
                    if existing_model:
                        # Model exists in database - update it with latest values from model_constants.py
                        from app.schemas.ai_model import AiModelUpdate
                        
                        update_data = AiModelUpdate(
                            model_name=model_name,
                            input_cost_per_million=str(model_data["input_cost_per_million"]),
                            output_cost_per_million=str(model_data["output_cost_per_million"]),
                            provider=model_data["provider"],
                            api_model_name=api_model_name,
                            image_path=model_data["image_path"],
                            service_provider_id=provider_id,
                            is_fallback_model=is_fallback,
                            is_default_model=is_default,
                            is_active=True,  # Reactivate if it was deactivated
                            release_date=model_data.get("release_date")
                        )
                        
                        encoded_uuid = uuid_service.encode_uuid(existing_model.uuid)
                        update_result = self.model_service.update_model(encoded_uuid, update_data)
                        
                        if update_result["success"]:
                            models_updated += 1
                            logger.info(f"Updated model: {model_name} (api_name: {api_model_name})")
                        else:
                            error_msg = update_result.get('error', {}).get('message', 'Unknown error')
                            logger.warning(f"Failed to update model {model_name}: {error_msg}")
                            creation_errors.append(f"Update failed for {model_name}: {error_msg}")
                    else:
                        # Model exists in model_constants.py but not in database - create it
                        model_create_data = AiModelCreate(
                            model_name=model_name,
                            input_cost_per_million=str(model_data["input_cost_per_million"]),
                            output_cost_per_million=str(model_data["output_cost_per_million"]),
                            provider=model_data["provider"],
                            api_model_name=api_model_name,
                            image_path=model_data["image_path"],
                            is_fallback_model=is_fallback,
                            is_default_model=is_default,
                            release_date=model_data.get("release_date"),
                            service_provider_id=provider_id
                        )
                        
                        model_result = self.model_service.create_model(model_create_data)
                        if model_result["success"]:
                            models_created += 1
                            logger.info(f"Created model: {model_name} (api_name: {api_model_name}) - model from model_constants.py now exists in database")
                        else:
                            error_msg = model_result.get('error', {}).get('message', 'Unknown error')
                            logger.warning(f"Failed to create model {model_name}: {error_msg}")
                            creation_errors.append(f"Creation failed for {model_name}: {error_msg}")
            
            # Deactivate models that exist in DB but not in constants
            for api_model_name, existing_model in existing_models_by_api_name.items():
                if api_model_name not in processed_api_model_names:
                    from app.schemas.ai_model import AiModelUpdate
                    
                    update_data = AiModelUpdate(is_active=False)
                    encoded_uuid = uuid_service.encode_uuid(existing_model.uuid)
                    update_result = self.model_service.update_model(encoded_uuid, update_data)
                    if update_result["success"]:
                        models_deactivated += 1
                        logger.info(f"Deactivated model: {existing_model.model_name} (not in model_constants.py)")
                    else:
                        error_msg = update_result.get('error', {}).get('message', 'Unknown error')
                        logger.warning(f"Failed to deactivate model {existing_model.model_name}: {error_msg}")
                        creation_errors.append(f"Deactivation failed for {existing_model.model_name}: {error_msg}")
            
            result_data = {
                "models_created": models_created,
                "models_updated": models_updated,
                "models_deactivated": models_deactivated
            }
            
            if creation_errors:
                result_data["errors"] = creation_errors
                logger.warning(f"Completed with {len(creation_errors)} errors during model processing")
            
            return {
                "success": True,
                "data": result_data,
                "message": f"Processed AI models: {models_created} created, {models_updated} updated, {models_deactivated} deactivated"
            }
            
        except Exception as e:
            logger.exception(f"Exception in _create_ai_models: {str(e)}")
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to create/update AI models: {str(e)}"
            )
