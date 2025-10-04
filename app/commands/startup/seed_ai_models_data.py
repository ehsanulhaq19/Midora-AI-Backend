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
            logger.info(f"Created {data.get('providers_created', 0)} service providers, "
                       f"{data.get('models_created', 0)} AI models")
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
                "errors": []
            }
            
            # Create service providers first
            providers_result = self._create_service_providers()
            if providers_result["success"]:
                results["providers_created"] = providers_result["data"]["providers_created"]
            else:
                results["errors"].append(f"Service providers creation failed: {providers_result.get('error', {}).get('message', 'Unknown error')}")
            
            # Create AI models
            models_result = self._create_ai_models()
            if models_result["success"]:
                results["models_created"] = models_result["data"]["models_created"]
            else:
                results["errors"].append(f"AI models creation failed: {models_result.get('error', {}).get('message', 'Unknown error')}")
            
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
        Create AI models based on ALL_MODELS constant.
        
        Returns:
            Dict containing success status and creation results
        """
        try:
            models_created = 0
            
            # Get provider ID mapping
            provider_id_map = {}
            for provider_name in PROVIDERS.values():
                provider = self.provider_service.provider_repo.get_service_provider_by_name(provider_name)
                if provider:
                    provider_id_map[provider_name] = provider.id
            
            for provider_name, models_list in ALL_MODELS.items():
                provider_id = provider_id_map.get(provider_name)
                if not provider_id:
                    logger.warning(f"Provider ID not found for {provider_name}, skipping models")
                    continue
                
                for model_data in models_list:
                    # Check if model already exists
                    existing_model = self.model_service.model_repo.get_model_by_name(model_data["model_name"])
                    if existing_model:
                        continue
                    
                    # Determine if this is a default or fallback model
                    is_default = DEFAULT_MODELS.get(provider_name) == model_data["model_name"]
                    is_fallback = FALLBACK_MODELS.get(provider_name) == model_data["model_name"]
                    
                    model_create_data = AiModelCreate(
                        model_name=model_data["model_name"],
                        capability=model_data["capability"],
                        input_cost_per_million=str(model_data["input_cost_per_million"]),
                        output_cost_per_million=str(model_data["output_cost_per_million"]),
                        provider=model_data["provider"],
                        api_model_name=model_data["api_model_name"],
                        generation_category=model_data["generation_category"],
                        image_path=model_data["image_path"],
                        is_fallback_model=is_fallback,
                        is_default_model=is_default,
                        service_provider_id=provider_id
                    )
                    
                    model_result = self.model_service.create_model(model_create_data)
                    if model_result["success"]:
                        models_created += 1
                    else:
                        logger.warning(f"Failed to create model {model_data['model_name']}: {model_result.get('error', {}).get('message', 'Unknown error')}")
            
            return {
                "success": True,
                "data": {
                    "models_created": models_created
                },
                "message": f"Created {models_created} AI models"
            }
            
        except Exception as e:
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to create AI models: {str(e)}"
            )
