import os
import shutil
from typing import Dict, Any, Optional
from app.services.storage.base_storage import BaseStorageService
from app.core.config import settings
from app.constants.error_types import ERROR_FILE_STORAGE_ERROR
from app.utils.response_handler import create_error_response
import uuid

class OfflineStorageService(BaseStorageService):
    """
    Offline storage service for file uploads and management.
    
    This service handles file operations using local file system as the storage backend.
    """
    
    def __init__(self):
        """
        Initialize offline storage service with configuration from settings.
        """
        self.upload_folder = settings.file_upload_folder
        self._ensure_upload_directory()
    
    def _ensure_upload_directory(self):
        """
        Ensure the upload directory exists.
        """
        if not os.path.exists(self.upload_folder):
            os.makedirs(self.upload_folder, exist_ok=True)
    
    async def upload_file(self, file_content: bytes, filename: str, folder: str = "") -> Dict[str, Any]:
        """
        Upload a file to local file system.
        
        Args:
            file_content: The file content as bytes
            filename: The name of the file
            folder: Optional folder path to store the file in
            
        Returns:
            Dict containing upload result with file path and metadata
            
        Raises:
            Exception: If upload fails
        """
        try:
            # Generate unique filename to avoid conflicts
            file_extension = os.path.splitext(filename)[1]
            unique_filename = f"{uuid.uuid4()}{file_extension}"
            
            # Construct the full file path
            if folder:
                folder_path = os.path.join(self.upload_folder, folder)
                os.makedirs(folder_path, exist_ok=True)
                file_path = os.path.join(folder_path, unique_filename)
                relative_path = f"{folder}/{unique_filename}"
            else:
                file_path = os.path.join(self.upload_folder, unique_filename)
                relative_path = unique_filename
            
            # Write file to disk
            with open(file_path, 'wb') as f:
                f.write(file_content)
            
            return {
                "success": True,
                "file_path": relative_path,
                "full_path": file_path,
                "original_filename": filename,
                "stored_filename": unique_filename,
                "size": len(file_content)
            }
            
        except OSError as e:
            return create_error_response(
                ERROR_FILE_STORAGE_ERROR,
                f"File system error during upload: {str(e)}"
            )
        except Exception as e:
            return create_error_response(
                ERROR_FILE_STORAGE_ERROR,
                f"Unexpected error during file upload: {str(e)}"
            )
    
    async def delete_file(self, file_path: str) -> bool:
        """
        Delete a file from local file system.
        
        Args:
            file_path: The relative path of the file to delete
            
        Returns:
            bool: True if deletion was successful, False otherwise
        """
        try:
            full_path = os.path.join(self.upload_folder, file_path)
            if os.path.exists(full_path):
                os.remove(full_path)
                return True
            return False
        except OSError as e:
            print(f"Error deleting file from local storage: {e}")
            return False
        except Exception as e:
            print(f"Unexpected error during file deletion: {e}")
            return False
    
    async def get_file_url(self, file_path: str) -> Optional[str]:
        """
        Get a URL to access the file from local file system.
        
        Args:
            file_path: The relative path of the file
            
        Returns:
            Optional[str]: URL to access the file, or None if not available
        """
        try:
            full_path = os.path.join(self.upload_folder, file_path)
            if os.path.exists(full_path):
                # Return a relative URL that can be served by the application
                return f"/static/files/{file_path}"
            return None
        except Exception as e:
            print(f"Error generating file URL: {e}")
            return None
    
    async def file_exists(self, file_path: str) -> bool:
        """
        Check if a file exists in local file system.
        
        Args:
            file_path: The relative path of the file to check
            
        Returns:
            bool: True if file exists, False otherwise
        """
        try:
            full_path = os.path.join(self.upload_folder, file_path)
            return os.path.exists(full_path)
        except Exception as e:
            print(f"Error checking file existence: {e}")
            return False
    
    def get_full_path(self, file_path: str) -> str:
        """
        Get the full file system path for a given relative path.
        
        Args:
            file_path: The relative path of the file
            
        Returns:
            str: Full file system path
        """
        return os.path.join(self.upload_folder, file_path)
    
    async def download_file(self, file_path: str) -> Optional[bytes]:
        """
        Download file content from local file system.
        
        Args:
            file_path: The relative path of the file to download
            
        Returns:
            Optional[bytes]: File content as bytes, or None if file not found
        """
        try:
            full_path = os.path.join(self.upload_folder, file_path)
            if os.path.exists(full_path):
                with open(full_path, 'rb') as f:
                    return f.read()
            return None
        except OSError as e:
            print(f"Error reading file from local storage: {e}")
            return None
        except Exception as e:
            print(f"Unexpected error during file download: {e}")
            return None