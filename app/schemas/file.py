from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from app.schemas.base import BaseModelResponse

class FileCreate(BaseModel):
    """
    Schema for creating a new file record.
    """
    filename: str = Field(..., min_length=1, max_length=255, description="Name of the file")
    file_extension: str = Field(..., min_length=1, max_length=10, description="File extension")
    file_type: str = Field(..., min_length=1, max_length=50, description="MIME type of the file")
    file_size: int = Field(..., gt=0, description="File size in bytes")
    file_path: str = Field(..., min_length=1, description="Path where the file is stored")
    storage_type: Optional[str] = Field(None, description="Storage type (S3 or offline)")

class FileResponse(BaseModelResponse):
    """
    Schema for file response with encoded UUID.
    """
    filename: str
    file_extension: str
    file_type: str
    file_size: int
    file_path: str
    storage_type: str

class StorageInfo(BaseModel):
    """
    Schema for storage information.
    """
    stored_filename: str = Field(..., description="The stored filename")
    bucket: Optional[str] = Field(None, description="Storage bucket name (for S3)")
    size: int = Field(..., description="File size in bytes")

class FileUploadData(BaseModel):
    """
    Schema for file upload response data.
    """
    file: FileResponse = Field(..., description="File information")
    storage_info: StorageInfo = Field(..., description="Storage information")

class FileUploadResponse(BaseModel):
    """
    Schema for file upload response.
    """
    success: bool = Field(..., description="Indicates if the file upload was successful")
    data: Optional[FileUploadData] = Field(None, description="File and storage details if successful")
    error_type: Optional[str] = Field(None, description="Type of error if upload failed")
    error_message: Optional[str] = Field(None, description="Detailed error message if upload failed")
    error_id: Optional[str] = Field(None, description="Unique error identifier")
    details: Optional[dict] = Field(None, description="Additional error details")
