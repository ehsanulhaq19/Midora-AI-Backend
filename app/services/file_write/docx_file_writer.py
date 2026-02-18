"""
DOCX File Writer

Writer for Microsoft Word documents.
"""

import os
import logging
import re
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
            
            # Set default font for the document
            style = doc.styles['Normal']
            font = style.font
            font.name = 'Calibri'
            font.size = Pt(11)
            
            # Convert markdown to structured content
            lines = content.split('\n')
            in_code_block = False
            code_block_lines = []
            in_table = False
            table_data = []
            table_headers = None
            
            for line in lines:
                original_line = line
                line = line.strip()
                
                # Handle code blocks
                if line.startswith('```'):
                    if in_code_block:
                        if code_block_lines:
                            code_text = '\n'.join(code_block_lines)
                            para = doc.add_paragraph()
                            run = para.add_run("Code:\n" + code_text)
                            run.font.name = 'Courier New'
                            run.font.size = Pt(10)
                            code_block_lines = []
                        in_code_block = False
                    else:
                        in_code_block = True
                    continue
                
                if in_code_block:
                    code_block_lines.append(line)
                    continue
                
                # Skip empty lines
                if not line:
                    if not in_table:
                        doc.add_paragraph()
                    continue
                
                # Handle markdown tables
                if '|' in line and line.count('|') >= 2:
                    cells = [cell.strip() for cell in original_line.split('|') if cell.strip()]
                    if cells and not all(c == '-' for c in cells[0]):
                        if not in_table:
                            table_headers = cells
                            table_data = [cells]
                            in_table = True
                        else:
                            table_data.append(cells)
                        continue
                elif in_table:
                    if table_data:
                        table = doc.add_table(rows=len(table_data), cols=len(table_data[0]))
                        table.style = 'Light Grid Accent 1'
                        for i, row_data in enumerate(table_data):
                            for j, cell_data in enumerate(row_data):
                                cell = table.rows[i].cells[j]
                                cell.text = cell_data
                                if i == 0:
                                    for paragraph in cell.paragraphs:
                                        for run in paragraph.runs:
                                            run.font.bold = True
                                            run.font.size = Pt(11)
                    in_table = False
                    table_data = []
                    table_headers = None
                
                # Headers
                if line.startswith('# '):
                    heading = doc.add_heading(line[2:], level=1)
                    heading.style.font.name = 'Calibri'
                    heading.style.font.size = Pt(18)
                    heading.style.font.bold = True
                elif line.startswith('## '):
                    heading = doc.add_heading(line[3:], level=2)
                    heading.style.font.name = 'Calibri'
                    heading.style.font.size = Pt(16)
                    heading.style.font.bold = True
                elif line.startswith('### '):
                    heading = doc.add_heading(line[4:], level=3)
                    heading.style.font.name = 'Calibri'
                    heading.style.font.size = Pt(14)
                    heading.style.font.bold = True
                elif line.startswith('#### '):
                    heading = doc.add_heading(line[5:], level=4)
                    heading.style.font.name = 'Calibri'
                    heading.style.font.size = Pt(12)
                    heading.style.font.bold = True
                elif line.startswith('##### '):
                    heading = doc.add_heading(line[6:], level=5)
                    heading.style.font.name = 'Calibri'
                    heading.style.font.size = Pt(11)
                    heading.style.font.bold = True
                elif line.startswith('###### '):
                    heading = doc.add_heading(line[7:], level=6)
                    heading.style.font.name = 'Calibri'
                    heading.style.font.size = Pt(11)
                    heading.style.font.bold = True
                # Lists
                elif line.startswith('- ') or line.startswith('* '):
                    text = line[2:].strip()
                    para = doc.add_paragraph(text, style='List Bullet')
                    para.style.font.name = 'Calibri'
                    para.style.font.size = Pt(11)
                elif re.match(r'^\d+\.\s', line):
                    text = re.sub(r'^\d+\.\s', '', line)
                    para = doc.add_paragraph(text, style='List Number')
                    para.style.font.name = 'Calibri'
                    para.style.font.size = Pt(11)
                # Regular paragraphs
                else:
                    para = doc.add_paragraph()
                    # Process inline formatting
                    parts = re.split(r'(\*\*.*?\*\*|\*.*?\*|`.*?`|\[.*?\]\(.*?\))', line)
                    for part in parts:
                        if part.startswith('**') and part.endswith('**'):
                            run = para.add_run(part[2:-2])
                            run.bold = True
                            run.font.name = 'Calibri'
                            run.font.size = Pt(11)
                        elif part.startswith('*') and part.endswith('*') and not part.startswith('**'):
                            run = para.add_run(part[1:-1])
                            run.italic = True
                            run.font.name = 'Calibri'
                            run.font.size = Pt(11)
                        elif part.startswith('`') and part.endswith('`'):
                            run = para.add_run(part[1:-1])
                            run.font.name = 'Courier New'
                            run.font.size = Pt(10)
                        elif part.startswith('[') and '](' in part:
                            link_text = re.search(r'\[(.*?)\]', part).group(1)
                            run = para.add_run(link_text)
                            run.font.underline = True
                            run.font.name = 'Calibri'
                            run.font.size = Pt(11)
                        elif part:
                            run = para.add_run(part)
                            run.font.name = 'Calibri'
                            run.font.size = Pt(11)
            
            # Handle any remaining table
            if in_table and table_data:
                table = doc.add_table(rows=len(table_data), cols=len(table_data[0]))
                table.style = 'Light Grid Accent 1'
                for i, row_data in enumerate(table_data):
                    for j, cell_data in enumerate(row_data):
                        cell = table.rows[i].cells[j]
                        cell.text = cell_data
                        if i == 0:
                            for paragraph in cell.paragraphs:
                                for run in paragraph.runs:
                                    run.font.bold = True
                                    run.font.size = Pt(11)
            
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


