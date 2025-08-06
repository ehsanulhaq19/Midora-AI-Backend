# app/core/config.py - Fixed for Pydantic v2
from pydantic_settings import BaseSettings
from pydantic import Field
from typing import List, Optional
import json
import os


class Settings(BaseSettings):
    # Database settings
    database_url: str = Field(
        default="mysql+pymysql://username:password@localhost:3306/askwise_db",
        description="Database connection URL"
    )

    # App settings
    debug: bool = Field(default=False, description="Debug mode")
    environment: str = Field(default="development", description="Environment")

    # CORS settings (as JSON string in .env, parsed to list)
    cors_origins: str = Field(
        default='["http://localhost:3000", "http://localhost:5173"]',
        description="CORS origins as JSON string"
    )

    # JWT/Auth settings
    jwt_secret: str = Field(
        default="your-secret-key-change-in-production",
        description="Secret key for JWT"
    )
    jwt_algorithm: str = Field(default="HS256", description="JWT algorithm")
    jwt_expire_minutes: int = Field(
        default=60,
        description="Access token expiration time in minutes"
    )

    # API Keys
    openai_api_key: Optional[str] = Field(default=None, description="OpenAI API key")
    anthropic_api_key: Optional[str] = Field(default=None, description="Anthropic API key")
    gemini_api_key: Optional[str] = Field(default=None, description="Google Gemini API key")

    # Redis settings
    redis_url: str = Field(
        default="redis://localhost:6379/0",
        description="Redis connection URL"
    )

    class Config:
        env_file = ".env"
        env_file_encoding = 'utf-8'
        case_sensitive = False
        # In Pydantic v2, use 'ignore' instead of 'allow' for extra fields
        extra = "ignore"

    @property
    def cors_origins_list(self) -> List[str]:
        """Parse CORS origins from JSON string to list"""
        try:
            return json.loads(self.cors_origins)
        except (json.JSONDecodeError, TypeError):
            # Fallback to default origins if parsing fails
            return ["http://localhost:3000", "http://localhost:5173"]

    @property
    def secret_key(self) -> str:
        """Alias for jwt_secret to maintain compatibility"""
        return self.jwt_secret

    @property
    def algorithm(self) -> str:
        """Alias for jwt_algorithm to maintain compatibility"""
        return self.jwt_algorithm

    @property
    def access_token_expire_minutes(self) -> int:
        """Alias for jwt_expire_minutes to maintain compatibility"""
        return self.jwt_expire_minutes

    # ADDED: Uppercase aliases for backward compatibility with existing code
    @property
    def OPENAI_API_KEY(self) -> Optional[str]:
        """Uppercase alias for openai_api_key"""
        return self.openai_api_key

    @property
    def ANTHROPIC_API_KEY(self) -> Optional[str]:
        """Uppercase alias for anthropic_api_key"""
        return self.anthropic_api_key

    @property
    def GEMINI_API_KEY(self) -> Optional[str]:
        """Uppercase alias for gemini_api_key"""
        return self.gemini_api_key

    @property
    def GOOGLE_API_KEY(self) -> Optional[str]:
        """Alias for gemini_api_key (used in ai.py)"""
        return self.gemini_api_key

    @property
    def DATABASE_URL(self) -> str:
        """Uppercase alias for database_url"""
        return self.database_url

    @property
    def DEBUG(self) -> bool:
        """Uppercase alias for debug"""
        return self.debug


# Global settings instance
settings = Settings()


# Dependency function for FastAPI
def get_settings() -> Settings:
    return settings


# For backward compatibility, export commonly used settings
SECRET_KEY = settings.secret_key
ALGORITHM = settings.algorithm
ACCESS_TOKEN_EXPIRE_MINUTES = settings.access_token_expire_minutes
DATABASE_URL = settings.database_url