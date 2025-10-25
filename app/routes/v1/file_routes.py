from fastapi import APIRouter, Depends, UploadFile, File as FastAPIFile
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.file_service import FileService
from app.services.auth_service import AuthService
from app.schemas.file import FileUploadResponse
from app.utils.response_handler import handle_service_response
from app.constants.error_types import ERROR_INVALID_INPUT, ERROR_INVALID_TOKEN
from app.utils.response_handler import raise_http_exception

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
