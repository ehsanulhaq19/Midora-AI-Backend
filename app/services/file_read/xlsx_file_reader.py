"""
XLSX File Reader

Handles reading content from Microsoft Excel spreadsheets (.xlsx).
"""

import logging
from typing import Dict, Any
from .base_file_reader import BaseFileReader

logger = logging.getLogger(__name__)


class XLSXFileReader(BaseFileReader):
    """
    Reader for Microsoft Excel spreadsheets (.xlsx).
    
    Extracts text content from XLSX files.
    """
    
    def __init__(self):
        """
        Initialize the XLSX file reader.
        """
        super().__init__()
        self.supported_extensions = {'.xlsx'}
        self.supported_mime_types = {
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        }
    
    async def read_content(self, file_path: str, file_data: bytes) -> Dict[str, Any]:
        """
        Read content from XLSX files.
        
        Args:
            file_path: Path to the file
            file_data: Raw file data as bytes
            
        Returns:
            Dict containing extracted content and metadata
        """
        try:
            file_info = self.get_file_info(file_path, file_data)
            
            # Import openpyxl for XLSX processing
            try:
                from openpyxl import load_workbook
                from io import BytesIO
            except ImportError:
                logger.error("openpyxl is not installed. Cannot read XLSX files.")
                return {
                    "success": False,
                    "error": "XLSX processing library (openpyxl) not available",
                    "content_type": "xlsx",
                    "file_info": file_info,
                    "installation_help": {
                        "pip": "pip install openpyxl==3.1.2",
                        "requirements": "Add 'openpyxl==3.1.2' to requirements.txt",
                        "description": "openpyxl is required for reading Excel .xlsx files"
                    }
                }
            
            try:
                # Load workbook from bytes
                xlsx_file = BytesIO(file_data)
                workbook = load_workbook(xlsx_file, data_only=True)
                
                all_content = []
                sheet_count = 0
                total_cells = 0
                
                # Process each worksheet
                for sheet_name in workbook.sheetnames:
                    sheet_count += 1
                    worksheet = workbook[sheet_name]
                    
                    # Add sheet header
                    all_content.append(f"=== Sheet: {sheet_name} ===")
                    
                    # Extract data from cells
                    sheet_data = []
                    for row in worksheet.iter_rows(values_only=True):
                        row_data = []
                        for cell_value in row:
                            if cell_value is not None:
                                row_data.append(str(cell_value).strip())
                                total_cells += 1
                        if row_data:
                            sheet_data.append(" | ".join(row_data))
                    
                    if sheet_data:
                        all_content.extend(sheet_data)
                    else:
                        all_content.append("[Empty sheet]")
                    
                    all_content.append("")  # Add spacing between sheets
                
                full_content = "\n".join(all_content)
                
                if not full_content.strip():
                    return {
                        "success": True,
                        "content": "[No data found in spreadsheet]",
                        "content_type": "xlsx",
                        "file_info": file_info,
                        "sheet_count": sheet_count,
                        "total_cells": total_cells,
                        "extraction_method": "openpyxl"
                    }
                
                return {
                    "success": True,
                    "content": full_content,
                    "content_type": "xlsx",
                    "file_info": file_info,
                    "sheet_count": sheet_count,
                    "total_cells": total_cells,
                    "extraction_method": "openpyxl"
                }
                
            except Exception as e:
                logger.error(f"Failed to process XLSX file {file_path}: {str(e)}")
                return {
                    "success": False,
                    "error": f"Failed to process XLSX: {str(e)}",
                    "content_type": "xlsx",
                    "file_info": file_info
                }
                
        except Exception as e:
            logger.error(f"Failed to read XLSX file {file_path}: {str(e)}")
            return {
                "success": False,
                "error": f"Failed to read XLSX file: {str(e)}",
                "content_type": "xlsx",
                "file_info": self.get_file_info(file_path, file_data)
            }
