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
    
    # Vector Database Configuration
    VECTOR_DB_PATH: str = "data/vector_db"
    VECTOR_DB_TYPE: str = "local"  # local, pinecone
    QDRANT_URL: Optional[str] = None
    QDRANT_API_KEY: Optional[str] = None
    PINECONE_API_KEY: Optional[str] = None
    PINECONE_ENVIRONMENT: Optional[str] = None
    PINECONE_INDEX_NAME: Optional[str] = None
    EMBEDDING_MODEL: str = "text-embedding-3-small"
    EMBEDDING_DIMENSION: int = 1536
    VECTOR_SEARCH_TOP_K: int = 5
    
    # File Storage Configuration
    FILE_STORAGE_TYPE: str = "s3"  # s3, offline
    FILE_MAX_SIZE_MB: int = 10
    FILE_UPLOAD_FOLDER: str = "uploads"
    FILE_WRITE_PATH: str = "ai_generated_files"
    
    # S3 Configuration
    AWS_ACCESS_KEY_ID: Optional[str] = None
    AWS_SECRET_ACCESS_KEY: Optional[str] = None
    AWS_REGION: Optional[str] = None
    S3_BUCKET_NAME: Optional[str] = None
    S3_FOLDER_PREFIX: str = "files"
    
    # Ollama Configuration
    OLLAMA_BASE_URL: str = "http://ollama:11434"
    OLLAMA_TIMEOUT: int = 300
    OLLAMA_KEEP_ALIVE: str = "24h"
    OLLAMA_NUM_THREAD: Optional[int] = 8
    OLLAMA_NUM_CTX: int = 4096
    OLLAMA_NUM_BATCH: Optional[int] = 512
    OLLAMA_NUM_PREDICT_CAP: Optional[int] = 2048
    
    # Stripe Configuration
    STRIPE_SECRET_KEY: str
    STRIPE_PUBLISHABLE_KEY: str
    STRIPE_WEBHOOK_SECRET: Optional[str] = None
    
    # Cron Job Configuration
    CRON_JOB_INTERVAL_MINUTES: int = 60
    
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
    
    @property
    def vector_db_path(self):
        return self.VECTOR_DB_PATH
    
    @property
    def vector_db_type(self):
        return self.VECTOR_DB_TYPE
    
    @property
    def qdrant_url(self):
        return self.QDRANT_URL
    
    @property
    def qdrant_api_key(self):
        return self.QDRANT_API_KEY
    
    @property
    def pinecone_api_key(self):
        return self.PINECONE_API_KEY
    
    @property
    def pinecone_environment(self):
        return self.PINECONE_ENVIRONMENT
    
    @property
    def pinecone_index_name(self):
        return self.PINECONE_INDEX_NAME
    
    @property
    def embedding_model(self):
        return self.EMBEDDING_MODEL
    
    @property
    def embedding_dimension(self):
        return self.EMBEDDING_DIMENSION
    
    @property
    def vector_search_top_k(self):
        return self.VECTOR_SEARCH_TOP_K
    
    @property
    def file_storage_type(self):
        return self.FILE_STORAGE_TYPE
    
    @property
    def file_max_size_mb(self):
        return self.FILE_MAX_SIZE_MB
    
    @property
    def file_upload_folder(self):
        return self.FILE_UPLOAD_FOLDER
    
    @property
    def file_write_path(self):
        return self.FILE_WRITE_PATH
    
    @property
    def aws_access_key_id(self):
        return self.AWS_ACCESS_KEY_ID
    
    @property
    def aws_secret_access_key(self):
        return self.AWS_SECRET_ACCESS_KEY
    
    @property
    def aws_region(self):
        return self.AWS_REGION
    
    @property
    def s3_bucket_name(self):
        return self.S3_BUCKET_NAME
    
    @property
    def s3_folder_prefix(self):
        return self.S3_FOLDER_PREFIX
    
    @property
    def storage_type(self) -> str:
        """
        Get the storage type for file operations.
        
        Returns:
            str: Storage type ("s3" or "offline")
        """
        return self.FILE_STORAGE_TYPE.lower()
    
    @property
    def ollama_base_url(self):
        return self.OLLAMA_BASE_URL
    
    @property
    def ollama_timeout(self):
        return self.OLLAMA_TIMEOUT

    @property
    def ollama_keep_alive(self):
        return self.OLLAMA_KEEP_ALIVE

    @property
    def ollama_num_thread(self) -> Optional[int]:
        return self.OLLAMA_NUM_THREAD

    @property
    def ollama_num_ctx(self) -> int:
        return self.OLLAMA_NUM_CTX

    @property
    def ollama_num_batch(self) -> Optional[int]:
        return self.OLLAMA_NUM_BATCH

    @property
    def ollama_num_predict_cap(self) -> Optional[int]:
        return self.OLLAMA_NUM_PREDICT_CAP
    
    @property
    def stripe_secret_key(self):
        return self.STRIPE_SECRET_KEY
    
    @property
    def stripe_publishable_key(self):
        return self.STRIPE_PUBLISHABLE_KEY
    
    @property
    def stripe_webhook_secret(self):
        return self.STRIPE_WEBHOOK_SECRET
    
    @property
    def cron_job_interval_minutes(self):
        return self.CRON_JOB_INTERVAL_MINUTES

    class Config:
        env_file = ".env"

settings = Settings()