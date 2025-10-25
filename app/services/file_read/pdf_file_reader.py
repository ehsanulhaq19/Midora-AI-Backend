"""
PDF File Reader

Handles reading content from PDF files.
"""

import logging
from typing import Dict, Any
from .base_file_reader import BaseFileReader

logger = logging.getLogger(__name__)


class PDFFileReader(BaseFileReader):
    """
    Reader for PDF files.
    
    Extracts text content from PDF documents.
    """
    
    def __init__(self):
        """
        Initialize the PDF file reader.
        """
        super().__init__()
        self.supported_extensions = {'.pdf'}
        self.supported_mime_types = {'application/pdf'}
    
    async def read_content(self, file_path: str, file_data: bytes) -> Dict[str, Any]:
        """
        Read content from PDF files.
        
        Args:
            file_path: Path to the file
            file_data: Raw file data as bytes
            
        Returns:
            Dict containing extracted content and metadata
        """
        try:
            file_info = self.get_file_info(file_path, file_data)
            
            # Import PDF processing library (try pypdf first, then PyPDF2 as fallback)
            pdf_library = None
            library_name = None
            
            try:
                import pypdf
                from io import BytesIO
                pdf_library = pypdf
                library_name = "pypdf"
            except ImportError:
                try:
                    import PyPDF2
                    from io import BytesIO
                    pdf_library = PyPDF2
                    library_name = "PyPDF2"
                except ImportError:
                    logger.error("Neither pypdf nor PyPDF2 is installed. Cannot read PDF files.")
                    return {
                        "success": False,
                        "error": "PDF processing library not available",
                        "content_type": "pdf",
                        "file_info": file_info
                    }
            
            content_parts = []
            pdf_file = BytesIO(file_data)
            
            try:
                pdf_reader = pdf_library.PdfReader(pdf_file)
                
                for page_num, page in enumerate(pdf_reader.pages, 1):
                    try:
                        page_text = page.extract_text()
                        if page_text.strip():
                            content_parts.append(f"Page {page_num}:\n{page_text.strip()}")
                    except Exception as e:
                        logger.warning(f"Failed to extract text from page {page_num} of {file_path}: {str(e)}")
                        content_parts.append(f"Page {page_num}: [Text extraction failed]")
                
                full_content = "\n\n".join(content_parts)
                
                return {
                    "success": True,
                    "content": full_content,
                    "content_type": "pdf",
                    "file_info": file_info,
                    "page_count": len(pdf_reader.pages),
                    "extraction_method": library_name
                }
                
            except Exception as e:
                logger.error(f"Failed to process PDF file {file_path}: {str(e)}")
                return {
                    "success": False,
                    "error": f"Failed to process PDF: {str(e)}",
                    "content_type": "pdf",
                    "file_info": file_info
                }
                
        except Exception as e:
            logger.error(f"Failed to read PDF file {file_path}: {str(e)}")
            return {
                "success": False,
                "error": f"Failed to read PDF file: {str(e)}",
                "content_type": "pdf",
                "file_info": self.get_file_info(file_path, file_data)
            }
