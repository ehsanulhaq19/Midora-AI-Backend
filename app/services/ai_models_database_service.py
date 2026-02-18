"""
AI Models Database Service
Provides AI models and service provider data from database instead of constants
"""

from sqlalchemy.orm import Session
from typing import Dict, List, Optional, Any
from app.repositories.ai_model_repository import AiModelRepository
from app.repositories.ai_service_provider_repository import AiServiceProviderRepository
from app.models.ai_model import AiModel
from app.models.ai_service_provider import AiServiceProvider


class AiModelsDatabaseService:
    """
    Service for retrieving AI models and service provider data from database.
    
    This service provides the same functionality as model_constants.py but
    retrieves data from the database instead of constants.
    """
    
    def __init__(self, db: Session):
        """
        Initialize AiModelsDatabaseService with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.model_repo = AiModelRepository(db)
        self.provider_repo = AiServiceProviderRepository(db)

    def get_all_models_by_provider(self) -> Dict[str, List[Dict[str, Any]]]:
        """
        Get all models organized by provider, similar to ALL_MODELS constant.
        
        Returns:
            Dict with provider names as keys and lists of model data as values
        """
        all_models = self.model_repo.get_all_models()
        models_by_provider = {}
        
        for model in all_models:
            provider = model.provider
            if provider not in models_by_provider:
                models_by_provider[provider] = []
            
            model_data = {
                "model_name": model.model_name,
                "capability": model.capability,
                "input_cost_per_million": model.input_cost_per_million,
                "output_cost_per_million": model.output_cost_per_million,
                "provider": model.provider,
                "api_model_name": model.api_model_name,
                "generation_category": model.generation_category,
                "image_path": model.image_path,
                "is_fallback_model": model.is_fallback_model,
                "is_default_model": model.is_default_model
            }
            models_by_provider[provider].append(model_data)
        
        return models_by_provider

    def get_default_models(self) -> Dict[str, str]:
        """
        Get default models for each provider, similar to DEFAULT_MODELS constant.
        
        Returns:
            Dict with provider names as keys and default model names as values
        """
        default_models = {}
        providers = self._get_unique_providers()
        
        for provider in providers:
            default_model = self.model_repo.get_default_model_by_provider(provider)
            if default_model:
                default_models[provider] = default_model.model_name
        
        return default_models

    def get_fallback_models(self) -> Dict[str, str]:
        """
        Get fallback models for each provider, similar to FALLBACK_MODELS constant.
        
        Returns:
            Dict with provider names as keys and fallback model names as values
        """
        fallback_models = {}
        providers = self._get_unique_providers()
        
        for provider in providers:
            fallback_model = self.model_repo.get_fallback_model_by_provider(provider)
            if fallback_model:
                fallback_models[provider] = fallback_model.model_name
        
        return fallback_models

    def get_providers(self) -> Dict[str, str]:
        """
        Get all providers, similar to PROVIDERS constant.
        
        Returns:
            Dict with provider keys and names
        """
        providers = self.provider_repo.get_all_service_providers()
        providers_dict = {}
        
        for i, provider in enumerate(providers, 1):
            provider_key = provider.name.upper().replace(" ", "_")
            providers_dict[provider_key] = provider.name
        
        return providers_dict

    def get_model_by_name(self, model_name: str) -> Optional[AiModel]:
        """
        Get AI model by model name.
        
        Args:
            model_name: Model name to search for
            
        Returns:
            AiModel object if found, None otherwise
        """
        return self.model_repo.get_model_by_name(model_name)

    def get_model_by_api_name(self, api_model_name: str) -> Optional[AiModel]:
        """
        Get AI model by API model name.
        
        Args:
            api_model_name: API model name to search for
            
        Returns:
            AiModel object if found, None otherwise
        """
        return self.model_repo.get_model_by_api_name(api_model_name)

    def get_default_model_for_provider(self, provider_name: str) -> Optional[AiModel]:
        """
        Get default model for a specific provider.
        
        Args:
            provider_name: Provider name
            
        Returns:
            AiModel object if found, None otherwise
        """
        return self.model_repo.get_default_model_by_provider(provider_name)

    def get_fallback_model_for_provider(self, provider_name: str) -> Optional[AiModel]:
        """
        Get fallback model for a specific provider.
        
        Args:
            provider_name: Provider name
            
        Returns:
            AiModel object if found, None otherwise
        """
        return self.model_repo.get_fallback_model_by_provider(provider_name)

    def get_models_by_provider(self, provider_name: str) -> List[AiModel]:
        """
        Get all models for a specific provider.
        
        Args:
            provider_name: Provider name
            
        Returns:
            List of AiModel objects
        """
        return self.model_repo.get_models_by_provider(provider_name)

    def get_provider_by_name(self, provider_name: str) -> Optional[AiServiceProvider]:
        """
        Get service provider by name.
        
        Args:
            provider_name: Provider name
            
        Returns:
            AiServiceProvider object if found, None otherwise
        """
        return self.provider_repo.get_service_provider_by_name(provider_name)

    def get_provider_api_key(self, provider_name: str) -> Optional[str]:
        """
        Get API key for a specific provider.
        
        Args:
            provider_name: Provider name
            
        Returns:
            API key string if found, None otherwise
        """
        provider = self.get_provider_by_name(provider_name)
        return provider.api_key if provider else None

    def _get_unique_providers(self) -> List[str]:
        """
        Get list of unique provider names.
        
        Returns:
            List of provider names
        """
        providers = self.provider_repo.get_all_service_providers()
        return [provider.name for provider in providers]

    def get_category_provider_mapping(self) -> Dict[str, Optional[str]]:
        """
        Get category to provider mapping, similar to CATEGORY_PROVIDER_MAPPING constant.
        
        Returns:
            Dict with categories as keys and provider names as values
        """
        # This mapping is business logic and should remain as constants
        # or be moved to a configuration table in the future
        # Hardcoded mapping to avoid circular imports
        return {
            "code": "Claude",
            "creative": "Gemini", 
            "analytical": "OpenAI",
            "general": "OpenAI",
            "unethical": None,  # No provider for unethical queries
        }

    def get_query_categories(self) -> Dict[str, str]:
        """
        Get query categories, similar to QUERY_CATEGORIES constant.
        
        Returns:
            Dict with category keys and values
        """
        # This is business logic and should remain as constants
        # or be moved to a configuration table in the future
        # Hardcoded mapping to avoid circular imports
        return {
            "CODE": "code",
            "CREATIVE": "creative",
            "ANALYTICAL": "analytical",
            "GENERAL": "general",
            "UNETHICAL": "unethical",
        }

    def get_fallback_provider(self) -> str:
        """
        Get fallback provider, similar to FALLBACK_PROVIDER constant.
        
        Returns:
            Fallback provider name
        """
        # This is business logic and should remain as constants
        # or be moved to a configuration table in the future
        # Hardcoded mapping to avoid circular imports
        return "DeepSeek"

    def get_max_tokens_for_model(self, model_name: str, provider: str) -> int:
        """
        Get maximum tokens for a specific model and provider.
        
        Args:
            model_name: Model name
            provider: Provider name
            
        Returns:
            Maximum tokens for the model
        """
        model = self.model_repo.get_model_by_name(model_name)
        if model and model.provider == provider:
            # Parse cost strings to determine token limits
            # This is a simplified approach - in production, you might want to store token limits in the database
            if "gpt-4o" in model.api_model_name.lower():
                return 4000
            elif "gpt-4-turbo" in model.api_model_name.lower():
                return 4000
            elif "gpt-3.5-turbo" in model.api_model_name.lower():
                return 4000
            elif "gemini" in model.api_model_name.lower():
                return 4000
            elif "claude" in model.api_model_name.lower():
                return 4000
            elif "deepseek" in model.api_model_name.lower():
                return 4000
        
        # Default fallback
        return 4000

    def get_default_max_tokens_for_provider(self, provider: str) -> int:
        """
        Get default maximum tokens for a provider.
        
        Args:
            provider: Provider name
            
        Returns:
            Default maximum tokens for the provider
        """
        # Provider-specific defaults
        defaults = {
            "OpenAI": 4000,
            "Gemini": 8000,
            "Claude": 4000,
            "DeepSeek": 4000
        }
        return defaults.get(provider, 4000)

    def validate_model_for_provider(self, model_name: str, provider: str) -> bool:
        """
        Validate if a model belongs to a specific provider.
        
        Args:
            model_name: Model name to validate
            provider: Provider name
            
        Returns:
            True if model is valid for provider, False otherwise
        """
        model = self.model_repo.get_model_by_name(model_name)
        return model is not None and model.provider == provider and model.is_active

    def get_api_model_name(self, model_name: str) -> Optional[str]:
        """
        Get the API model name for a given model name.
        
        Args:
            model_name: Display model name
            
        Returns:
            API model name or None if not found
        """
        model = self.model_repo.get_model_by_name(model_name)
        return model.api_model_name if model else None

    def get_provider_api_key(self, provider_name: str) -> Optional[str]:
        """
        Get API key for a specific provider.
        
        Args:
            provider_name: Provider name
            
        Returns:
            API key string if found, None otherwise
        """
        provider = self.provider_repo.get_service_provider_by_name(provider_name)
        return provider.api_key if provider else None

    def get_active_models_for_provider(self, provider_name: str) -> List[AiModel]:
        """
        Get all active models for a specific provider.
        
        Args:
            provider_name: Provider name
            
        Returns:
            List of active AI models for the provider
        """
        return self.model_repo.get_active_models_by_provider(provider_name)

    def get_model_by_api_name(self, api_model_name: str) -> Optional[AiModel]:
        """
        Get AI model by API model name.
        
        Args:
            api_model_name: API model name to search for
            
        Returns:
            AiModel object if found, None otherwise
        """
        return self.model_repo.get_model_by_api_name(api_model_name)
