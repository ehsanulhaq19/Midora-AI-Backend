import os
import mimetypes
from typing import Dict, Any
from fastapi import UploadFile
from app.repositories.file_repository import FileRepository
from app.services.storage.storage_factory import StorageFactory
from app.core.config import settings
from app.constants.error_types import (
    ERROR_FILE_TOO_LARGE,
    ERROR_INVALID_FILE_TYPE,
    ERROR_FILE_UPLOAD_FAILED
)
from app.utils.response_handler import create_error_response

class FileService:
    """
    Service for file upload operations.
    
    This service handles file upload, validation, storage, and database record creation.
    """
    
    def __init__(self, db):
        """
        Initialize file service with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.file_repository = FileRepository(db)
        self.storage_service = StorageFactory.create_storage_service()
    
    def validate_file(self, file: UploadFile) -> Dict[str, Any]:
        """
        Validate uploaded file for size, type, and other constraints.
        
        Args:
            file: The uploaded file
            
        Returns:
            Dict containing validation result or error response
        """
        try:
            # Check file size
            max_size_bytes = settings.file_max_size_mb * 1024 * 1024
            
            # Read file content to check size
            file_content = file.file.read()
            file_size = len(file_content)
            
            # Reset file pointer
            file.file.seek(0)
            
            if file_size > max_size_bytes:
                return create_error_response(
                    ERROR_FILE_TOO_LARGE,
                    f"File size ({file_size / (1024*1024):.2f} MB) exceeds maximum allowed size ({settings.file_max_size_mb} MB)"
                )
            
            # Check file type
            if not file.content_type:
                file.content_type = mimetypes.guess_type(file.filename)[0] or "application/octet-stream"
            
            # Check if file type is allowed (exclude video and audio)
            forbidden_types = [
                "video/", "audio/"
            ]
            
            if any(file.content_type.startswith(forbidden_type) for forbidden_type in forbidden_types):
                return create_error_response(
                    ERROR_INVALID_FILE_TYPE,
                    f"File type '{file.content_type}' is not allowed. Video and audio files are not permitted."
                )
            
            return {
                "success": True,
                "data": {
                    "filename": file.filename,
                    "content_type": file.content_type,
                    "file_size": file_size,
                    "file_extension": self._get_file_extension(file.filename)
                }
            }
            
        except Exception as e:
            return create_error_response(
                ERROR_FILE_UPLOAD_FAILED,
                f"File validation failed: {str(e)}"
            )
    
    async def upload_file(self, file: UploadFile, user_id: int, folder: str = "") -> Dict[str, Any]:
        """
        Upload a file to storage and create database record.
        
        Args:
            file: The uploaded file
            user_id: The ID of the user uploading the file
            folder: Optional folder to store the file in
            
        Returns:
            Dict containing upload result or error response
        """
        try:
            # Validate file
            validation_result = self.validate_file(file)
            if not validation_result.get("success", False):
                return validation_result
            
            validation_data = validation_result["data"]
            
            # Read file content
            file_content = file.file.read()
            file.file.seek(0)  # Reset file pointer
            
            # Upload to storage
            storage_result = await self.storage_service.upload_file(
                file_content=file_content,
                filename=validation_data["filename"],
                folder=folder
            )
            
            if not storage_result.get("success", False):
                return storage_result
            
            storage_data = storage_result
            
            # Create database record
            file_data = {
                "filename": validation_data["filename"],
                "file_extension": validation_data["file_extension"],
                "file_type": validation_data["content_type"],
                "file_size": validation_data["file_size"],
                "file_path": storage_data["file_path"],
                "storage_type": self._get_storage_type(),
                "user_id": user_id
            }
            
            db_result = self.file_repository.create_file(file_data)
            if not db_result.get("success", False):
                # If database creation fails, try to delete the uploaded file
                try:
                    await self.storage_service.delete_file(storage_data["file_path"])
                except:
                    pass  # Ignore cleanup errors
                return db_result
            
            # Map the file data according to FileResponse schema
            file_data = db_result["data"]
            file_response = {
                "uuid": file_data["encoded_uuid"],  # Use encoded_uuid as uuid in response
                "filename": file_data["filename"],
                "file_extension": file_data["file_extension"],
                "file_type": file_data["file_type"],
                "file_size": file_data["file_size"],
                "file_path": file_data["file_path"],
                "storage_type": file_data["storage_type"],
                "user_id": file_data["user_id"],
                "created_at": file_data["created_at"],
                "updated_at": file_data["updated_at"]
            }
            
            # Create storage info
            storage_info = {
                "stored_filename": storage_data.get("stored_filename", file_data["file_path"]),
                "bucket": storage_data.get("bucket"),
                "size": storage_data.get("size", file_data["file_size"])
            }
            
            return {
                "success": True,
                "data": {
                    "file": file_response,
                    "storage_info": storage_info
                }
            }
            
        except Exception as e:
            return create_error_response(
                ERROR_FILE_UPLOAD_FAILED,
                f"File upload failed: {str(e)}"
            )
    
    def _get_file_extension(self, filename: str) -> str:
        """
        Extract file extension from filename.
        
        Args:
            filename: The filename
            
        Returns:
            str: File extension (including the dot)
        """
        _, ext = os.path.splitext(filename)
        return ext.lower()
    
    def _get_storage_type(self) -> str:
        """
        Get the current storage type based on configuration.
        
        Returns:
            str: Storage type ("s3" or "offline")
        """
        return settings.storage_type
