"""
Text File Reader

Handles reading content from various text file formats.
"""

import logging
from typing import Dict, Any
from .base_file_reader import BaseFileReader

logger = logging.getLogger(__name__)


class TextFileReader(BaseFileReader):
    """
    Reader for text-based files.
    
    Supports common text formats like .txt, .md, .csv, .json, .xml, etc.
    """
    
    def __init__(self):
        """
        Initialize the text file reader.
        """
        super().__init__()
        self.supported_extensions = {
            '.txt', '.md', '.markdown', '.csv', '.json', '.xml', '.html', 
            '.htm', '.css', '.js', '.py', '.java', '.cpp', '.c', '.h',
            '.sql', '.yaml', '.yml', '.ini', '.cfg', '.conf', '.log'
        }
        self.supported_mime_types = {
            'text/plain', 'text/markdown', 'text/csv', 'application/json',
            'application/xml', 'text/xml', 'text/html', 'text/css',
            'application/javascript', 'text/javascript', 'application/x-yaml',
            'text/yaml', 'application/x-httpd-php', 'text/x-python'
        }
    
    async def read_content(self, file_path: str, file_data: bytes) -> Dict[str, Any]:
        """
        Read content from text files.
        
        Args:
            file_path: Path to the file
            file_data: Raw file data as bytes
            
        Returns:
            Dict containing extracted content and metadata
        """
        try:
            file_info = self.get_file_info(file_path, file_data)
            
            # Try different encodings
            encodings = ['utf-8', 'utf-16', 'latin-1', 'cp1252']
            content = None
            
            for encoding in encodings:
                try:
                    content = file_data.decode(encoding)
                    break
                except UnicodeDecodeError:
                    continue
            
            if content is None:
                # If all encodings fail, use utf-8 with error handling
                content = file_data.decode('utf-8', errors='replace')
                logger.warning(f"Could not decode file {file_path} with standard encodings, used utf-8 with error replacement")
            
            return {
                "success": True,
                "content": content.strip(),
                "content_type": "text",
                "file_info": file_info,
                "encoding_used": encoding if 'encoding' in locals() else 'utf-8'
            }
            
        except Exception as e:
            logger.error(f"Failed to read text file {file_path}: {str(e)}")
            return {
                "success": False,
                "error": f"Failed to read text file: {str(e)}",
                "content_type": "text",
                "file_info": self.get_file_info(file_path, file_data)
            }
