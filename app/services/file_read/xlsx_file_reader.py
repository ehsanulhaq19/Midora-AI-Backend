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
        self.supported_extensions = {'.xlsx', '.xls'}
        self.supported_mime_types = {
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            'application/vnd.ms-excel'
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
            file_extension = file_info.get('extension', '').lower()
            
            from io import BytesIO
            
            if file_extension == '.xls':
                try:
                    import xlrd
                except ImportError:
                    logger.error("xlrd is not installed. Cannot read XLS files.")
                    return {
                        "success": False,
                        "error": "XLS processing library (xlrd) not available",
                        "content_type": "xls",
                        "file_info": file_info,
                        "installation_help": {
                            "pip": "pip install xlrd==1.2.0",
                            "requirements": "Add 'xlrd==1.2.0' to requirements.txt",
                            "description": "xlrd is required for reading Excel .xls files"
                        }
                    }
                
                try:
                    xls_file = BytesIO(file_data)
                    workbook = xlrd.open_workbook(file_contents=xls_file.read())
                    
                    all_content = []
                    sheet_count = 0
                    total_cells = 0
                    
                    for sheet_name in workbook.sheet_names():
                        sheet_count += 1
                        worksheet = workbook.sheet_by_name(sheet_name)
                        
                        all_content.append(f"=== Sheet: {sheet_name} ===")
                        
                        sheet_data = []
                        for row_idx in range(worksheet.nrows):
                            row_data = []
                            for col_idx in range(worksheet.ncols):
                                cell_value = worksheet.cell_value(row_idx, col_idx)
                                if cell_value is not None and cell_value != '':
                                    row_data.append(str(cell_value).strip())
                                    total_cells += 1
                            if row_data:
                                sheet_data.append(" | ".join(row_data))
                        
                        if sheet_data:
                            all_content.extend(sheet_data)
                        else:
                            all_content.append("[Empty sheet]")
                        
                        all_content.append("")
                    
                    full_content = "\n".join(all_content)
                    
                    if not full_content.strip():
                        return {
                            "success": True,
                            "content": "[No data found in spreadsheet]",
                            "content_type": "xls",
                            "file_info": file_info,
                            "sheet_count": sheet_count,
                            "total_cells": total_cells,
                            "extraction_method": "xlrd"
                        }
                    
                    return {
                        "success": True,
                        "content": full_content,
                        "content_type": "xls",
                        "file_info": file_info,
                        "sheet_count": sheet_count,
                        "total_cells": total_cells,
                        "extraction_method": "xlrd"
                    }
                    
                except Exception as e:
                    logger.error(f"Failed to process XLS file {file_path}: {str(e)}")
                    return {
                        "success": False,
                        "error": f"Failed to process XLS: {str(e)}",
                        "content_type": "xls",
                        "file_info": file_info
                    }
            else:
                try:
                    from openpyxl import load_workbook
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
                    xlsx_file = BytesIO(file_data)
                    workbook = load_workbook(xlsx_file, data_only=True)
                    
                    all_content = []
                    sheet_count = 0
                    total_cells = 0
                    
                    for sheet_name in workbook.sheetnames:
                        sheet_count += 1
                        worksheet = workbook[sheet_name]
                        
                        all_content.append(f"=== Sheet: {sheet_name} ===")
                        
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
                        
                        all_content.append("")
                    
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
            logger.error(f"Failed to read Excel file {file_path}: {str(e)}")
            return {
                "success": False,
                "error": f"Failed to read Excel file: {str(e)}",
                "content_type": "xlsx",
                "file_info": self.get_file_info(file_path, file_data)
            }
