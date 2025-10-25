"""
Image File Reader

Handles reading content from image files using OCR.
"""

import logging
from typing import Dict, Any
from .base_file_reader import BaseFileReader

logger = logging.getLogger(__name__)


class ImageFileReader(BaseFileReader):
    """
    Reader for image files.
    
    Extracts text content from images using OCR (Optical Character Recognition).
    """
    
    def __init__(self):
        """
        Initialize the image file reader.
        """
        super().__init__()
        self.supported_extensions = {
            '.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.tif', '.webp'
        }
        self.supported_mime_types = {
            'image/jpeg', 'image/png', 'image/gif', 'image/bmp',
            'image/tiff', 'image/webp'
        }
    
    async def read_content(self, file_path: str, file_data: bytes) -> Dict[str, Any]:
        """
        Read content from image files using OCR.
        
        Args:
            file_path: Path to the file
            file_data: Raw file data as bytes
            
        Returns:
            Dict containing extracted content and metadata
        """
        try:
            file_info = self.get_file_info(file_path, file_data)
            
            # Try to import OCR libraries
            try:
                import pytesseract
                from PIL import Image
                from io import BytesIO
            except ImportError:
                logger.error("OCR libraries (pytesseract, PIL) are not installed. Cannot read image files.")
                return {
                    "success": False,
                    "error": "OCR processing libraries not available",
                    "content_type": "image",
                    "file_info": file_info
                }
            
            try:
                # Open image from bytes
                image = Image.open(BytesIO(file_data))
                
                # Convert to RGB if necessary
                if image.mode != 'RGB':
                    image = image.convert('RGB')
                
                # Extract text using OCR
                extracted_text = pytesseract.image_to_string(image, lang='eng')
                
                # Clean up the extracted text
                cleaned_text = extracted_text.strip()
                
                if not cleaned_text:
                    return {
                        "success": True,
                        "content": "[No text found in image]",
                        "content_type": "image",
                        "file_info": file_info,
                        "ocr_confidence": "N/A",
                        "extraction_method": "OCR (Tesseract)"
                    }
                
                return {
                    "success": True,
                    "content": cleaned_text,
                    "content_type": "image",
                    "file_info": file_info,
                    "extraction_method": "OCR (Tesseract)",
                    "image_dimensions": f"{image.width}x{image.height}"
                }
                
            except Exception as e:
                logger.error(f"Failed to process image file {file_path}: {str(e)}")
                return {
                    "success": False,
                    "error": f"Failed to process image: {str(e)}",
                    "content_type": "image",
                    "file_info": file_info
                }
                
        except Exception as e:
            logger.error(f"Failed to read image file {file_path}: {str(e)}")
            return {
                "success": False,
                "error": f"Failed to read image file: {str(e)}",
                "content_type": "image",
                "file_info": self.get_file_info(file_path, file_data)
            }
