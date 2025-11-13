"""
Base File Writer

Abstract base class for all file writers.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import os
import mimetypes


class BaseFileWriter(ABC):
    """
    Abstract base class for file writers.
    
    All file writers must implement the write_content method
    to create files in different formats.
    """
    
    def __init__(self):
        """
        Initialize the base file writer.
        """
        self.supported_extensions = set()
        self.supported_mime_types = set()
    
    @abstractmethod
    async def write_content(self, content: str, filename: str, output_path: str) -> Dict[str, Any]:
        """
        Write content to a file.
        
        Args:
            content: Content to write (markdown or plain text)
            filename: Name of the file to create
            output_path: Directory path where file should be created
            
        Returns:
            Dict containing file path and metadata
            
        Raises:
            NotImplementedError: If not implemented by subclass
        """
        pass
    
    def can_write(self, file_extension: str, mime_type: Optional[str] = None) -> bool:
        """
        Check if this writer can handle the given file format.
        
        Args:
            file_extension: File extension (e.g., '.pdf', '.docx')
            mime_type: MIME type of the file (optional)
            
        Returns:
            bool: True if this writer can handle the format
        """
        # Normalize extension
        ext = file_extension.lower()
        if not ext.startswith('.'):
            ext = '.' + ext
        
        # Check by file extension
        if ext in self.supported_extensions:
            return True
        
        # Check by MIME type if provided
        if mime_type and mime_type in self.supported_mime_types:
            return True
        
        return False
    
    def get_file_info(self, filename: str, file_path: str, file_size: int) -> Dict[str, Any]:
        """
        Get basic file information.
        
        Args:
            filename: Name of the file
            file_path: Full path to the file
            file_size: Size of the file in bytes
            
        Returns:
            Dict containing file information
        """
        _, ext = os.path.splitext(filename)
        mime_type, _ = mimetypes.guess_type(filename)
        
        return {
            "filename": filename,
            "extension": ext.lower(),
            "mime_type": mime_type or "application/octet-stream",
            "size": file_size,
            "file_path": file_path
        }






