from sqlalchemy.orm import Session
from typing import Dict, Any, List, Optional
from app.repositories.ai_model_repository import AiModelRepository
from app.repositories.ai_service_provider_repository import AiServiceProviderRepository
from app.schemas.ai_model import (
    AiModelCreate, AiModelUpdate, AiModelResponse, AiModelListResponse,
    AiModelDetailResponse, AiModelByProviderResponse, AiModelDefaultAndFallbackResponse
)
from app.utils.response_handler import create_error_response
from app.constants.error_types import (
    ERROR_AI_MODEL_NOT_FOUND, ERROR_AI_MODEL_ALREADY_EXISTS,
    ERROR_AI_MODEL_CREATION_FAILED, ERROR_AI_MODEL_UPDATE_FAILED,
    ERROR_AI_MODEL_DELETION_FAILED, ERROR_AI_SERVICE_PROVIDER_NOT_FOUND
)
from app.services.uuid_service import uuid_service


class AiModelService:
    """
    Service class for AI model management business logic.
    
    This service handles all AI model-related operations including creation,
    retrieval, updates, and deletion of AI models.
    """
    
    def __init__(self, db: Session):
        """
        Initialize AiModelService with database session and repository.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.model_repo = AiModelRepository(db)
        self.provider_repo = AiServiceProviderRepository(db)

    def create_model(self, model_data: AiModelCreate) -> Dict[str, Any]:
        """
        Create a new AI model.
        
        Args:
            model_data: Model creation data
            
        Returns:
            Dict containing success status and model data or error information
        """
        try:
            # Validate service provider exists
            provider = self.provider_repo.get_service_provider_by_id(model_data.service_provider_id)
            if not provider:
                return create_error_response(
                    ERROR_AI_SERVICE_PROVIDER_NOT_FOUND,
                    "AI service provider not found"
                )

            # Check if model name already exists
            if self.model_repo.check_model_name_exists(model_data.model_name):
                return create_error_response(
                    ERROR_AI_MODEL_ALREADY_EXISTS,
                    f"AI model with name '{model_data.model_name}' already exists"
                )

            # Check if API model name already exists
            if self.model_repo.check_api_model_name_exists(model_data.api_model_name):
                return create_error_response(
                    ERROR_AI_MODEL_ALREADY_EXISTS,
                    f"AI model with API name '{model_data.api_model_name}' already exists"
                )

            # If setting as default or fallback, unset existing ones for the same provider
            if model_data.is_default_model:
                existing_default = self.model_repo.get_default_model_by_provider(model_data.provider)
                if existing_default:
                    # Unset the existing default
                    existing_default.is_default_model = False
                    self.db.commit()

            if model_data.is_fallback_model:
                existing_fallback = self.model_repo.get_fallback_model_by_provider(model_data.provider)
                if existing_fallback:
                    # Unset the existing fallback
                    existing_fallback.is_fallback_model = False
                    self.db.commit()
            
            model = self.model_repo.create_model(model_data)
            return {
                "success": True,
                "data": AiModelResponse(**model.to_dict()),
                "message": f"AI model '{model.model_name}' created successfully"
            }
        except Exception as e:
            return create_error_response(
                ERROR_AI_MODEL_CREATION_FAILED,
                f"Failed to create AI model: {str(e)}"
            )

    def get_model_by_uuid(self, encoded_uuid: str) -> Dict[str, Any]:
        """
        Get AI model by encoded UUID.
        
        Args:
            encoded_uuid: Encoded UUID of the model
            
        Returns:
            Dict containing success status and model data or error information
        """
        try:
            # Decode UUID
            decoded_uuid = uuid_service.decode_uuid(encoded_uuid)
            if not decoded_uuid:
                return create_error_response(
                    "INVALID_ENCODED_UUID",
                    "Invalid encoded UUID provided"
                )

            model = self.model_repo.get_model_by_uuid(decoded_uuid)
            if not model:
                return create_error_response(
                    ERROR_AI_MODEL_NOT_FOUND,
                    "AI model not found"
                )

            return {
                "success": True,
                "data": AiModelResponse(**model.to_dict())
            }
        except Exception as e:
            return create_error_response(
                ERROR_AI_MODEL_NOT_FOUND,
                f"Failed to retrieve AI model: {str(e)}"
            )

    def get_model_by_name(self, model_name: str) -> Dict[str, Any]:
        """
        Get AI model by model name.
        
        Args:
            model_name: Model name
            
        Returns:
            Dict containing success status and model data or error information
        """
        try:
            model = self.model_repo.get_model_by_name(model_name)
            if not model:
                return create_error_response(
                    ERROR_AI_MODEL_NOT_FOUND,
                    f"AI model with name '{model_name}' not found"
                )

            return {
                "success": True,
                "data": AiModelResponse(**model.to_dict())
            }
        except Exception as e:
            return create_error_response(
                ERROR_AI_MODEL_NOT_FOUND,
                f"Failed to retrieve AI model: {str(e)}"
            )

    def get_model_by_api_name(self, api_model_name: str) -> Dict[str, Any]:
        """
        Get AI model by API model name.
        
        Args:
            api_model_name: API model name
            
        Returns:
            Dict containing success status and model data or error information
        """
        try:
            model = self.model_repo.get_model_by_api_name(api_model_name)
            if not model:
                return create_error_response(
                    ERROR_AI_MODEL_NOT_FOUND,
                    f"AI model with API name '{api_model_name}' not found"
                )

            return {
                "success": True,
                "data": AiModelResponse(**model.to_dict())
            }
        except Exception as e:
            return create_error_response(
                ERROR_AI_MODEL_NOT_FOUND,
                f"Failed to retrieve AI model: {str(e)}"
            )

    def get_models_by_provider(self, provider_name: str) -> Dict[str, Any]:
        """
        Get all AI models for a specific provider.
        
        Args:
            provider_name: Provider name
            
        Returns:
            Dict containing success status and list of models or error information
        """
        try:
            models = self.model_repo.get_models_by_provider(provider_name)
            model_responses = [AiModelResponse(**model.to_dict()) for model in models]
            
            return {
                "success": True,
                "data": model_responses
            }
        except Exception as e:
            return create_error_response(
                ERROR_AI_MODEL_NOT_FOUND,
                f"Failed to retrieve AI models for provider '{provider_name}': {str(e)}"
            )

    def get_active_models_by_service_provider_uuid(self, service_provider_uuid: str) -> Dict[str, Any]:
        """
        Get all active AI models for a specific service provider UUID.
        
        Args:
            service_provider_uuid: UUID of the service provider
            
        Returns:
            Dict containing success status and active models or error information
        """
        try:
            models = self.model_repo.get_active_models_by_service_provider_uuid(service_provider_uuid)
            
            return {
                "success": True,
                "data": models
            }
        except Exception as e:
            return {
                "success": False,
                "error": {
                    "error_type": ERROR_AI_MODEL_NOT_FOUND,
                    "message": f"Failed to retrieve active AI models for service provider '{service_provider_uuid}': {str(e)}"
                }
            }

    def get_default_and_fallback_models(self) -> Dict[str, Any]:
        """
        Get default and fallback models for all providers.
        
        Returns:
            Dict containing success status and default/fallback models or error information
        """
        try:
            models_dict = self.model_repo.get_provider_default_and_fallback_models()
            
            # Convert to response format
            response_data = {}
            for provider, models in models_dict.items():
                response_data[provider] = {
                    'default': AiModelResponse(**models['default'].to_dict()) if models['default'] else None,
                    'fallback': AiModelResponse(**models['fallback'].to_dict()) if models['fallback'] else None
                }
            
            return {
                "success": True,
                "data": response_data
            }
        except Exception as e:
            return create_error_response(
                ERROR_AI_MODEL_NOT_FOUND,
                f"Failed to retrieve default and fallback models: {str(e)}"
            )

    def get_models_by_category(self, generation_category: str) -> Dict[str, Any]:
        """
        Get all AI models that support a specific generation category.
        
        Args:
            generation_category: Generation category (e.g., "text", "multimodal")
            
        Returns:
            Dict containing success status and list of models or error information
        """
        try:
            models = self.model_repo.get_models_by_category(generation_category)
            model_responses = [AiModelResponse(**model.to_dict()) for model in models]
            
            return {
                "success": True,
                "data": model_responses
            }
        except Exception as e:
            return create_error_response(
                ERROR_AI_MODEL_NOT_FOUND,
                f"Failed to retrieve AI models for category '{generation_category}': {str(e)}"
            )

    def get_all_models(self) -> Dict[str, Any]:
        """
        Get all AI models.
        
        Returns:
            Dict containing success status and list of models or error information
        """
        try:
            models = self.model_repo.get_all_models()
            model_responses = [AiModelResponse(**model.to_dict()) for model in models]
            
            return {
                "success": True,
                "data": model_responses
            }
        except Exception as e:
            return create_error_response(
                ERROR_AI_MODEL_NOT_FOUND,
                f"Failed to retrieve AI models: {str(e)}"
            )

    def update_model(self, encoded_uuid: str, update_data: AiModelUpdate) -> Dict[str, Any]:
        """
        Update AI model by encoded UUID.
        
        Args:
            encoded_uuid: Encoded UUID of the model
            update_data: Model update data
            
        Returns:
            Dict containing success status and updated model data or error information
        """
        try:
            # Decode UUID
            decoded_uuid = uuid_service.decode_uuid(encoded_uuid)
            if not decoded_uuid:
                return create_error_response(
                    "INVALID_ENCODED_UUID",
                    "Invalid encoded UUID provided"
                )

            # Get model by UUID
            model = self.model_repo.get_model_by_uuid(decoded_uuid)
            if not model:
                return create_error_response(
                    ERROR_AI_MODEL_NOT_FOUND,
                    "AI model not found"
                )

            # Check if new model name already exists (if model name is being updated)
            if update_data.model_name and update_data.model_name != model.model_name:
                if self.model_repo.check_model_name_exists(update_data.model_name, exclude_id=model.id):
                    return create_error_response(
                        ERROR_AI_MODEL_ALREADY_EXISTS,
                        f"AI model with name '{update_data.model_name}' already exists"
                    )

            # Check if new API model name already exists (if API model name is being updated)
            if update_data.api_model_name and update_data.api_model_name != model.api_model_name:
                if self.model_repo.check_api_model_name_exists(update_data.api_model_name, exclude_id=model.id):
                    return create_error_response(
                        ERROR_AI_MODEL_ALREADY_EXISTS,
                        f"AI model with API name '{update_data.api_model_name}' already exists"
                    )

            # Validate service provider exists (if service provider is being updated)
            if update_data.service_provider_id and update_data.service_provider_id != model.service_provider_id:
                provider = self.provider_repo.get_service_provider_by_id(update_data.service_provider_id)
                if not provider:
                    return create_error_response(
                        ERROR_AI_SERVICE_PROVIDER_NOT_FOUND,
                        "AI service provider not found"
                    )

            # Handle default/fallback model updates
            provider_name = update_data.provider or model.provider
            if update_data.is_default_model:
                existing_default = self.model_repo.get_default_model_by_provider(provider_name)
                if existing_default and existing_default.id != model.id:
                    existing_default.is_default_model = False
                    self.db.commit()

            if update_data.is_fallback_model:
                existing_fallback = self.model_repo.get_fallback_model_by_provider(provider_name)
                if existing_fallback and existing_fallback.id != model.id:
                    existing_fallback.is_fallback_model = False
                    self.db.commit()

            updated_model = self.model_repo.update_model(model.id, update_data)
            if not updated_model:
                return create_error_response(
                    ERROR_AI_MODEL_UPDATE_FAILED,
                    "Failed to update AI model"
                )

            return {
                "success": True,
                "data": AiModelResponse(**updated_model.to_dict()),
                "message": f"AI model '{updated_model.model_name}' updated successfully"
            }
        except Exception as e:
            return create_error_response(
                ERROR_AI_MODEL_UPDATE_FAILED,
                f"Failed to update AI model: {str(e)}"
            )

    def delete_model(self, encoded_uuid: str) -> Dict[str, Any]:
        """
        Delete AI model by encoded UUID.
        
        Args:
            encoded_uuid: Encoded UUID of the model
            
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

            # Get model by UUID
            model = self.model_repo.get_model_by_uuid(decoded_uuid)
            if not model:
                return create_error_response(
                    ERROR_AI_MODEL_NOT_FOUND,
                    "AI model not found"
                )

            success = self.model_repo.delete_model(model.id)
            if not success:
                return create_error_response(
                    ERROR_AI_MODEL_DELETION_FAILED,
                    "Failed to delete AI model"
                )

            return {
                "success": True,
                "message": f"AI model '{model.model_name}' deleted successfully"
            }
        except Exception as e:
            return create_error_response(
                ERROR_AI_MODEL_DELETION_FAILED,
                f"Failed to delete AI model: {str(e)}"
            )
