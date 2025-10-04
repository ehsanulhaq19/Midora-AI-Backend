from pydantic_settings import BaseSettings
from typing import Optional, List
import json

class Settings(BaseSettings):
    APP_URL: str
    DATABASE_URL: str
    OPENAI_API_KEY: str
    ANTHROPIC_API_KEY: str
    GOOGLE_API_KEY: str
    DEEPSEEK_API_KEY: str
    JWT_SECRET: str
    JWT_ALGORITHM: str
    JWT_EXPIRE_MINUTES: int
    JWT_REFRESH_EXPIRE_MINUTES: int
    REDIS_URL: str
    DEBUG: bool
    ENVIRONMENT: str
    CORS_ORIGINS: List[str]
    SENDGRID_API_KEY: str
    FRONTEND_WEB_APP_URL: str
    
    # SSO Configuration
    GOOGLE_CLIENT_ID: str
    GOOGLE_CLIENT_SECRET: str
    GOOGLE_REDIRECT_URI: str
    MICROSOFT_CLIENT_ID: str
    MICROSOFT_CLIENT_SECRET: str
    MICROSOFT_REDIRECT_URI: str
    MICROSOFT_TENANT_ID: str
    GITHUB_CLIENT_ID: str
    GITHUB_CLIENT_SECRET: str
    GITHUB_REDIRECT_URI: str
    
    @classmethod
    def load_from_env(cls):
        return cls()
    
    @property
    def database_url(self):
        return self.DATABASE_URL

    @property
    def app_url(self):
        return self.APP_URL
    
    @property
    def openai_api_key(self):
        return self.OPENAI_API_KEY
    
    @property
    def anthropic_api_key(self):
        return self.ANTHROPIC_API_KEY
    
    @property
    def google_api_key(self):
        return self.GOOGLE_API_KEY
    
    @property
    def deepseek_api_key(self):
        return self.DEEPSEEK_API_KEY
    
    @property
    def jwt_secret(self):
        return self.JWT_SECRET
    
    @property
    def jwt_algorithm(self):
        return self.JWT_ALGORITHM
    
    @property
    def jwt_expire_minutes(self):
        return self.JWT_EXPIRE_MINUTES
    
    @property
    def redis_url(self):
        return self.REDIS_URL
    
    @property
    def debug(self):
        return self.DEBUG
    
    @property
    def CORS_ORIGINS_LIST(self) -> List[str]:
        """Convert CORS_ORIGINS string to list"""
        try:
            return json.loads(self.CORS_ORIGINS)
        except json.JSONDecodeError:
            return ["https://localhost:3000", "https://localhost:5173"]
    
    @property
    def environment(self):
        return self.ENVIRONMENT
    
    @property
    def sendgrid_api_key(self):
        return self.SENDGRID_API_KEY
    
    @property
    def frontend_web_app_url(self):
        return self.FRONTEND_WEB_APP_URL
    
    @property
    def google_client_id(self):
        return self.GOOGLE_CLIENT_ID
    
    @property
    def google_client_secret(self):
        return self.GOOGLE_CLIENT_SECRET
    
    @property
    def google_redirect_uri(self):
        return self.GOOGLE_REDIRECT_URI
    
    @property
    def microsoft_client_id(self):
        return self.MICROSOFT_CLIENT_ID
    
    @property
    def microsoft_client_secret(self):
        return self.MICROSOFT_CLIENT_SECRET
    
    @property
    def microsoft_redirect_uri(self):
        return self.MICROSOFT_REDIRECT_URI
    
    @property
    def microsoft_tenant_id(self):
        return self.MICROSOFT_TENANT_ID
    
    @property
    def github_client_id(self):
        return self.GITHUB_CLIENT_ID
    
    @property
    def github_client_secret(self):
        return self.GITHUB_CLIENT_SECRET
    
    @property
    def github_redirect_uri(self):
        return self.GITHUB_REDIRECT_URI

    class Config:
        env_file = ".env"

settings = Settings()