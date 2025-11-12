from fastapi import APIRouter, Depends, UploadFile, File as FastAPIFile
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.file_service import FileService
from app.services.auth_service import AuthService
from app.services.uuid_service import UUIDService
from app.repositories.file_repository import FileRepository
from app.repositories.message_file_repository import MessageFileRepository
from app.repositories.conversation_repository import ConversationRepository
from app.services.storage.storage_factory import StorageFactory
from app.schemas.file import FileUploadResponse
from app.utils.response_handler import handle_service_response
from app.constants.error_types import (
    ERROR_INVALID_INPUT,
    ERROR_INVALID_TOKEN,
    ERROR_FILE_NOT_FOUND,
    ERROR_FILE_ACCESS_DENIED,
    ERROR_FILE_DOWNLOAD_FAILED,
    ERROR_INVALID_ENCODED_UUID
)
from app.utils.response_handler import raise_http_exception
import logging

logger = logging.getLogger(__name__)

router = APIRouter()
security = HTTPBearer()

def get_file_service(db: Session = Depends(get_db)) -> FileService:
    """
    Get file service instance.
    
    Args:
        db: Database session
        
    Returns:
        FileService: File service instance
    """
    return FileService(db)

@router.post("/upload", response_model=FileUploadResponse)
async def upload_file(
    file: UploadFile = FastAPIFile(...),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
    file_service: FileService = Depends(get_file_service)
):
    """
    Upload a file to the system.
    
    This endpoint allows authenticated users to upload files. The file will be
    validated for size and type constraints, then stored using the configured
    storage backend (S3 or offline).
    
    Args:
        file: The file to upload
        credentials: HTTP Bearer token credentials
        db: Database session
        file_service: File service instance
        
    Returns:
        FileUploadResponse: Upload result with file information
        
    Raises:
        HTTPException: If upload fails or user is not authenticated
    """
    if not file.filename:
        raise_http_exception(
            ERROR_INVALID_INPUT,
            "No file provided"
        )
    
    # Validate JWT token and get current user
    auth_service = AuthService(db)
    user_info = auth_service.get_current_user(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="FILE_UPLOAD_001"
        )
    
    result = await file_service.upload_file(file, user_info["id"], "")
    
    # Check if the service result is an error
    if not result.get("success", False):
        error_type = result.get("error_type", "ERROR_INTERNAL_SERVER_ERROR")
        custom_message = result.get("error_message")
        additional_data = result.get("details")
        error_id = result.get("error_id")
        
        raise_http_exception(
            error_type=error_type,
            custom_message=custom_message,
            additional_data=additional_data,
            error_id=error_id
        )
    
    return result

@router.get("/download/{file_encoded_uuid}")
async def download_file(
    file_encoded_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Download a file by its encoded UUID.
    
    This endpoint:
    1. Decodes the file UUID
    2. Checks if a message is linked with the file
    3. Gets the conversation of the message
    4. Verifies the requesting user is part of the conversation
    5. Downloads the file from storage (S3 or offline)
    
    Args:
        file_encoded_uuid: Encoded UUID of the file to download
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        FileResponse: The file to download
        
    Raises:
        HTTPException: If file not found, access denied, or download fails
    """
    # Validate JWT token and get current user
    auth_service = AuthService(db)
    user_info = auth_service.get_current_user(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="FILE_DOWNLOAD_001"
        )
    
    # Decode file UUID
    uuid_service = UUIDService()
    try:
        decoded_file_uuid = uuid_service.decode_uuid(file_encoded_uuid)
    except ValueError:
        raise_http_exception(
            error_type=ERROR_INVALID_ENCODED_UUID,
            custom_message="Invalid file UUID format",
            error_id="FILE_DOWNLOAD_002"
        )
    
    # Get file information
    file_repo = FileRepository(db)
    file_result = file_repo.get_file_by_uuid(decoded_file_uuid)
    
    if not file_result.get("success"):
        raise_http_exception(
            error_type=ERROR_FILE_NOT_FOUND,
            custom_message="File not found",
            error_id="FILE_DOWNLOAD_003"
        )
    
    file_data = file_result.get("data", {})
    file_id = file_data.get("id")
    file_path = file_data.get("file_path")
    storage_type = file_data.get("storage_type", "offline")
    filename = file_data.get("filename")
    
    # Check if file is linked to a message
    message_file_repo = MessageFileRepository(db)
    messages_result = message_file_repo.get_messages_for_file(file_id)
    
    if not messages_result.get("success") or not messages_result.get("data"):
        # If file is not linked to any message, check if user owns the file
        if file_data.get("user_id") != user_info["id"]:
            raise_http_exception(
                error_type=ERROR_FILE_ACCESS_DENIED,
                custom_message="You are not authorized to access this file",
                error_id="FILE_DOWNLOAD_004"
            )
    else:
        # File is linked to messages, check conversation access
        messages = messages_result.get("data", [])
        if not messages:
            raise_http_exception(
                error_type=ERROR_FILE_ACCESS_DENIED,
                custom_message="You are not authorized to access this file",
                error_id="FILE_DOWNLOAD_005"
            )
        
        # Get conversation from first message
        from app.repositories.message_repository import MessageRepository
        message_repo = MessageRepository(db)
        first_message = messages[0]
        message_uuid = first_message.get("uuid")
        
        message_record = message_repo.get_message_by_uuid(message_uuid)
        if not message_record:
            raise_http_exception(
                error_type=ERROR_FILE_ACCESS_DENIED,
                custom_message="Cannot verify file access",
                error_id="FILE_DOWNLOAD_006"
            )
        
        conversation_id = getattr(message_record, "conversation_id", None)
        if not conversation_id:
            raise_http_exception(
                error_type=ERROR_FILE_ACCESS_DENIED,
                custom_message="Cannot verify file access",
                error_id="FILE_DOWNLOAD_006"
            )
        
        # Check if user is part of the conversation
        conversation_repo = ConversationRepository(db)
        has_access = conversation_repo.check_user_access_to_conversation(
            conversation_id,
            user_info["id"]
        )
        
        if not has_access:
            raise_http_exception(
                error_type=ERROR_FILE_ACCESS_DENIED,
                custom_message="You are not authorized to access this file",
                error_id="FILE_DOWNLOAD_007"
            )
    
    # Download file from storage
    try:
        storage_service = StorageFactory.create_storage_service()
        file_content = await storage_service.download_file(file_path)
        
        if not file_content:
            raise_http_exception(
                error_type=ERROR_FILE_NOT_FOUND,
                custom_message="File not found in storage",
                error_id="FILE_DOWNLOAD_008"
            )
        
        media_type = file_data.get("file_type")
        
        if not media_type:
            media_type = "application/octet-stream"
        
        # Return file as streaming response
        return StreamingResponse(
            iter([file_content]),
            media_type=media_type,
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Access-Control-Expose-Headers": "Content-Disposition"
            }
        )
        
    except Exception as e:
        logger.error(f"Failed to download file {file_encoded_uuid}: {str(e)}")
        raise_http_exception(
            error_type=ERROR_FILE_DOWNLOAD_FAILED,
            custom_message=f"Failed to download file: {str(e)}",
            error_id="FILE_DOWNLOAD_009"
        )
