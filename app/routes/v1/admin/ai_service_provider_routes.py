"""
Admin AI Service Provider Routes
Provides administrative endpoints for AI service provider management.
"""

from fastapi import APIRouter, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.auth_service import AuthService
from app.services.ai_service_provider_service import AiServiceProviderService
from app.schemas.ai_service_provider import (
    AiServiceProviderResponse, 
    AiServiceProviderUpdate
)
from app.utils.response_handler import (
    create_success_response,
    handle_service_response,
    raise_http_exception
)
from app.constants.error_types import (
    ERROR_ADMIN_ACCESS_REQUIRED,
    ERROR_INVALID_ENCODED_UUID,
    ERROR_AI_SERVICE_PROVIDER_NOT_FOUND
)
import logging

router = APIRouter()
security = HTTPBearer()
logger = logging.getLogger(__name__)


@router.get("/service-providers")
def get_all_service_providers(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get all AI service providers with masked API keys.
    
    This endpoint is restricted to admin users only. Returns all service providers
    with their configuration details. API keys are masked showing only first 4 and last 6 characters.
    
    Args:
        credentials: HTTP Bearer token for authentication
        db: Database session
        
    Returns:
        Success response with list of service providers
        
    Raises:
        HTTPException: If authentication fails or user lacks admin privileges
    """
    try:
        auth_service = AuthService(db)
        access_token = credentials.credentials
        
        user_info = auth_service.require_admin_access(access_token)
        if not user_info:
            raise_http_exception(
                error_type=ERROR_ADMIN_ACCESS_REQUIRED,
                custom_message="Admin access is required to view service providers."
            )
        
        service = AiServiceProviderService(db)
        result = service.get_all_service_providers()
        
        if result.get("success"):
            providers_response = result.get("data", [])
            
            # Add related models information to each provider
            from app.repositories.ai_model_repository import AiModelRepository
            from app.models.ai_service_provider import AiServiceProvider as ProviderModel
            model_repo = AiModelRepository(db)
            
            enhanced_providers = []
            for provider_response in providers_response:
                # Convert Pydantic response to dict
                if hasattr(provider_response, 'model_dump'):
                    provider_dict = provider_response.model_dump()
                elif hasattr(provider_response, 'dict'):
                    provider_dict = provider_response.dict()
                else:
                    provider_dict = dict(provider_response)
                
                related_models = []
                # Get the provider name and fetch from database to get ID
                provider_name = provider_dict.get('name')
                if provider_name:
                    provider_model = db.query(ProviderModel).filter(ProviderModel.name == provider_name).first()
                    if provider_model:
                        # Get related models for this provider
                        models = model_repo.get_models_by_service_provider_id(provider_model.id)
                        for model in models:
                            model_dict = model.to_dict()
                            related_models.append(
                                {
                                    "uuid": model_dict["encoded_uuid"   ],
                                    "model_name": model_dict["model_name"],
                                    "is_active": model_dict["is_active"]
                                }
                            )
                    else:
                        related_models = []
                else:
                    related_models = []
                
                provider_dict["related_models"] = related_models
                enhanced_providers.append(provider_dict)
            
            return {
                "success": True,
                "data": enhanced_providers
            }
        else:
            raise_http_exception(
                error_type=result.get("error", {}).get("error_type", ERROR_AI_SERVICE_PROVIDER_NOT_FOUND),
                custom_message=result.get("error", {}).get("message", "Failed to retrieve service providers")
            )
    
    except Exception as e:
        logger.error(f"Error retrieving service providers: {str(e)}", exc_info=True)
        raise_http_exception(
            error_type="INTERNAL_SERVER_ERROR",
            custom_message="Failed to retrieve service providers. Please try again later."
        )


@router.put("/service-providers/{encoded_uuid}")
def update_service_provider(
    encoded_uuid: str,
    update_data: AiServiceProviderUpdate,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Update AI service provider configuration.
    
    This endpoint is restricted to admin users only. Updates service provider settings
    such as API key, system prompt, and active status. All fields are optional.
    
    Args:
        encoded_uuid: Encoded UUID of the service provider
        update_data: Update data containing optional fields (api_key, system_prompt, is_active)
        credentials: HTTP Bearer token for authentication
        db: Database session
        
    Returns:
        Success response with updated service provider data
        
    Raises:
        HTTPException: If authentication fails, user lacks admin privileges, or provider not found
    """
    try:
        auth_service = AuthService(db)
        access_token = credentials.credentials
        
        user_info = auth_service.require_admin_access(access_token)
        if not user_info:
            raise_http_exception(
                error_type=ERROR_ADMIN_ACCESS_REQUIRED,
                custom_message="Admin access is required to update service providers."
            )
        
        if not encoded_uuid or encoded_uuid.strip() == "":
            raise_http_exception(
                error_type=ERROR_INVALID_ENCODED_UUID,
                custom_message="Encoded UUID is required."
            )
        
        service = AiServiceProviderService(db)
        result = service.update_service_provider(encoded_uuid, update_data)
        
        if result.get("success"):
            return {
                "success": True,
                "data": result.get("data", {})
            }
        else:
            error_info = result.get("error", {})
            raise_http_exception(
                error_type=error_info.get("error_type", "INTERNAL_SERVER_ERROR"),
                custom_message=error_info.get("message", "Failed to update service provider")
            )
    
    except Exception as e:
        logger.error(f"Error updating service provider {encoded_uuid}: {str(e)}", exc_info=True)
        raise_http_exception(
            error_type="INTERNAL_SERVER_ERROR",
            custom_message="Failed to update service provider. Please try again later."
        )

