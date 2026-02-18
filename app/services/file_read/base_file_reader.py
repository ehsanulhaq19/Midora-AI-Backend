"""
Base File Reader

Abstract base class for all file readers.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import mimetypes
import os


class BaseFileReader(ABC):
    """
    Abstract base class for file readers.
    
    All file readers must implement the read_content method
    to extract text content from different file types.
    """
    
    def __init__(self):
        """
        Initialize the base file reader.
        """
        self.supported_extensions = set()
        self.supported_mime_types = set()
    
    @abstractmethod
    async def read_content(self, file_path: str, file_data: bytes) -> Dict[str, Any]:
        """
        Read and extract content from a file.
        
        Args:
            file_path: Path to the file
            file_data: Raw file data as bytes
            
        Returns:
            Dict containing extracted content and metadata
            
        Raises:
            NotImplementedError: If not implemented by subclass
        """
        pass
    
    def can_read(self, file_path: str, mime_type: Optional[str] = None) -> bool:
        """
        Check if this reader can handle the given file.
        
        Args:
            file_path: Path to the file
            mime_type: MIME type of the file (optional)
            
        Returns:
            bool: True if this reader can handle the file
        """
        # Check by file extension
        _, ext = os.path.splitext(file_path.lower())
        if ext in self.supported_extensions:
            return True
        
        # Check by MIME type if provided
        if mime_type and mime_type in self.supported_mime_types:
            return True
        
        # Try to guess MIME type from file path
        if not mime_type:
            guessed_type, _ = mimetypes.guess_type(file_path)
            if guessed_type and guessed_type in self.supported_mime_types:
                return True
        
        return False
    
    def get_file_info(self, file_path: str, file_data: bytes) -> Dict[str, Any]:
        """
        Get basic file information.
        
        Args:
            file_path: Path to the file
            file_data: Raw file data as bytes
            
        Returns:
            Dict containing file information
        """
        filename = os.path.basename(file_path)
        _, ext = os.path.splitext(filename)
        mime_type, _ = mimetypes.guess_type(file_path)
        
        return {
            "filename": filename,
            "extension": ext.lower(),
            "mime_type": mime_type or "application/octet-stream",
            "size": len(file_data)
        }
