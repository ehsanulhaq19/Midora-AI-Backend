"""
PPT File Writer

Writer for PowerPoint presentations.
"""

import os
import logging
from typing import Dict, Any
from .base_file_writer import BaseFileWriter

logger = logging.getLogger(__name__)

try:
    from pptx import Presentation
    from pptx.util import Inches, Pt
    PPT_AVAILABLE = True
except ImportError:
    PPT_AVAILABLE = False
    logger.warning("python-pptx not available, PPT generation will not work")


class PPTFileWriter(BaseFileWriter):
    """
    Writer for PPT files (.ppt, .pptx).
    """
    
    def __init__(self):
        """
        Initialize PPT file writer.
        """
        super().__init__()
        self.supported_extensions = {'.ppt', '.pptx'}
        self.supported_mime_types = {
            'application/vnd.ms-powerpoint',
            'application/vnd.openxmlformats-officedocument.presentationml.presentation'
        }
    
    async def write_content(self, content: str, filename: str, output_path: str) -> Dict[str, Any]:
        """
        Write content to a PPT file.
        
        Args:
            content: Content to write (markdown or plain text)
            filename: Name of the file to create
            output_path: Directory path where file should be created
            
        Returns:
            Dict containing file path and metadata
        """
        try:
            if not PPT_AVAILABLE:
                raise ImportError("python-pptx library is not available")
            
            # Ensure output directory exists
            os.makedirs(output_path, exist_ok=True)
            
            # Create full file path
            file_path = os.path.join(output_path, filename)
            
            # Create presentation
            prs = Presentation()
            
            # Parse content into slides
            lines = content.split('\n')
            current_slide = None
            current_text = []
            
            for line in lines:
                line = line.strip()
                
                # Headers indicate new slides
                if line.startswith('# '):
                    # Save previous slide if exists
                    if current_slide and current_text:
                        text_frame = current_slide.shapes[0].text_frame
                        text_frame.text = '\n'.join(current_text)
                    
                    # Create new slide
                    current_slide = prs.slides.add_slide(prs.slide_layouts[0])
                    title = current_slide.shapes.title
                    title.text = line[2:]
                    current_text = []
                elif line.startswith('## '):
                    # Subheader in current slide
                    if current_slide:
                        if current_text:
                            current_text.append('\n')
                        current_text.append(line[3:])
                    else:
                        # Create slide if doesn't exist
                        current_slide = prs.slides.add_slide(prs.slide_layouts[0])
                        title = current_slide.shapes.title
                        title.text = line[3:]
                        current_text = []
                elif line:
                    # Regular content
                    if not current_slide:
                        current_slide = prs.slides.add_slide(prs.slide_layouts[0])
                        title = current_slide.shapes.title
                        title.text = "Content"
                    
                    # Remove markdown formatting
                    clean_line = line
                    if line.startswith('- ') or line.startswith('* '):
                        clean_line = '• ' + line[2:]
                    elif line.startswith('1. ') or (line[0].isdigit() and '. ' in line[:5]):
                        clean_line = line.split('. ', 1)[1] if '. ' in line else line
                    
                    # Remove bold/italic markers
                    clean_line = clean_line.replace('**', '').replace('*', '').replace('__', '').replace('_', '')
                    
                    current_text.append(clean_line)
            
            # Save last slide
            if current_slide and current_text:
                text_frame = current_slide.shapes[0].text_frame
                text_frame.text = '\n'.join(current_text)
            
            # If no slides created, create one with all content
            if len(prs.slides) == 0:
                slide = prs.slides.add_slide(prs.slide_layouts[0])
                title = slide.shapes.title
                title.text = "Content"
                text_frame = slide.shapes[0].text_frame
                text_frame.text = content[:500]  # Limit to avoid overflow
            
            # Save presentation
            prs.save(file_path)
            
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
            logger.error(f"Failed to write PPT file {filename}: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }






