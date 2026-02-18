"""
CSV File Writer

Writer for CSV files.
"""

import os
import csv
import logging
from typing import Dict, Any
from .base_file_writer import BaseFileWriter

logger = logging.getLogger(__name__)


class CSVFileWriter(BaseFileWriter):
    """
    Writer for CSV files (.csv).
    """
    
    def __init__(self):
        """
        Initialize CSV file writer.
        """
        super().__init__()
        self.supported_extensions = {'.csv'}
        self.supported_mime_types = {
            'text/csv',
            'application/csv'
        }
    
    async def write_content(self, content: str, filename: str, output_path: str) -> Dict[str, Any]:
        """
        Write content to a CSV file.
        
        Args:
            content: Content to write (markdown or plain text)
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
            
            # Parse content - try to detect tables or convert to CSV format
            lines = content.split('\n')
            rows = []
            
            # Look for markdown tables
            table_found = False
            for line in lines:
                line = line.strip()
                
                # Skip empty lines
                if not line:
                    continue
                
                # Detect markdown table rows
                if '|' in line and line.count('|') >= 2:
                    # Parse markdown table row
                    cells = [cell.strip() for cell in line.split('|') if cell.strip()]
                    # Skip separator rows (all dashes)
                    if cells and not all(c and all(char == '-' for char in c) for c in cells):
                        rows.append(cells)
                        table_found = True
                elif not table_found and line:
                    # If no table found, treat each non-empty line as a row
                    rows.append([line])
            
            # If no table structure found, create single column CSV
            if not rows:
                rows = [[line.strip()] for line in lines if line.strip()]
            
            # Write to CSV file
            with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.writer(csvfile)
                writer.writerows(rows)
            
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
            logger.error(f"Failed to write CSV file {filename}: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }






