"""
PDF File Writer

Writer for PDF files.
"""

import os
import logging
import re
from typing import Dict, Any, List
from markdown import markdown
from .base_file_writer import BaseFileWriter

logger = logging.getLogger(__name__)

REPORTLAB_AVAILABLE = False
WEASYPRINT_AVAILABLE = False

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle
    from reportlab.lib.enums import TA_LEFT, TA_JUSTIFY
    from reportlab.lib import colors
    REPORTLAB_AVAILABLE = True
except ImportError:
    logger.warning("reportlab not available, PDF generation will try weasyprint")

try:
    from weasyprint import HTML, CSS
    WEASYPRINT_AVAILABLE = True
except ImportError:
    logger.warning("weasyprint not available, PDF generation will be limited")


class PDFFileWriter(BaseFileWriter):
    """
    Writer for PDF files (.pdf).
    """
    
    def __init__(self):
        """
        Initialize PDF file writer.
        """
        super().__init__()
        self.supported_extensions = {'.pdf'}
        self.supported_mime_types = {'application/pdf'}
    
    async def write_content(self, content: str, filename: str, output_path: str) -> Dict[str, Any]:
        """
        Write content to a PDF file.
        
        Args:
            content: Content to write (markdown format)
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
            
            if WEASYPRINT_AVAILABLE:
                # Use weasyprint for best HTML to PDF conversion
                html_content = markdown(content, extensions=['extra', 'codehilite', 'tables'])
                html_doc = HTML(string=html_content)
                html_doc.write_pdf(file_path)
            elif REPORTLAB_AVAILABLE:
                # Use ReportLab with proper markdown parsing
                self._write_pdf_with_reportlab(content, file_path)
            else:
                # No PDF library available - return error
                error_msg = "PDF generation requires either weasyprint or reportlab library. Please install one of them."
                logger.error(error_msg)
                return {
                    "success": False,
                    "error": error_msg
                }
            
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
            logger.error(f"Failed to write PDF file {filename}: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def _write_pdf_with_reportlab(self, content: str, file_path: str) -> None:
        """
        Write PDF using ReportLab with proper markdown parsing.
        
        Args:
            content: Markdown content
            file_path: Path where PDF should be created
        """
        doc = SimpleDocTemplate(file_path, pagesize=A4)
        styles = getSampleStyleSheet()
        story = []
        
        # Create custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=18,
            spaceAfter=14,
            spaceBefore=12,
            alignment=TA_LEFT,
            textColor=colors.black
        )
        
        heading1_style = ParagraphStyle(
            'CustomHeading1',
            parent=styles['Heading1'],
            fontSize=16,
            spaceAfter=12,
            spaceBefore=10,
            alignment=TA_LEFT
        )
        
        heading2_style = ParagraphStyle(
            'CustomHeading2',
            parent=styles['Heading2'],
            fontSize=14,
            spaceAfter=10,
            spaceBefore=8,
            alignment=TA_LEFT
        )
        
        heading3_style = ParagraphStyle(
            'CustomHeading3',
            parent=styles['Heading3'],
            fontSize=12,
            spaceAfter=8,
            spaceBefore=6,
            alignment=TA_LEFT
        )
        
        normal_style = ParagraphStyle(
            'CustomNormal',
            parent=styles['Normal'],
            fontSize=11,
            spaceAfter=6,
            alignment=TA_JUSTIFY,
            leading=14
        )
        
        # Parse markdown line by line
        lines = content.split('\n')
        in_code_block = False
        code_block_lines = []
        
        for line in lines:
            stripped = line.strip()
            
            # Handle code blocks
            if stripped.startswith('```'):
                if in_code_block:
                    # End of code block
                    if code_block_lines:
                        code_text = '\n'.join(code_block_lines)
                        story.append(Paragraph(f"<b>Code:</b><br/>{code_text}", normal_style))
                        code_block_lines = []
                    in_code_block = False
                else:
                    # Start of code block
                    in_code_block = True
                continue
            
            if in_code_block:
                code_block_lines.append(stripped)
                continue
            
            # Skip empty lines
            if not stripped:
                story.append(Spacer(1, 6))
                continue
            
            # Handle headings
            if stripped.startswith('# '):
                text = stripped[2:].strip()
                story.append(Paragraph(text, title_style))
            elif stripped.startswith('## '):
                text = stripped[3:].strip()
                story.append(Paragraph(text, heading1_style))
            elif stripped.startswith('### '):
                text = stripped[4:].strip()
                story.append(Paragraph(text, heading2_style))
            elif stripped.startswith('#### '):
                text = stripped[5:].strip()
                story.append(Paragraph(text, heading3_style))
            # Handle lists
            elif stripped.startswith('- ') or stripped.startswith('* '):
                text = stripped[2:].strip()
                # Remove markdown formatting
                text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text)
                text = re.sub(r'\*(.+?)\*', r'<i>\1</i>', text)
                text = re.sub(r'`(.+?)`', r'<font name="Courier">\1</font>', text)
                story.append(Paragraph(f"• {text}", normal_style))
            # Handle numbered lists
            elif re.match(r'^\d+\.\s', stripped):
                text = re.sub(r'^\d+\.\s', '', stripped)
                text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text)
                text = re.sub(r'\*(.+?)\*', r'<i>\1</i>', text)
                text = re.sub(r'`(.+?)`', r'<font name="Courier">\1</font>', text)
                story.append(Paragraph(text, normal_style))
            # Handle horizontal rules
            elif stripped.startswith('---') or stripped.startswith('***'):
                story.append(Spacer(1, 12))
            # Handle regular paragraphs
            else:
                # Process inline markdown formatting
                text = stripped
                text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text)
                text = re.sub(r'\*(.+?)\*', r'<i>\1</i>', text)
                text = re.sub(r'`(.+?)`', r'<font name="Courier">\1</font>', text)
                # Handle links [text](url)
                text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)
                story.append(Paragraph(text, normal_style))
        
        # Handle any remaining code block
        if code_block_lines:
            code_text = '\n'.join(code_block_lines)
            story.append(Paragraph(f"<b>Code:</b><br/>{code_text}", normal_style))
        
        doc.build(story)





