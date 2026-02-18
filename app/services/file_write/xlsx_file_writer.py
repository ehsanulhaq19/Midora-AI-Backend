"""
XLSX File Writer

Writer for Microsoft Excel files.
"""

import os
import logging
import re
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
            
            # Set default font
            default_font = Font(name='Calibri', size=11)
            header_font = Font(name='Calibri', size=11, bold=True)
            title_font = Font(name='Calibri', size=14, bold=True)
            heading1_font = Font(name='Calibri', size=12, bold=True)
            
            # Parse content into rows
            # For Excel files, we only process table rows (markdown tables)
            # Non-table content should not be included as per tag parsing
            lines = content.split('\n')
            row_num = 1
            in_table = False
            table_data = []
            sheet_break_found = False
            
            for line in lines:
                original_line = line
                line = line.strip()
                
                # Skip empty lines
                if not line:
                    if not in_table:
                        continue
                    continue
                
                # Handle sheet breaks for multiple tables
                if line.strip() == "===SHEET_BREAK===":
                    if in_table and table_data:
                        # Flush current table
                        for i, row_data in enumerate(table_data):
                            for col_num, cell_value in enumerate(row_data, start=1):
                                cell = ws.cell(row=row_num, column=col_num, value=cell_value)
                                cell.font = header_font if i == 0 else default_font
                                cell.alignment = Alignment(horizontal='left', vertical='top', wrap_text=True)
                            row_num += 1
                        # Auto-adjust column widths
                        if table_data and len(table_data[0]) > 0:
                            for col_num in range(1, len(table_data[0]) + 1):
                                max_length = 0
                                for row_data in table_data:
                                    if col_num <= len(row_data):
                                        cell_value = str(row_data[col_num - 1])
                                        if len(cell_value) > max_length:
                                            max_length = len(cell_value)
                                adjusted_width = min(max(max_length + 2, 10), 50)
                                col_letter = ws.cell(row=row_num - len(table_data), column=col_num).column_letter
                                ws.column_dimensions[col_letter].width = adjusted_width
                        table_data = []
                        in_table = False
                    
                    # Create new sheet for next table
                    if not sheet_break_found:
                        ws.title = "Sheet1"
                        sheet_break_found = True
                    
                    ws = wb.create_sheet(title=f"Sheet{len(wb.sheetnames) + 1}")
                    row_num = 1
                    continue
                
                # Handle markdown tables - ONLY process table rows
                if '|' in line and line.count('|') >= 2:
                    cells = [cell.strip() for cell in original_line.split('|') if cell.strip()]
                    # Skip separator rows (| --- | --- |)
                    if cells and all(c == '-' for c in ''.join(cells)):
                        continue
                    # Add table row
                    if cells:
                        table_data.append(cells)
                        in_table = True
                        continue
                
                # If not a table row, skip it (for Excel, we only want tabular data)
                # This ensures only content between FileStart and FileEnd (which should be table rows) is processed
                if not in_table:
                    continue
                
                # If we were in a table and now have non-table content, flush the table
                if in_table and table_data:
                    # Write table
                    for i, row_data in enumerate(table_data):
                        for col_num, cell_value in enumerate(row_data, start=1):
                            cell = ws.cell(row=row_num, column=col_num, value=cell_value)
                            cell.font = header_font if i == 0 else default_font
                            cell.alignment = Alignment(horizontal='left', vertical='top', wrap_text=True)
                        row_num += 1
                    # Auto-adjust column widths for table
                    if table_data and len(table_data[0]) > 0:
                        for col_num in range(1, len(table_data[0]) + 1):
                            max_length = 0
                            for row_data in table_data:
                                if col_num <= len(row_data):
                                    cell_value = str(row_data[col_num - 1])
                                    if len(cell_value) > max_length:
                                        max_length = len(cell_value)
                            adjusted_width = min(max(max_length + 2, 10), 50)
                            col_letter = ws.cell(row=row_num - len(table_data), column=col_num).column_letter
                            ws.column_dimensions[col_letter].width = adjusted_width
                    
                    table_data = []
                    in_table = False
            
            # Handle any remaining table
            if in_table and table_data:
                for i, row_data in enumerate(table_data):
                    for col_num, cell_value in enumerate(row_data, start=1):
                        cell = ws.cell(row=row_num, column=col_num, value=cell_value)
                        cell.font = header_font if i == 0 else default_font
                        cell.alignment = Alignment(horizontal='left', vertical='top', wrap_text=True)
                    row_num += 1
                # Auto-adjust column widths
                if table_data and len(table_data[0]) > 0:
                    for col_num in range(1, len(table_data[0]) + 1):
                        max_length = 0
                        for row_data in table_data:
                            if col_num <= len(row_data):
                                cell_value = str(row_data[col_num - 1])
                                if len(cell_value) > max_length:
                                    max_length = len(cell_value)
                        adjusted_width = min(max(max_length + 2, 10), 50)
                        col_letter = ws.cell(row=row_num - len(table_data), column=col_num).column_letter
                        ws.column_dimensions[col_letter].width = adjusted_width
            
            # Remove default sheet if empty and we created other sheets
            if len(wb.sheetnames) > 1 and wb.sheetnames[0] == "Content":
                default_sheet = wb["Content"]
                if default_sheet.max_row == 1 and default_sheet.max_column == 1:
                    if not default_sheet.cell(1, 1).value:
                        wb.remove(default_sheet)
            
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






