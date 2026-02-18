"""
PPT File Writer

Writer for PowerPoint presentations.
"""

import os
import logging
import re
from typing import Dict, Any
from .base_file_writer import BaseFileWriter

logger = logging.getLogger(__name__)

try:
    from pptx import Presentation
    from pptx.util import Inches, Pt
    from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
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
    
    def _parse_inline_formatting(self, text: str, paragraph):
        """
        Parse inline markdown formatting (bold, italic, code, links) and apply to paragraph.
        
        Args:
            text: Text with markdown formatting
            paragraph: Paragraph object to add runs to
        """
        # Split by markdown patterns while preserving them
        parts = re.split(r'(\*\*.*?\*\*|\*.*?\*|`.*?`|\[.*?\]\(.*?\)|__.*?__|_.*?_)', text)
        
        for part in parts:
            if not part:
                continue
            
            # Bold: **text**
            if part.startswith('**') and part.endswith('**'):
                run = paragraph.add_run(part[2:-2])
                run.font.bold = True
                run.font.size = Pt(14)
            # Italic: *text* or _text_
            elif (part.startswith('*') and part.endswith('*') and not part.startswith('**')) or \
                 (part.startswith('_') and part.endswith('_') and not part.startswith('__')):
                run = paragraph.add_run(part[1:-1])
                run.font.italic = True
                run.font.size = Pt(14)
            # Bold+Italic: __text__
            elif part.startswith('__') and part.endswith('__'):
                run = paragraph.add_run(part[2:-2])
                run.font.bold = True
                run.font.italic = True
                run.font.size = Pt(14)
            # Code: `text`
            elif part.startswith('`') and part.endswith('`'):
                run = paragraph.add_run(part[1:-1])
                run.font.name = 'Courier New'
                run.font.size = Pt(12)
            # Link: [text](url)
            elif part.startswith('[') and '](' in part:
                match = re.search(r'\[(.*?)\]\((.*?)\)', part)
                if match:
                    link_text = match.group(1)
                    link_url = match.group(2)
                    run = paragraph.add_run(link_text)
                    run.hyperlink.address = link_url
                    run.font.underline = True
                    run.font.size = Pt(14)
            else:
                # Regular text
                run = paragraph.add_run(part)
                run.font.size = Pt(14)
    
    async def write_content(self, content: str, filename: str, output_path: str) -> Dict[str, Any]:
        """
        Write content to a PPT file with proper markdown conversion.
        
        Args:
            content: Content to write (markdown format)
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
            text_frame = None
            in_code_block = False
            code_block_lines = []
            in_table = False
            table_data = []
            
            for line in lines:
                original_line = line
                line = line.strip()
                
                # Handle code blocks
                if line.startswith('```'):
                    if in_code_block:
                        # End code block
                        if code_block_lines and current_slide:
                            para = text_frame.add_paragraph()
                            run = para.add_run('Code:\n' + '\n'.join(code_block_lines))
                            run.font.name = 'Courier New'
                            run.font.size = Pt(10)
                        code_block_lines = []
                        in_code_block = False
                    else:
                        # Start code block
                        in_code_block = True
                    continue
                
                if in_code_block:
                    code_block_lines.append(line)
                    continue
                
                # Skip empty lines
                if not line:
                    if current_slide and not in_table:
                        text_frame.add_paragraph()
                    continue
                
                # Handle markdown tables
                if '|' in line and line.count('|') >= 2:
                    cells = [cell.strip() for cell in original_line.split('|') if cell.strip()]
                    # Skip separator rows (| --- | --- |)
                    if cells and not all(c and all(char == '-' for char in c) for c in cells):
                        if not in_table:
                            in_table = True
                            table_data = []
                        table_data.append(cells)
                    continue
                elif in_table and table_data:
                    # Flush table to slide
                    if not current_slide:
                        current_slide = prs.slides.add_slide(prs.slide_layouts[6])  # Blank layout
                        text_frame = current_slide.shapes.add_textbox(Inches(1), Inches(1), Inches(8), Inches(5)).text_frame
                    else:
                        text_frame.add_paragraph()  # Add spacing before table
                    
                    # Create table shape
                    rows = len(table_data)
                    cols = len(table_data[0]) if table_data else 1
                    
                    left = Inches(1)
                    top = Inches(1.5)
                    width = Inches(8)
                    height = Inches(min(4, rows * 0.5))
                    
                    table_shape = current_slide.shapes.add_table(rows, cols, left, top, width, height).table
                    
                    # Populate table
                    for i, row_data in enumerate(table_data):
                        for j, cell_value in enumerate(row_data):
                            if j < cols:
                                cell = table_shape.cell(i, j)
                                cell.text = cell_value
                                # Header row styling
                                if i == 0:
                                    for paragraph in cell.text_frame.paragraphs:
                                        for run in paragraph.runs:
                                            run.font.bold = True
                                            run.font.size = Pt(12)
                    
                    in_table = False
                    table_data = []
                    continue
                
                # Headers indicate new slides
                if line.startswith('# '):
                    # Save previous slide if exists
                    if current_slide:
                        # Previous slide is already complete
                        pass
                    
                    # Create new slide
                    current_slide = prs.slides.add_slide(prs.slide_layouts[0])
                    title = current_slide.shapes.title
                    title.text = line[2:].strip()
                    title.text_frame.paragraphs[0].font.size = Pt(44)
                    text_frame = current_slide.shapes[0].text_frame
                    text_frame.word_wrap = True
                    
                elif line.startswith('## '):
                    if not current_slide:
                        current_slide = prs.slides.add_slide(prs.slide_layouts[0])
                        title = current_slide.shapes.title
                        title.text = line[3:].strip()
                        title.text_frame.paragraphs[0].font.size = Pt(44)
                        text_frame = current_slide.shapes[0].text_frame
                        text_frame.word_wrap = True
                    else:
                        para = text_frame.add_paragraph()
                        run = para.add_run(line[3:].strip())
                        run.font.bold = True
                        run.font.size = Pt(24)
                    
                elif line.startswith('### '):
                    if not current_slide:
                        current_slide = prs.slides.add_slide(prs.slide_layouts[0])
                        title = current_slide.shapes.title
                        title.text = "Content"
                        text_frame = current_slide.shapes[0].text_frame
                        text_frame.word_wrap = True
                    
                    para = text_frame.add_paragraph()
                    run = para.add_run(line[4:].strip())
                    run.font.bold = True
                    run.font.size = Pt(20)
                    
                elif line.startswith('#### ') or line.startswith('##### ') or line.startswith('###### '):
                    if not current_slide:
                        current_slide = prs.slides.add_slide(prs.slide_layouts[0])
                        title = current_slide.shapes.title
                        title.text = "Content"
                        text_frame = current_slide.shapes[0].text_frame
                        text_frame.word_wrap = True
                    
                    heading_text = re.sub(r'^#+\s+', '', line)
                    para = text_frame.add_paragraph()
                    run = para.add_run(heading_text.strip())
                    run.font.bold = True
                    run.font.size = Pt(18)
                    
                # Handle lists
                elif line.startswith('- ') or line.startswith('* '):
                    if not current_slide:
                        current_slide = prs.slides.add_slide(prs.slide_layouts[0])
                        title = current_slide.shapes.title
                        title.text = "Content"
                        text_frame = current_slide.shapes[0].text_frame
                        text_frame.word_wrap = True
                    
                    list_text = line[2:].strip()
                    para = text_frame.add_paragraph()
                    para.level = 0
                    para.space_before = Pt(6)
                    self._parse_inline_formatting(list_text, para)
                    
                elif re.match(r'^\d+\.\s', line):
                    if not current_slide:
                        current_slide = prs.slides.add_slide(prs.slide_layouts[0])
                        title = current_slide.shapes.title
                        title.text = "Content"
                        text_frame = current_slide.shapes[0].text_frame
                        text_frame.word_wrap = True
                    
                    list_text = re.sub(r'^\d+\.\s+', '', line)
                    para = text_frame.add_paragraph()
                    para.level = 0
                    para.space_before = Pt(6)
                    self._parse_inline_formatting(list_text, para)
                    
                # Regular paragraphs
                elif line:
                    if not current_slide:
                        current_slide = prs.slides.add_slide(prs.slide_layouts[0])
                        title = current_slide.shapes.title
                        title.text = "Content"
                        text_frame = current_slide.shapes[0].text_frame
                        text_frame.word_wrap = True
                    
                    para = text_frame.add_paragraph()
                    para.space_before = Pt(6)
                    self._parse_inline_formatting(line, para)
            
            # Handle any remaining table
            if in_table and table_data and current_slide:
                text_frame.add_paragraph()
                
                rows = len(table_data)
                cols = len(table_data[0]) if table_data else 1
                
                left = Inches(1)
                top = Inches(1.5)
                width = Inches(8)
                height = Inches(min(4, rows * 0.5))
                
                table_shape = current_slide.shapes.add_table(rows, cols, left, top, width, height).table
                
                for i, row_data in enumerate(table_data):
                    for j, cell_value in enumerate(row_data):
                        if j < cols:
                            cell = table_shape.cell(i, j)
                            cell.text = cell_value
                            if i == 0:
                                for paragraph in cell.text_frame.paragraphs:
                                    for run in paragraph.runs:
                                        run.font.bold = True
                                        run.font.size = Pt(12)
            
            # If no slides created, create one with all content
            if len(prs.slides) == 0:
                slide = prs.slides.add_slide(prs.slide_layouts[0])
                title = slide.shapes.title
                title.text = "Content"
                text_frame = slide.shapes[0].text_frame
                text_frame.word_wrap = True
                para = text_frame.add_paragraph()
                para.add_run(content[:1000])  # Limit to avoid overflow
            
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






