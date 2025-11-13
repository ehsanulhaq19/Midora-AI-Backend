"""
XLSX File Writer

Writer for Microsoft Excel files.
"""

import os
import logging
from typing import Dict, Any
from .base_file_writer import BaseFileWriter

logger = logging.getLogger(__name__)

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment
    XLSX_AVAILABLE = True
except ImportError:
    XLSX_AVAILABLE = False
    logger.warning("openpyxl not available, XLSX generation will not work")


class XLSXFileWriter(BaseFileWriter):
    """
    Writer for XLSX files (.xlsx, .xls).
    """
    
    def __init__(self):
        """
        Initialize XLSX file writer.
        """
        super().__init__()
        self.supported_extensions = {'.xlsx', '.xls'}
        self.supported_mime_types = {
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            'application/vnd.ms-excel'
        }
    
    async def write_content(self, content: str, filename: str, output_path: str) -> Dict[str, Any]:
        """
        Write content to an XLSX file.
        
        Args:
            content: Content to write (markdown or plain text)
            filename: Name of the file to create
            output_path: Directory path where file should be created
            
        Returns:
            Dict containing file path and metadata
        """
        try:
            if not XLSX_AVAILABLE:
                raise ImportError("openpyxl library is not available")
            
            # Ensure output directory exists
            os.makedirs(output_path, exist_ok=True)
            
            # Create full file path
            file_path = os.path.join(output_path, filename)
            
            # Create a new workbook
            wb = Workbook()
            ws = wb.active
            ws.title = "Content"
            
            # Parse content into rows
            lines = content.split('\n')
            row_num = 1
            
            for line in lines:
                line = line.strip()
                
                # Skip empty lines
                if not line:
                    row_num += 1
                    continue
                
                # Handle headers
                if line.startswith('# '):
                    cell = ws.cell(row=row_num, column=1, value=line[2:])
                    cell.font = Font(bold=True, size=14)
                    row_num += 1
                elif line.startswith('## '):
                    cell = ws.cell(row=row_num, column=1, value=line[3:])
                    cell.font = Font(bold=True, size=12)
                    row_num += 1
                # Handle lists
                elif line.startswith('- ') or line.startswith('* '):
                    ws.cell(row=row_num, column=1, value=line[2:])
                    row_num += 1
                elif line.startswith('1. ') or (line[0].isdigit() and '. ' in line[:5]):
                    ws.cell(row=row_num, column=1, value=line.split('. ', 1)[1] if '. ' in line else line)
                    row_num += 1
                # Handle tables (simple CSV-like)
                elif '|' in line and line.count('|') >= 2:
                    # Parse markdown table
                    cells = [cell.strip() for cell in line.split('|') if cell.strip()]
                    for col_num, cell_value in enumerate(cells, start=1):
                        if cell_value and not all(c == '-' for c in cell_value):  # Skip separator rows
                            ws.cell(row=row_num, column=col_num, value=cell_value)
                    row_num += 1
                # Regular text
                else:
                    ws.cell(row=row_num, column=1, value=line)
                    row_num += 1
            
            # Adjust column widths
            ws.column_dimensions['A'].width = 100
            
            # Save workbook
            wb.save(file_path)
            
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
            logger.error(f"Failed to write XLSX file {filename}: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }






