"""
AI Service Provider Image Path Seeding Command
Handles adding image paths to existing AI service providers during application startup
"""

import logging
from sqlalchemy.orm import Session
from typing import Dict, Any
from app.core.database import SessionLocal
from app.services.ai_service_provider_service import AiServiceProviderService
from app.repositories.ai_service_provider_repository import AiServiceProviderRepository
from app.schemas.ai_service_provider import AiServiceProviderUpdate
from app.utils.response_handler import create_error_response
from app.services.uuid_service import UUIDService

logger = logging.getLogger(__name__)

"""
Provider image path mappings for visual identification in admin panel.
These paths correspond to static image files in the public/images or app/static/logo directories.
"""
PROVIDER_IMAGE_PATHS = {
    "OpenAI": "/images/providers/openai.png",
    "Claude": "/images/providers/anthropic.png",
    "Gemini": "/images/providers/google.png",
    "DeepSeek": "/images/providers/deepseek.png",
}


def seed_ai_service_provider_image_paths_command():
    """
    Seed image paths for all existing AI service providers on application startup.
    This command should be called during application initialization.
    """
    try:
        db = SessionLocal()
        seeder = AiServiceProviderImagePathSeeder(db)
        
        result = seeder.seed_image_paths()
        
        if result.get("success"):
            data = result.get("data", {})
            logger.info(f"AI service provider image paths seeding: {result.get('message')}")
            logger.info(f"Updated {data.get('providers_updated', 0)} service providers with image paths")
        else:
            logger.error(f"AI service provider image paths seeding failed: {result.get('error', {}).get('message', 'Unknown error')}")
            
    except Exception as e:
        logger.error(f"Error during AI service provider image paths seeding: {e}")
    finally:
        db.close()


class AiServiceProviderImagePathSeeder:
    """
    Class for seeding image paths to existing AI service providers on application startup.
    
    This class handles updating all existing AI service providers with appropriate image paths
    based on the provider name and predefined image path mappings.
    """
    
    def __init__(self, db: Session):
        """
        Initialize AiServiceProviderImagePathSeeder with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.provider_service = AiServiceProviderService(db)
        self.provider_repo = AiServiceProviderRepository(db)

    def seed_image_paths(self) -> Dict[str, Any]:
        """
        Add image paths to all existing AI service providers.
        
        Returns:
            Dict containing success status and seeding results
        """
        try:
            results = {
                "providers_updated": 0,
                "errors": []
            }
            
            uuid_service = UUIDService()
            
            # Get all existing providers
            all_providers = self.provider_repo.get_all_service_providers()
            
            if not all_providers:
                return {
                    "success": True,
                    "data": results,
                    "message": "No service providers found to seed"
                }
            
            for provider in all_providers:
                try:
                    # Get image path from mapping, use default if not found
                    image_path = PROVIDER_IMAGE_PATHS.get(provider.name)
                    
                    # Only update if image_path is None or empty
                    if not provider.image_path and image_path:
                        update_data = AiServiceProviderUpdate(
                            image_path=image_path,
                            is_active=True
                        )
                        
                        # Encode UUID for update
                        encoded_uuid = uuid_service.encode_uuid(provider.uuid)
                        update_result = self.provider_service.update_service_provider(encoded_uuid, update_data)
                        if update_result.get("success"):
                            results["providers_updated"] += 1
                            logger.info(f"Updated provider '{provider.name}' with image path: {image_path}")
                        else:
                            error_msg = update_result.get('error', {}).get('message', 'Unknown error')
                            logger.warning(f"Failed to update image path for provider '{provider.name}': {error_msg}")
                            results["errors"].append(f"Update failed for {provider.name}: {error_msg}")
                
                except Exception as e:
                    error_msg = str(e)
                    logger.warning(f"Error processing provider '{provider.name}': {error_msg}")
                    results["errors"].append(f"Error processing {provider.name}: {error_msg}")
            
            if results["errors"]:
                return {
                    "success": True,
                    "data": results,
                    "message": f"AI service provider image paths seeding completed with {len(results['errors'])} errors"
                }
            
            return {
                "success": True,
                "data": results,
                "message": f"AI service provider image paths seeded successfully. Updated {results['providers_updated']} providers."
            }
            
        except Exception as e:
            logger.exception(f"Exception in seed_image_paths: {str(e)}")
            return create_error_response(
                "INTERNAL_SERVER_ERROR",
                f"Failed to seed AI service provider image paths: {str(e)}"
            )

