"""
File Read Service

Main service for reading file content using appropriate readers.
"""

import logging
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from app.repositories.file_repository import FileRepository
from app.services.storage.storage_factory import StorageFactory
from app.services.uuid_service import uuid_service
from app.utils.response_handler import create_error_response
from app.constants.error_types import (
    ERROR_FILE_NOT_FOUND,
    ERROR_FILE_READ_FAILED,
    ERROR_UNSUPPORTED_FILE_TYPE
)
from .text_file_reader import TextFileReader
from .pdf_file_reader import PDFFileReader
from .image_file_reader import ImageFileReader
from .audio_file_reader import AudioFileReader
from .docx_file_reader import DOCXFileReader
from .xlsx_file_reader import XLSXFileReader
from .ppt_file_reader import PPTFileReader

logger = logging.getLogger(__name__)


class FileReadService:
    """
    Service for reading file content using appropriate file readers.
    
    This service coordinates between file storage, database, and file readers
    to extract content from various file types.
    """
    
    def __init__(self, db: Session):
        """
        Initialize the file read service.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.file_repository = FileRepository(db)
        self.storage_service = StorageFactory.create_storage_service()
        
        # Initialize file readers
        self.readers = [
            TextFileReader(),
            PDFFileReader(),
            ImageFileReader(),
            AudioFileReader(),
            DOCXFileReader(),
            XLSXFileReader(),
            PPTFileReader()
        ]
    
    async def read_file_content(self, file_uuid: str) -> Dict[str, Any]:
        """
        Read content from a file by its UUID.
        
        Args:
            file_uuid: Encoded UUID of the file
            
        Returns:
            Dict containing file content and metadata
        """
        try:
            # Decode the file UUID
            try:
                decoded_uuid = uuid_service.decode_uuid(file_uuid)
            except ValueError:
                return create_error_response(
                    ERROR_FILE_NOT_FOUND,
                    "Invalid file UUID format",
                    error_id="FILE_READ_001"
                )
            
            # Get file information from database
            file_result = self.file_repository.get_file_by_uuid(decoded_uuid)
            if not file_result.get("success"):
                return create_error_response(
                    ERROR_FILE_NOT_FOUND,
                    "File not found in database",
                    error_id="FILE_READ_002"
                )
            
            file_data = file_result.get("data", {})
            file_path = file_data.get("file_path")
            storage_type = file_data.get("storage_type", "offline")
            
            if not file_path:
                return create_error_response(
                    ERROR_FILE_NOT_FOUND,
                    "File path not found",
                    error_id="FILE_READ_003"
                )
            
            # Download file content from storage
            try:
                file_content = await self.storage_service.download_file(file_path)
                if not file_content:
                    return create_error_response(
                        ERROR_FILE_NOT_FOUND,
                        "File not found in storage",
                        error_id="FILE_READ_004"
                    )
            except Exception as e:
                logger.error(f"Failed to download file {file_path}: {str(e)}")
                return create_error_response(
                    ERROR_FILE_READ_FAILED,
                    f"Failed to download file: {str(e)}",
                    error_id="FILE_READ_005"
                )
            
            # Find appropriate reader for the file
            reader = self._find_appropriate_reader(file_data)
            if not reader:
                return create_error_response(
                    ERROR_UNSUPPORTED_FILE_TYPE,
                    f"Unsupported file type: {file_data.get('file_extension', 'unknown')}",
                    error_id="FILE_READ_006"
                )
            
            # Read file content using the appropriate reader
            content_result = await reader.read_content(file_path, file_content)
            print("-------content_result---------", content_result)
            if not content_result.get("success"):
                return create_error_response(
                    ERROR_FILE_READ_FAILED,
                    content_result.get("error", "Failed to read file content"),
                    error_id="FILE_READ_007"
                )
            
            # Prepare response
            return {
                "success": True,
                "data": {
                    "file_uuid": file_uuid,
                    "filename": file_data.get("filename"),
                    "file_type": file_data.get("file_type"),
                    "file_extension": file_data.get("file_extension"),
                    "storage_type": storage_type,
                    "content": content_result.get("content"),
                    "content_type": content_result.get("content_type"),
                    "file_info": content_result.get("file_info"),
                    "extraction_metadata": {
                        k: v for k, v in content_result.items() 
                        if k not in ["success", "content", "content_type", "file_info"]
                    }
                }
            }
            
        except Exception as e:
            logger.error(f"Failed to read file content for UUID {file_uuid}: {str(e)}")
            return create_error_response(
                ERROR_FILE_READ_FAILED,
                f"Failed to read file content: {str(e)}",
                error_id="FILE_READ_008"
            )
    
    async def read_multiple_files_content(self, file_uuids: List[str]) -> Dict[str, Any]:
        """
        Read content from multiple files by their UUIDs.
        
        Args:
            file_uuids: List of encoded UUIDs of the files
            
        Returns:
            Dict containing list of file contents and metadata
        """
        try:
            if not file_uuids:
                return {
                    "success": True,
                    "data": {
                        "files": [],
                        "total_files": 0,
                        "successful_reads": 0,
                        "failed_reads": 0
                    }
                }
            
            files_content = []
            successful_reads = 0
            failed_reads = 0
            
            for file_uuid in file_uuids:
                result = await self.read_file_content(file_uuid)
                if result.get("success"):
                    files_content.append(result.get("data"))
                    successful_reads += 1
                else:
                    # Add error information for failed files
                    files_content.append({
                        "file_uuid": file_uuid,
                        "error": result.get("error_message"),
                        "error_type": result.get("error_type")
                    })
                    failed_reads += 1
            
            return {
                "success": True,
                "data": {
                    "files": files_content,
                    "total_files": len(file_uuids),
                    "successful_reads": successful_reads,
                    "failed_reads": failed_reads
                }
            }
            
        except Exception as e:
            logger.error(f"Failed to read multiple files content: {str(e)}")
            return create_error_response(
                ERROR_FILE_READ_FAILED,
                f"Failed to read multiple files content: {str(e)}",
                error_id="FILE_READ_009"
            )
    
    def _find_appropriate_reader(self, file_data: Dict[str, Any]) -> Optional[object]:
        """
        Find the appropriate reader for a file based on its type and extension.
        
        Args:
            file_data: File data from database
            
        Returns:
            Appropriate file reader instance or None if no reader found
        """
        file_path = file_data.get("file_path", "")
        file_type = file_data.get("file_type", "")
        
        for reader in self.readers:
            if reader.can_read(file_path, file_type):
                return reader
        
        return None
    
    def get_supported_file_types(self) -> Dict[str, Any]:
        """
        Get information about supported file types.
        
        Returns:
            Dict containing supported file types and extensions
        """
        supported_types = {}
        
        for reader in self.readers:
            reader_name = reader.__class__.__name__.replace("FileReader", "").lower()
            supported_types[reader_name] = {
                "extensions": list(reader.supported_extensions),
                "mime_types": list(reader.supported_mime_types)
            }
        
        return {
            "success": True,
            "data": {
                "supported_types": supported_types,
                "total_readers": len(self.readers)
            }
        }
