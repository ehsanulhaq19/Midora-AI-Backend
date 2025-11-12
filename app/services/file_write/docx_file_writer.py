"""
DOCX File Writer

Writer for Microsoft Word documents.
"""

import os
import logging
from typing import Dict, Any
from markdown import markdown
from markdown.extensions import extra, codehilite
from .base_file_writer import BaseFileWriter

logger = logging.getLogger(__name__)

try:
    from docx import Document
    from docx.shared import Pt, Inches
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False
    logger.warning("python-docx not available, DOCX generation will be limited")


class DOCXFileWriter(BaseFileWriter):
    """
    Writer for DOCX files (.docx).
    """
    
    def __init__(self):
        """
        Initialize DOCX file writer.
        """
        super().__init__()
        self.supported_extensions = {'.docx', '.doc'}
        self.supported_mime_types = {
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            'application/msword'
        }
    
    async def write_content(self, content: str, filename: str, output_path: str) -> Dict[str, Any]:
        """
        Write content to a DOCX file.
        
        Args:
            content: Content to write (markdown format)
            filename: Name of the file to create
            output_path: Directory path where file should be created
            
        Returns:
            Dict containing file path and metadata
        """
        try:
            if not DOCX_AVAILABLE:
                raise ImportError("python-docx library is not available")
            
            # Ensure output directory exists
            os.makedirs(output_path, exist_ok=True)
            
            # Create full file path
            file_path = os.path.join(output_path, filename)
            
            # Create a new Document
            doc = Document()
            
            # Convert markdown to structured content
            # Simple parsing - split by lines
            lines = content.split('\n')
            current_paragraph = None
            
            for line in lines:
                line = line.strip()
                
                # Skip empty lines
                if not line:
                    doc.add_paragraph()
                    continue
                
                # Headers
                if line.startswith('# '):
                    heading = doc.add_heading(line[2:], level=1)
                elif line.startswith('## '):
                    heading = doc.add_heading(line[3:], level=2)
                elif line.startswith('### '):
                    heading = doc.add_heading(line[4:], level=3)
                elif line.startswith('#### '):
                    heading = doc.add_heading(line[5:], level=4)
                elif line.startswith('##### '):
                    heading = doc.add_heading(line[6:], level=5)
                elif line.startswith('###### '):
                    heading = doc.add_heading(line[7:], level=6)
                # Lists
                elif line.startswith('- ') or line.startswith('* '):
                    para = doc.add_paragraph(line[2:], style='List Bullet')
                elif line.startswith('1. ') or (line[0].isdigit() and '. ' in line[:5]):
                    para = doc.add_paragraph(line.split('. ', 1)[1] if '. ' in line else line, style='List Number')
                # Code blocks (simple)
                elif line.startswith('```'):
                    # Skip code block markers
                    continue
                # Bold and italic (simple)
                else:
                    # Add as regular paragraph, preserving some formatting
                    para = doc.add_paragraph(line)
                    # Simple bold/italic formatting
                    if '**' in line:
                        # Basic bold handling
                        parts = line.split('**')
                        para.clear()
                        for i, part in enumerate(parts):
                            if i % 2 == 0:
                                para.add_run(part)
                            else:
                                para.add_run(part).bold = True
                    elif '*' in line and not line.startswith('*'):
                        # Basic italic handling
                        parts = line.split('*')
                        para.clear()
                        for i, part in enumerate(parts):
                            if i % 2 == 0:
                                para.add_run(part)
                            else:
                                para.add_run(part).italic = True
            
            # Save document
            doc.save(file_path)
            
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
            logger.error(f"Failed to write DOCX file {filename}: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }


