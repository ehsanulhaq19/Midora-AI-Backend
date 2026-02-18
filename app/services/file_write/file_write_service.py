"""
File Write Service

Main service for writing content to files using appropriate writers.
"""

import os
import logging
import uuid
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from app.core.config import settings
from app.services.storage.storage_factory import StorageFactory
from app.utils.response_handler import create_error_response
from app.constants.error_types import (
    ERROR_FILE_WRITE_FAILED,
    ERROR_INVALID_FILE_FORMAT,
    ERROR_UNSUPPORTED_FILE_TYPE
)
from .text_file_writer import TextFileWriter
from .pdf_file_writer import PDFFileWriter
from .docx_file_writer import DOCXFileWriter
from .xlsx_file_writer import XLSXFileWriter
from .csv_file_writer import CSVFileWriter
from .ppt_file_writer import PPTFileWriter
from .code_file_writer import CodeFileWriter

logger = logging.getLogger(__name__)


class FileWriteService:
    """
    Service for writing content to files using appropriate file writers.
    
    This service coordinates between file writers and storage services
    to create files in various formats and upload them to storage.
    """
    
    def __init__(self, db: Session):
        """
        Initialize the file write service.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.storage_service = StorageFactory.create_storage_service()
        self.write_path = settings.file_write_path
        
        self.writers = [
            TextFileWriter(),
            PDFFileWriter(),
            DOCXFileWriter(),
            XLSXFileWriter(),
            CSVFileWriter(),
            PPTFileWriter(),
            CodeFileWriter()
        ]
        
        # Ensure write directory exists
        os.makedirs(self.write_path, exist_ok=True)
    
    async def write_content_to_file(
        self,
        content: str,
        file_format: str,
        base_filename: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Write content to a file in the specified format.
        
        Args:
            content: Content to write (markdown or plain text)
            file_format: File format (pdf, docx, xlsx, xls, txt, csv, ppt, pptx)
            base_filename: Base filename (without extension). If not provided, a UUID will be used.
            
        Returns:
            Dict containing file path, filename, and metadata
        """
        try:
            # Normalize file format
            file_format = file_format.lower().strip()
            if file_format.startswith('.'):
                file_format = file_format[1:]
            
            format_to_ext = {
                'pdf': '.pdf',
                'docx': '.docx',
                'doc': '.docx',
                'xlsx': '.xlsx',
                'xls': '.xlsx',
                'txt': '.txt',
                'text': '.txt',
                'csv': '.csv',
                'ppt': '.pptx',
                'pptx': '.pptx',
                'md': '.md',
                'markdown': '.md',
                'py': '.py',
                'python': '.py',
                'js': '.js',
                'javascript': '.js',
                'jsx': '.jsx',
                'ts': '.ts',
                'typescript': '.ts',
                'tsx': '.tsx',
                'java': '.java',
                'cpp': '.cpp',
                'c++': '.cpp',
                'c': '.c',
                'cs': '.cs',
                'csharp': '.cs',
                'go': '.go',
                'golang': '.go',
                'rs': '.rs',
                'rust': '.rs',
                'php': '.php',
                'rb': '.rb',
                'ruby': '.rb',
                'swift': '.swift',
                'kt': '.kt',
                'kotlin': '.kt',
                'html': '.html',
                'htm': '.html',
                'css': '.css',
                'sql': '.sql',
                'sh': '.sh',
                'bash': '.sh',
                'yaml': '.yaml',
                'yml': '.yml',
                'json': '.json',
                'xml': '.xml'
            }
            
            if file_format not in format_to_ext:
                return create_error_response(
                    ERROR_INVALID_FILE_FORMAT,
                    f"Unsupported file format: {file_format}. Supported formats: {', '.join(format_to_ext.keys())}",
                    error_id="FILE_WRITE_001"
                )
            
            extension = format_to_ext[file_format]
            
            # Generate filename if not provided
            if not base_filename:
                base_filename = str(uuid.uuid4())
            
            filename = f"{base_filename}{extension}"
            
            # Find appropriate writer
            writer = self._find_appropriate_writer(extension)
            if not writer:
                return create_error_response(
                    ERROR_UNSUPPORTED_FILE_TYPE,
                    f"No writer available for format: {file_format}",
                    error_id="FILE_WRITE_002"
                )
            
            # Write file to temporary location
            write_result = await writer.write_content(content, filename, self.write_path)
            if not write_result.get("success"):
                return create_error_response(
                    ERROR_FILE_WRITE_FAILED,
                    write_result.get("error", "Failed to write file"),
                    error_id="FILE_WRITE_003"
                )
            
            file_path = write_result.get("file_path")
            file_info = write_result.get("file_info", {})
            
            # Read file content for upload
            with open(file_path, 'rb') as f:
                file_content = f.read()
            
            # Upload to storage
            storage_result = await self.storage_service.upload_file(
                file_content=file_content,
                filename=filename,
                folder="generated"
            )
            
            if not storage_result.get("success"):
                # Clean up temp file
                try:
                    os.remove(file_path)
                except:
                    pass
                return storage_result
            
            # Clean up temp file after successful upload
            try:
                os.remove(file_path)
            except Exception as e:
                logger.warning(f"Failed to clean up temp file {file_path}: {str(e)}")
            
            return {
                "success": True,
                "data": {
                    "filename": filename,
                    "file_path": storage_result.get("file_path"),
                    "storage_type": self._get_storage_type(),
                    "file_size": len(file_content),
                    "file_extension": extension,
                    "file_type": file_info.get("mime_type", "application/octet-stream"),
                    "storage_info": {
                        "stored_filename": storage_result.get("stored_filename", filename),
                        "bucket": storage_result.get("bucket"),
                        "size": storage_result.get("size", len(file_content))
                    }
                }
            }
            
        except Exception as e:
            logger.error(f"Failed to write content to file: {str(e)}")
            return create_error_response(
                ERROR_FILE_WRITE_FAILED,
                f"Failed to write file: {str(e)}",
                error_id="FILE_WRITE_004"
            )
    
    def _find_appropriate_writer(self, file_extension: str) -> Optional[object]:
        """
        Find the appropriate writer for a file extension.
        
        Args:
            file_extension: File extension (e.g., '.pdf', '.docx')
            
        Returns:
            Appropriate file writer instance or None if no writer found
        """
        for writer in self.writers:
            if writer.can_write(file_extension):
                return writer
        
        return None
    
    def _get_storage_type(self) -> str:
        """
        Get the current storage type based on configuration.
        
        Returns:
            str: Storage type ("s3" or "offline")
        """
        return settings.storage_type
    
    def get_supported_file_formats(self) -> Dict[str, Any]:
        """
        Get information about supported file formats.
        
        Returns:
            Dict containing supported file formats and extensions
        """
        supported_formats = {}
        
        for writer in self.writers:
            writer_name = writer.__class__.__name__.replace("FileWriter", "").lower()
            supported_formats[writer_name] = {
                "extensions": list(writer.supported_extensions),
                "mime_types": list(writer.supported_mime_types)
            }
        
        return {
            "success": True,
            "data": {
                "supported_formats": supported_formats,
                "total_writers": len(self.writers)
            }
        }





