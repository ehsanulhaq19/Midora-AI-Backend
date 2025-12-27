import logging
from sqlalchemy.orm import Session
from typing import Dict, Any, List, Optional
from app.repositories.ai_service_provider_repository import AiServiceProviderRepository

logger = logging.getLogger(__name__)
from app.schemas.ai_service_provider import (
    AiServiceProviderCreate, AiServiceProviderUpdate, AiServiceProviderResponse,
    AiServiceProviderListResponse, AiServiceProviderDetailResponse
)
from app.utils.response_handler import create_error_response
from app.constants.error_types import (
    ERROR_AI_SERVICE_PROVIDER_NOT_FOUND, ERROR_AI_SERVICE_PROVIDER_ALREADY_EXISTS,
    ERROR_AI_SERVICE_PROVIDER_CREATION_FAILED, ERROR_AI_SERVICE_PROVIDER_UPDATE_FAILED,
    ERROR_AI_SERVICE_PROVIDER_DELETION_FAILED, ERROR_AI_SERVICE_PROVIDER_API_KEY_REQUIRED
)
from app.services.uuid_service import uuid_service


class AiServiceProviderService:
    """
    Service class for AI service provider management business logic.
    
    This service handles all AI service provider-related operations including creation,
    retrieval, updates, and deletion of AI service providers.
    """
    
    def __init__(self, db: Session):
        """
        Initialize AiServiceProviderService with database session and repository.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.provider_repo = AiServiceProviderRepository(db)

    def create_service_provider(self, provider_data: AiServiceProviderCreate) -> Dict[str, Any]:
        """
        Create a new AI service provider.
        
        Args:
            provider_data: Provider creation data
            
        Returns:
            Dict containing success status and provider data or error information
        """
        try:
            # Validate API key is provided
            if not provider_data.api_key or not provider_data.api_key.strip():
                return create_error_response(
                    ERROR_AI_SERVICE_PROVIDER_API_KEY_REQUIRED,
                    "API key is required for AI service provider"
                )

            # Check if provider name already exists
            if self.provider_repo.check_name_exists(provider_data.name):
                return create_error_response(
                    ERROR_AI_SERVICE_PROVIDER_ALREADY_EXISTS,
                    f"AI service provider with name '{provider_data.name}' already exists"
                )
            
            provider = self.provider_repo.create_service_provider(provider_data)
            return {
                "success": True,
                "data": AiServiceProviderResponse(**provider.to_dict()),
                "message": f"AI service provider '{provider.name}' created successfully"
            }
        except Exception as e:
            return create_error_response(
                ERROR_AI_SERVICE_PROVIDER_CREATION_FAILED,
                f"Failed to create AI service provider: {str(e)}"
            )

    def get_service_provider_by_uuid(self, encoded_uuid: str) -> Dict[str, Any]:
        """
        Get AI service provider by encoded UUID.
        
        Args:
            encoded_uuid: Encoded UUID of the provider
            
        Returns:
            Dict containing success status and provider data or error information
        """
        try:
            # Decode UUID
            decoded_uuid = uuid_service.decode_uuid(encoded_uuid)
            if not decoded_uuid:
                return create_error_response(
                    "INVALID_ENCODED_UUID",
                    "Invalid encoded UUID provided"
                )

            provider = self.provider_repo.get_service_provider_by_uuid(decoded_uuid)
            if not provider:
                return create_error_response(
                    ERROR_AI_SERVICE_PROVIDER_NOT_FOUND,
                    "AI service provider not found"
                )

            return {
                "success": True,
                "data": AiServiceProviderResponse(**provider.to_dict())
            }
        except Exception as e:
            return create_error_response(
                ERROR_AI_SERVICE_PROVIDER_NOT_FOUND,
                f"Failed to retrieve AI service provider: {str(e)}"
            )

    def get_service_provider_by_name(self, name: str) -> Dict[str, Any]:
        """
        Get AI service provider by name.
        
        Args:
            name: Provider name
            
        Returns:
            Dict containing success status and provider data or error information
        """
        try:
            provider = self.provider_repo.get_service_provider_by_name(name)
            if not provider:
                return create_error_response(
                    ERROR_AI_SERVICE_PROVIDER_NOT_FOUND,
                    f"AI service provider with name '{name}' not found"
                )

            return {
                "success": True,
                "data": AiServiceProviderResponse(**provider.to_dict())
            }
        except Exception as e:
            return create_error_response(
                ERROR_AI_SERVICE_PROVIDER_NOT_FOUND,
                f"Failed to retrieve AI service provider: {str(e)}"
            )

    def get_all_service_providers(self) -> Dict[str, Any]:
        """
        Get all AI service providers.
        
        Returns:
            Dict containing success status and list of providers or error information
        """
        try:
            providers = self.provider_repo.get_all_service_providers()
            provider_responses = [AiServiceProviderResponse(**provider.to_dict()) for provider in providers]
            
            return {
                "success": True,
                "data": provider_responses
            }
        except Exception as e:
            return {
                "success": False,
                "error": {
                    "error_type": ERROR_AI_SERVICE_PROVIDER_NOT_FOUND,
                    "message": f"Failed to retrieve AI service providers: {str(e)}"
                }
            }

    def get_default_model_for_provider(self, provider_name: str) -> Dict[str, Any]:
        """
        Get the default model for a specific AI service provider.
        
        Args:
            provider_name: Name of the AI service provider
            
        Returns:
            Dict containing success status and default model information or error
        """
        try:
            provider = self.provider_repo.get_service_provider_by_name(provider_name)
            if not provider:
                return create_error_response(
                    ERROR_AI_SERVICE_PROVIDER_NOT_FOUND,
                    f"AI service provider '{provider_name}' not found"
                )
            
            from app.repositories.ai_model_repository import AiModelRepository
            model_repo = AiModelRepository(self.db)
            
            models = model_repo.get_models_by_provider(provider_name)
            if not models:
                return create_error_response(
                    ERROR_AI_MODEL_NOT_FOUND,
                    f"No models found for provider '{provider_name}'"
                )
            
            default_model = None
            for model in models:
                if model.is_default_model and model.is_active:
                    default_model = model
                    break
            
            if not default_model:
                for model in models:
                    if model.is_active:
                        default_model = model
                        break
            
            if not default_model:
                return create_error_response(
                    ERROR_AI_MODEL_NOT_FOUND,
                    f"No active models found for provider '{provider_name}'"
                )
            
            return {
                "success": True,
                "data": {
                    "model_name": default_model.model_name,
                    "api_model_name": default_model.api_model_name,
                    "provider_name": provider.name,
                    "model_id": default_model.id,
                    "provider_id": provider.id
                }
            }
            
        except Exception as e:
            return create_error_response(
                ERROR_AI_SERVICE_PROVIDER_NOT_FOUND,
                f"Failed to get default model for provider: {str(e)}"
            )

    def get_all_service_providers_with_active_models(self, user_id: Optional[int] = None) -> Dict[str, Any]:
        """
        Get all AI service providers with their active models in a single database operation.
        Includes availability status for each model based on user credits if user_id is provided.
        
        Args:
            user_id: Optional user ID to check model availability based on credits
            
        Returns:
            Dict containing success status and list of providers with their active models or error information
        """
        try:
            providers_data = self.provider_repo.get_all_service_providers_with_active_models()
            
            if user_id:
                from app.services.user_available_ai_models_service import UserAvailableAiModelsService
                user_models_service = UserAvailableAiModelsService(self.db)
                user_available_models = user_models_service.get_user_available_ai_models(user_id)
                
                available_models_dict = {}
                for model in user_available_models:
                    model_uuid = model.get("uuid")
                    encoded_model_uuid = model.get("encoded_uuid")
                    if model_uuid:
                        available_models_dict[encoded_model_uuid] = {
                            "available": model.get("available", True),
                            "model_type": model.get("model_type", "low")
                        }
                
                for provider in providers_data:
                    if "active_models" in provider:
                        updated_models = []
                        for model in provider["active_models"]:
                            try:
                                if hasattr(model, 'model_dump'):
                                    model_dict = model.model_dump()
                                elif hasattr(model, 'dict'):
                                    model_dict = model.dict()
                                elif isinstance(model, dict):
                                    model_dict = model.copy()
                                else:
                                    model_dict = {}
                                
                                model_uuid = model_dict.get("uuid")
                                if model_uuid and model_uuid in available_models_dict:
                                    model_dict["available"] = available_models_dict[model_uuid]["available"]
                                    model_dict["model_type"] = available_models_dict[model_uuid].get("model_type", "low")
                                else:
                                    model_dict["available"] = True
                                    output_cost = float(model_dict.get("output_cost_per_million", 0) or 0)
                                    if output_cost > 5:
                                        model_dict["model_type"] = "high"
                                    elif output_cost > 1:
                                        model_dict["model_type"] = "medium"
                                    else:
                                        model_dict["model_type"] = "low"
                                
                                updated_models.append(model_dict)
                            except Exception as e:
                                logger.error(f"Error processing model for availability: {str(e)}")
                                if isinstance(model, dict):
                                    model_dict = model.copy()
                                else:
                                    model_dict = {}
                                model_dict["available"] = True
                                output_cost = float(model_dict.get("output_cost_per_million", 0) or 0)
                                if output_cost > 5:
                                    model_dict["model_type"] = "high"
                                elif output_cost > 1:
                                    model_dict["model_type"] = "medium"
                                else:
                                    model_dict["model_type"] = "low"
                                updated_models.append(model_dict)
                        
                        updated_models.sort(key=lambda x: (x.get("id", 0), x.get("model_name", "")))
                        provider["active_models"] = updated_models
            
            return {
                "success": True,
                "data": providers_data
            }
        except Exception as e:
            return {
                "success": False,
                "error": {
                    "error_type": ERROR_AI_SERVICE_PROVIDER_NOT_FOUND,
                    "message": f"Failed to retrieve AI service providers with active models: {str(e)}"
                }
            }

    def update_service_provider(self, encoded_uuid: str, update_data: AiServiceProviderUpdate) -> Dict[str, Any]:
        """
        Update AI service provider by encoded UUID.
        
        Args:
            encoded_uuid: Encoded UUID of the provider
            update_data: Provider update data
            
        Returns:
            Dict containing success status and updated provider data or error information
        """
        try:
            # Decode UUID
            decoded_uuid = uuid_service.decode_uuid(encoded_uuid)
            if not decoded_uuid:
                return create_error_response(
                    "INVALID_ENCODED_UUID",
                    "Invalid encoded UUID provided"
                )

            # Get provider by UUID
            provider = self.provider_repo.get_service_provider_by_uuid(decoded_uuid)
            if not provider:
                return create_error_response(
                    ERROR_AI_SERVICE_PROVIDER_NOT_FOUND,
                    "AI service provider not found"
                )

            # Check if new name already exists (if name is being updated)
            if update_data.name and update_data.name != provider.name:
                if self.provider_repo.check_name_exists(update_data.name, exclude_id=provider.id):
                    return create_error_response(
                        ERROR_AI_SERVICE_PROVIDER_ALREADY_EXISTS,
                        f"AI service provider with name '{update_data.name}' already exists"
                    )

            # Validate API key if provided
            if update_data.api_key is not None and not update_data.api_key.strip():
                return create_error_response(
                    ERROR_AI_SERVICE_PROVIDER_API_KEY_REQUIRED,
                    "API key cannot be empty"
                )

            updated_provider = self.provider_repo.update_service_provider(provider.id, update_data)
            if not updated_provider:
                return create_error_response(
                    ERROR_AI_SERVICE_PROVIDER_UPDATE_FAILED,
                    "Failed to update AI service provider"
                )

            return {
                "success": True,
                "data": AiServiceProviderResponse(**updated_provider.to_dict()),
                "message": f"AI service provider '{updated_provider.name}' updated successfully"
            }
        except Exception as e:
            return create_error_response(
                ERROR_AI_SERVICE_PROVIDER_UPDATE_FAILED,
                f"Failed to update AI service provider: {str(e)}"
            )

    def delete_service_provider(self, encoded_uuid: str) -> Dict[str, Any]:
        """
        Delete AI service provider by encoded UUID.
        
        Args:
            encoded_uuid: Encoded UUID of the provider
            
        Returns:
            Dict containing success status or error information
        """
        try:
            # Decode UUID
            decoded_uuid = uuid_service.decode_uuid(encoded_uuid)
            if not decoded_uuid:
                return create_error_response(
                    "INVALID_ENCODED_UUID",
                    "Invalid encoded UUID provided"
                )

            # Get provider by UUID
            provider = self.provider_repo.get_service_provider_by_uuid(decoded_uuid)
            if not provider:
                return create_error_response(
                    ERROR_AI_SERVICE_PROVIDER_NOT_FOUND,
                    "AI service provider not found"
                )

            # Check if provider has associated models
            from app.repositories.ai_model_repository import AiModelRepository
            model_repo = AiModelRepository(self.db)
            associated_models = model_repo.get_models_by_service_provider_id(provider.id)
            if associated_models:
                return create_error_response(
                    ERROR_AI_SERVICE_PROVIDER_DELETION_FAILED,
                    f"Cannot delete AI service provider '{provider.name}' because it has {len(associated_models)} associated models. Please delete the models first."
                )

            success = self.provider_repo.delete_service_provider(provider.id)
            if not success:
                return create_error_response(
                    ERROR_AI_SERVICE_PROVIDER_DELETION_FAILED,
                    "Failed to delete AI service provider"
                )

            return {
                "success": True,
                "message": f"AI service provider '{provider.name}' deleted successfully"
            }
        except Exception as e:
            return create_error_response(
                ERROR_AI_SERVICE_PROVIDER_DELETION_FAILED,
                f"Failed to delete AI service provider: {str(e)}"
            )
