"""
PPT File Reader

Handles reading content from Microsoft PowerPoint presentations (.pptx).
"""

import logging
from typing import Dict, Any
from .base_file_reader import BaseFileReader

logger = logging.getLogger(__name__)


class PPTFileReader(BaseFileReader):
    """
    Reader for Microsoft PowerPoint presentations (.pptx).
    
    Extracts text content from PPTX files.
    """
    
    def __init__(self):
        """
        Initialize the PPT file reader.
        """
        super().__init__()
        self.supported_extensions = {'.pptx'}
        self.supported_mime_types = {
            'application/vnd.openxmlformats-officedocument.presentationml.presentation'
        }
    
    async def read_content(self, file_path: str, file_data: bytes) -> Dict[str, Any]:
        """
        Read content from PPTX files.
        
        Args:
            file_path: Path to the file
            file_data: Raw file data as bytes
            
        Returns:
            Dict containing extracted content and metadata
        """
        try:
            file_info = self.get_file_info(file_path, file_data)
            
            # Import python-pptx for PPTX processing
            try:
                from pptx import Presentation
                from io import BytesIO
            except ImportError:
                logger.error("python-pptx is not installed. Cannot read PPTX files.")
                return {
                    "success": False,
                    "error": "PPTX processing library (python-pptx) not available",
                    "content_type": "pptx",
                    "file_info": file_info,
                    "installation_help": {
                        "pip": "pip install python-pptx==0.6.23",
                        "requirements": "Add 'python-pptx==0.6.23' to requirements.txt",
                        "description": "python-pptx is required for reading PowerPoint .pptx files"
                    }
                }
            
            try:
                # Load presentation from bytes
                pptx_file = BytesIO(file_data)
                presentation = Presentation(pptx_file)
                
                all_content = []
                slide_count = 0
                total_text_boxes = 0
                
                # Process each slide
                for slide_num, slide in enumerate(presentation.slides, 1):
                    slide_count += 1
                    all_content.append(f"=== Slide {slide_num} ===")
                    
                    # Extract text from shapes
                    slide_texts = []
                    for shape in slide.shapes:
                        if hasattr(shape, "text") and shape.text.strip():
                            slide_texts.append(shape.text.strip())
                            total_text_boxes += 1
                    
                    if slide_texts:
                        all_content.extend(slide_texts)
                    else:
                        all_content.append("[No text content on this slide]")
                    
                    all_content.append("")  # Add spacing between slides
                
                full_content = "\n".join(all_content)
                
                if not full_content.strip():
                    return {
                        "success": True,
                        "content": "[No text content found in presentation]",
                        "content_type": "pptx",
                        "file_info": file_info,
                        "slide_count": slide_count,
                        "total_text_boxes": total_text_boxes,
                        "extraction_method": "python-pptx"
                    }
                
                return {
                    "success": True,
                    "content": full_content,
                    "content_type": "pptx",
                    "file_info": file_info,
                    "slide_count": slide_count,
                    "total_text_boxes": total_text_boxes,
                    "extraction_method": "python-pptx"
                }
                
            except Exception as e:
                logger.error(f"Failed to process PPTX file {file_path}: {str(e)}")
                return {
                    "success": False,
                    "error": f"Failed to process PPTX: {str(e)}",
                    "content_type": "pptx",
                    "file_info": file_info
                }
                
        except Exception as e:
            logger.error(f"Failed to read PPTX file {file_path}: {str(e)}")
            return {
                "success": False,
                "error": f"Failed to read PPTX file: {str(e)}",
                "content_type": "pptx",
                "file_info": self.get_file_info(file_path, file_data)
            }
