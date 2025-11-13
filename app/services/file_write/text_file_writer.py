"""
Text File Writer

Writer for plain text and markdown files.
"""

import os
import logging
from typing import Dict, Any
from .base_file_writer import BaseFileWriter

logger = logging.getLogger(__name__)


class TextFileWriter(BaseFileWriter):
    """
    Writer for text files (.txt, .md).
    """
    
    def __init__(self):
        """
        Initialize text file writer.
        """
        super().__init__()
        self.supported_extensions = {'.txt', '.md', '.markdown', '.text'}
        self.supported_mime_types = {
            'text/plain',
            'text/markdown',
            'text/x-markdown'
        }
    
    async def write_content(self, content: str, filename: str, output_path: str) -> Dict[str, Any]:
        """
        Write content to a text file.
        
        Args:
            content: Content to write (plain text or markdown)
            filename: Name of the file to create
            output_path: Directory path where file should be created
            
        Returns:
            Dict containing file path and metadata
        """
        try:
            # Ensure output directory exists
            os.makedirs(output_path, exist_ok=True)
            
            # Create full file path
            file_path = os.path.join(output_path, filename)
            
            # Write content to file
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            # Get file size
            file_size = os.path.getsize(file_path)
            
            # Get file info
            file_info = self.get_file_info(filename, file_path, file_size)
            
            return {
                "success": True,
                "file_path": file_path,
                "file_info": file_info
            }
            
        except Exception as e:
            logger.error(f"Failed to write text file {filename}: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }






