"""
Code File Writer

Writer for code files in various programming languages.
"""

import os
import logging
from typing import Dict, Any
from .base_file_writer import BaseFileWriter

logger = logging.getLogger(__name__)


class CodeFileWriter(BaseFileWriter):
    """
    Writer for code files (.py, .js, .java, .cpp, .c, .cs, .go, .rs, .php, .rb, .swift, .kt, .ts, .html, .css, .sql, .sh, .yaml, .yml, .json, .xml).
    """
    
    def __init__(self):
        """
        Initialize code file writer.
        """
        super().__init__()
        self.supported_extensions = {
            '.py', '.js', '.jsx', '.ts', '.tsx', '.java', '.cpp', '.c', '.cc', '.cxx',
            '.cs', '.go', '.rs', '.php', '.rb', '.swift', '.kt', '.scala', '.clj',
            '.html', '.htm', '.css', '.scss', '.sass', '.less', '.sql', '.sh', '.bash',
            '.yaml', '.yml', '.json', '.xml', '.r', '.m', '.pl', '.pm', '.lua', '.vim',
            '.dart', '.elm', '.ex', '.exs', '.erl', '.hrl', '.hs', '.ml', '.mli', '.fs',
            '.fsx', '.vb', '.pas', '.pp', '.d', '.nim', '.cr', '.jl', '.ex', '.exs'
        }
        self.supported_mime_types = {
            'text/x-python', 'application/javascript', 'text/javascript',
            'application/typescript', 'text/x-java-source', 'text/x-c++src',
            'text/x-csrc', 'text/x-csharp', 'text/x-go', 'text/x-rust',
            'application/x-php', 'application/x-ruby', 'text/x-swift',
            'text/x-kotlin', 'text/html', 'text/css', 'application/sql',
            'application/x-sh', 'application/x-yaml', 'application/json',
            'application/xml', 'text/plain'
        }
    
    async def write_content(self, content: str, filename: str, output_path: str) -> Dict[str, Any]:
        """
        Write content to a code file.
        
        Args:
            content: Code content to write
            filename: Name of the file to create
            output_path: Directory path where file should be created
            
        Returns:
            Dict containing file path and metadata
        """
        try:
            os.makedirs(output_path, exist_ok=True)
            
            file_path = os.path.join(output_path, filename)
            
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            file_size = os.path.getsize(file_path)
            
            file_info = self.get_file_info(filename, file_path, file_size)
            
            return {
                "success": True,
                "file_path": file_path,
                "file_info": file_info
            }
            
        except Exception as e:
            logger.error(f"Failed to write code file {filename}: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }

