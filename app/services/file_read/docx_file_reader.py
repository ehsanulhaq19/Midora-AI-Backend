"""
DOCX File Reader

Handles reading content from Microsoft Word documents (.docx).
"""

import logging
from typing import Dict, Any
from .base_file_reader import BaseFileReader

logger = logging.getLogger(__name__)


class DOCXFileReader(BaseFileReader):
    """
    Reader for Microsoft Word documents (.docx).
    
    Extracts text content from DOCX files.
    """
    
    def __init__(self):
        """
        Initialize the DOCX file reader.
        """
        super().__init__()
        self.supported_extensions = {'.docx'}
        self.supported_mime_types = {
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
        }
    
    async def read_content(self, file_path: str, file_data: bytes) -> Dict[str, Any]:
        """
        Read content from DOCX files.
        
        Args:
            file_path: Path to the file
            file_data: Raw file data as bytes
            
        Returns:
            Dict containing extracted content and metadata
        """
        try:
            file_info = self.get_file_info(file_path, file_data)
            
            # Import python-docx for DOCX processing
            try:
                from docx import Document
                from io import BytesIO
            except ImportError:
                logger.error("python-docx is not installed. Cannot read DOCX files.")
                return {
                    "success": False,
                    "error": "DOCX processing library (python-docx) not available",
                    "content_type": "docx",
                    "file_info": file_info,
                    "installation_help": {
                        "pip": "pip install python-docx==1.1.0",
                        "requirements": "Add 'python-docx==1.1.0' to requirements.txt",
                        "description": "python-docx is required for reading Word .docx files"
                    }
                }
            
            try:
                # Open DOCX document from bytes
                docx_file = BytesIO(file_data)
                document = Document(docx_file)
                
                # Extract text from paragraphs
                paragraphs = []
                for paragraph in document.paragraphs:
                    if paragraph.text.strip():
                        paragraphs.append(paragraph.text.strip())
                
                # Extract text from tables
                table_texts = []
                for table in document.tables:
                    for row in table.rows:
                        row_text = []
                        for cell in row.cells:
                            if cell.text.strip():
                                row_text.append(cell.text.strip())
                        if row_text:
                            table_texts.append(" | ".join(row_text))
                
                # Combine all content
                all_content = []
                if paragraphs:
                    all_content.extend(paragraphs)
                if table_texts:
                    all_content.append("\n--- Tables ---")
                    all_content.extend(table_texts)
                
                full_content = "\n\n".join(all_content)
                
                if not full_content.strip():
                    return {
                        "success": True,
                        "content": "[No text content found in document]",
                        "content_type": "docx",
                        "file_info": file_info,
                        "paragraph_count": len(paragraphs),
                        "table_count": len(document.tables),
                        "extraction_method": "python-docx"
                    }
                
                return {
                    "success": True,
                    "content": full_content,
                    "content_type": "docx",
                    "file_info": file_info,
                    "paragraph_count": len(paragraphs),
                    "table_count": len(document.tables),
                    "extraction_method": "python-docx"
                }
                
            except Exception as e:
                logger.error(f"Failed to process DOCX file {file_path}: {str(e)}")
                return {
                    "success": False,
                    "error": f"Failed to process DOCX: {str(e)}",
                    "content_type": "docx",
                    "file_info": file_info
                }
                
        except Exception as e:
            logger.error(f"Failed to read DOCX file {file_path}: {str(e)}")
            return {
                "success": False,
                "error": f"Failed to read DOCX file: {str(e)}",
                "content_type": "docx",
                "file_info": self.get_file_info(file_path, file_data)
            }
