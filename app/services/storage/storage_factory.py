from typing import Dict, Any
from app.services.storage.base_storage import BaseStorageService
from app.services.storage.s3_storage_service import S3StorageService
from app.services.storage.offline_storage_service import OfflineStorageService
from app.core.config import settings
from app.constants.error_types import ERROR_FILE_STORAGE_ERROR
from app.utils.response_handler import create_error_response

class StorageFactory:
    """
    Factory class for creating storage service instances.
    
    This class provides a centralized way to create storage service instances
    based on configuration settings.
    """
    
    @staticmethod
    def create_storage_service() -> BaseStorageService:
        """
        Create a storage service instance based on configuration.
        
        Returns:
            BaseStorageService: Storage service instance
            
        Raises:
            ValueError: If storage type is not supported
        """
        storage_type = settings.file_storage_type.lower()
        
        if storage_type == "s3":
            try:
                return S3StorageService()
            except ValueError as e:
                raise ValueError(f"Failed to initialize S3 storage service: {str(e)}")
        elif storage_type == "offline":
            return OfflineStorageService()
        else:
            raise ValueError(f"Unsupported storage type: {storage_type}")
    
    @staticmethod
    def get_storage_service_info() -> Dict[str, Any]:
        """
        Get information about the current storage configuration.
        
        Returns:
            Dict containing storage configuration information
        """
        return {
            "storage_type": settings.file_storage_type,
            "max_file_size_mb": settings.file_max_size_mb,
            "upload_folder": settings.file_upload_folder,
            "s3_configured": all([
                settings.aws_access_key_id,
                settings.aws_secret_access_key,
                settings.aws_region,
                settings.s3_bucket_name
            ])
        }
