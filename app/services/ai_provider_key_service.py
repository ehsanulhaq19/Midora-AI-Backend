"""
AI Provider Key Service
Fetches API keys for AI service providers from the database
"""

from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from app.models.ai_service_provider import AiServiceProvider
import logging

logger = logging.getLogger(__name__)


class AIProviderKeyService:
    """
    Service to fetch and manage API keys for AI providers from database
    """
    
    # Provider name mappings between constants and database
    PROVIDER_NAMES = {
        "OpenAI": "OpenAI",
        "Claude": "Claude",
        "Gemini": "Gemini",
        "DeepSeek": "DeepSeek",
    }
    
    def __init__(self, db_session: Session):
        """
        Initialize AIProviderKeyService
        
        Args:
            db_session: SQLAlchemy database session
        """
        self.db_session = db_session
    
    def get_provider_api_key(self, provider_name: str) -> Optional[str]:
        """
        Get API key for a specific provider from database
        
        Args:
            provider_name: Provider name (OpenAI, Claude, Gemini, DeepSeek)
            
        Returns:
            API key string or None if not found
        """
        try:
            provider = self.db_session.query(AiServiceProvider).filter(
                AiServiceProvider.name == provider_name
            ).first()
            
            if provider and provider.api_key:
                logger.debug(f"Retrieved API key for provider: {provider_name}")
                return provider.api_key
            else:
                logger.warning(f"No active API key found for provider: {provider_name}")
                return None
                
        except Exception as e:
            logger.error(f"Error retrieving API key for provider {provider_name}: {str(e)}")
            return None
    
    def get_all_provider_keys(self) -> Dict[str, str]:
        """
        Get API keys for all active providers
        
        Returns:
            Dictionary mapping provider names to their API keys
        """
        try:
            providers = self.db_session.query(AiServiceProvider).all()
            
            result = {}
            for provider in providers:
                if provider.api_key:
                    result[provider.name] = provider.api_key
            
            logger.debug(f"Retrieved API keys for {len(result)} providers")
            return result
            
        except Exception as e:
            logger.error(f"Error retrieving all provider API keys: {str(e)}")
            return {}
    
    def is_provider_configured(self, provider_name: str) -> bool:
        """
        Check if provider has a configured API key
        
        Args:
            provider_name: Provider name to check
            
        Returns:
            True if provider has active API key, False otherwise
        """
        return self.get_provider_api_key(provider_name) is not None

