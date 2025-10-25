from abc import ABC, abstractmethod
from typing import Dict, Any, Optional

class BaseStorageService(ABC):
    """
    Abstract base class for file storage services.
    
    This class defines the interface that all storage services must implement,
    ensuring consistent behavior across different storage backends.
    """
    
    @abstractmethod
    async def upload_file(self, file_content: bytes, filename: str, folder: str = "") -> Dict[str, Any]:
        """
        Upload a file to the storage backend.
        
        Args:
            file_content: The file content as bytes
            filename: The name of the file
            folder: Optional folder path to store the file in
            
        Returns:
            Dict containing upload result with file path and metadata
            
        Raises:
            Exception: If upload fails
        """
        pass
    
    @abstractmethod
    async def delete_file(self, file_path: str) -> bool:
        """
        Delete a file from the storage backend.
        
        Args:
            file_path: The path of the file to delete
            
        Returns:
            bool: True if deletion was successful, False otherwise
        """
        pass
    
    @abstractmethod
    async def get_file_url(self, file_path: str) -> Optional[str]:
        """
        Get a URL to access the file.
        
        Args:
            file_path: The path of the file
            
        Returns:
            Optional[str]: URL to access the file, or None if not available
        """
        pass
    
    @abstractmethod
    async def file_exists(self, file_path: str) -> bool:
        """
        Check if a file exists in the storage backend.
        
        Args:
            file_path: The path of the file to check
            
        Returns:
            bool: True if file exists, False otherwise
        """
        pass
    
    @abstractmethod
    async def download_file(self, file_path: str) -> Optional[bytes]:
        """
        Download file content from the storage backend.
        
        Args:
            file_path: The path of the file to download
            
        Returns:
            Optional[bytes]: File content as bytes, or None if file not found
        """
        pass