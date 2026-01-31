from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.auth_service import AuthService
from app.services.project_service import ProjectService
from app.services.uuid_service import uuid_service
from app.schemas.project import (
    ProjectCreate,
    ProjectUpdate,
    ProjectResponse,
    ProjectListResponse,
    ConversationInfo,
    ProjectFileResponse,
    ProjectConversationLinkRequest,
    ProjectConversationResponse
)
from app.schemas.response import SuccessResponse, PaginatedSuccessResponse, SimpleSuccessResponse
from app.utils.response_handler import raise_http_exception, handle_service_response
from app.constants.error_types import (
    ERROR_INVALID_TOKEN,
    ERROR_UNAUTHORIZED,
    ERROR_INVALID_ENCODED_UUID
)

router = APIRouter()
security = HTTPBearer()

@router.post("", response_model=SuccessResponse[ProjectResponse])
async def create_project(
    project_data: ProjectCreate,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Create a new project.
    
    Creates a project with the specified name for the authenticated user.
    
    Args:
        project_data: Project creation data containing name
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        ProjectResponse: Created project details
    """
    auth_service = AuthService(db)
    user_info = auth_service.get_current_user(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="PROJ_CREATE_001"
        )
    
    project_service = ProjectService(db)
    result = project_service.create_project(
        name=project_data.name,
        created_by=user_info["id"]
    )
    
    project_data = handle_service_response(result)
    
    return {
        "success": True,
        "data": project_data
    }

@router.get("", response_model=PaginatedSuccessResponse[ProjectResponse])
async def get_projects(
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(10, ge=1, le=100, description="Items per page"),
    order_by: str = Query("-created_at", description="Field to order by (e.g., 'id', '-id', 'name', '-name', 'created_at', '-created_at')"),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get projects for the authenticated user with pagination and ordering.
    
    Returns projects created by the user, ordered by the specified field in descending order by default.
    
    Args:
        page: Page number for pagination (default: 1)
        per_page: Number of items per page (default: 10, max: 100)
        order_by: Field to order by (default: "-created_at"). Use "-" prefix for descending order
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        ProjectListResponse: List of projects with pagination info
    """
    auth_service = AuthService(db)
    user_info = auth_service.get_current_user(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="PROJ_GET_001"
        )
    
    project_service = ProjectService(db)
    result = project_service.get_projects_for_user(
        user_id=user_info["id"],
        page=page,
        per_page=per_page,
        order_by=order_by
    )
    
    projects_data = handle_service_response(result)
    
    return {
        "success": True,
        "data": projects_data
    }

@router.get("/{project_uuid}", response_model=SuccessResponse[ProjectResponse])
async def get_project(
    project_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get a specific project by UUID.
    
    Only the creator of the project can access it.
    
    Args:
        project_uuid: Encoded UUID of the project
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        ProjectResponse: Project details
    """
    auth_service = AuthService(db)
    user_info = auth_service.get_current_user(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="PROJ_GET_002"
        )
    
    try:
        decoded_uuid = uuid_service.decode_uuid(project_uuid)
    except ValueError:
        raise_http_exception(
            error_type=ERROR_INVALID_ENCODED_UUID,
            error_id="PROJ_GET_003"
        )
    
    project_service = ProjectService(db)
    result = project_service.get_project_by_uuid(
        project_uuid=decoded_uuid,
        user_id=user_info["id"]
    )
    
    project_data = handle_service_response(result)
    
    return {
        "success": True,
        "data": project_data
    }

@router.put("/{project_uuid}", response_model=SuccessResponse[ProjectResponse])
async def update_project(
    project_uuid: str,
    project_data: ProjectUpdate,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Update a project's name.
    
    Only the creator of the project can update it.
    
    Args:
        project_uuid: Encoded UUID of the project
        project_data: Project update data containing new name
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        ProjectResponse: Updated project details
    """
    auth_service = AuthService(db)
    user_info = auth_service.get_current_user(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="PROJ_UPDATE_001"
        )
    
    try:
        decoded_uuid = uuid_service.decode_uuid(project_uuid)
    except ValueError:
        raise_http_exception(
            error_type=ERROR_INVALID_ENCODED_UUID,
            error_id="PROJ_UPDATE_002"
        )
    
    if not project_data.name:
        raise_http_exception(
            error_type=ERROR_INVALID_ENCODED_UUID,
            custom_message="Project name is required",
            error_id="PROJ_UPDATE_003"
        )
    
    project_service = ProjectService(db)
    result = project_service.update_project(
        project_uuid=decoded_uuid,
        new_name=project_data.name,
        user_id=user_info["id"]
    )
    
    project_data = handle_service_response(result)
    
    return {
        "success": True,
        "data": project_data
    }

@router.delete("/{project_uuid}", response_model=SimpleSuccessResponse)
async def delete_project(
    project_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Soft delete a project.
    
    Only the creator of the project can delete it.
    
    Args:
        project_uuid: Encoded UUID of the project
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Dict: Success message
    """
    auth_service = AuthService(db)
    user_info = auth_service.get_current_user(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="PROJ_DELETE_001"
        )
    
    try:
        decoded_uuid = uuid_service.decode_uuid(project_uuid)
    except ValueError:
        raise_http_exception(
            error_type=ERROR_INVALID_ENCODED_UUID,
            error_id="PROJ_DELETE_002"
        )
    
    project_service = ProjectService(db)
    result = project_service.delete_project(
        project_uuid=decoded_uuid,
        user_id=user_info["id"]
    )
    
    if not result["success"]:
        raise_http_exception(
            error_type=result.get("error_type", "ERROR_INTERNAL_SERVER_ERROR"),
            custom_message=result.get("error_message", "Failed to delete project"),
            error_id=result.get("error_id", "PROJ_DELETE_003")
        )
    
    return {
        "success": True,
        "data": {
            "message": result.get("message", "Project deleted successfully")
        }
    }

@router.get("/{project_uuid}/conversations", response_model=PaginatedSuccessResponse[ConversationInfo])
async def get_project_conversations(
    project_uuid: str,
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(10, ge=1, le=100, description="Items per page"),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get all conversations for a project.
    
    Returns paginated list of conversations (name and created_at) associated with the project.
    Only the creator of the project can access it.
    
    Args:
        project_uuid: Encoded UUID of the project
        page: Page number for pagination (default: 1)
        per_page: Number of items per page (default: 10, max: 100)
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        ProjectConversationsResponse: List of conversations with pagination info
    """
    auth_service = AuthService(db)
    user_info = auth_service.get_current_user(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="PROJ_CONV_GET_001"
        )
    
    try:
        decoded_uuid = uuid_service.decode_uuid(project_uuid)
    except ValueError:
        raise_http_exception(
            error_type=ERROR_INVALID_ENCODED_UUID,
            error_id="PROJ_CONV_GET_002"
        )
    
    project_service = ProjectService(db)
    result = project_service.get_project_conversations(
        project_uuid=decoded_uuid,
        user_id=user_info["id"],
        page=page,
        per_page=per_page
    )
    
    conversations_data = handle_service_response(result)
    
    return {
        "success": True,
        "data": conversations_data
    }

@router.post("/{project_uuid}/files/{file_uuid}", response_model=SuccessResponse[ProjectFileResponse])
async def add_project_file(
    project_uuid: str,
    file_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Add a file to a project.
    
    Adds the file to the project and creates embeddings for vector search.
    Only the creator of the project can add files.
    
    Args:
        project_uuid: Encoded UUID of the project
        file_uuid: Encoded UUID of the file
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        SuccessResponse: Project file relationship details
    """
    auth_service = AuthService(db)
    user_info = auth_service.get_current_user(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="PROJ_FILE_ADD_001"
        )
    
    try:
        decoded_project_uuid = uuid_service.decode_uuid(project_uuid)
        decoded_file_uuid = uuid_service.decode_uuid(file_uuid)
    except ValueError:
        raise_http_exception(
            error_type=ERROR_INVALID_ENCODED_UUID,
            error_id="PROJ_FILE_ADD_002"
        )
    
    project_service = ProjectService(db)
    result = await project_service.add_project_file(
        project_uuid=decoded_project_uuid,
        file_uuid=decoded_file_uuid,
        user_id=user_info["id"]
    )
    
    project_file_data = handle_service_response(result)
    
    return {
        "success": True,
        "data": project_file_data
    }

@router.get("/{project_uuid}/files", response_model=PaginatedSuccessResponse[ProjectFileResponse])
async def get_project_files(
    project_uuid: str,
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(20, ge=1, le=100, description="Items per page"),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get all files for a project with pagination.
    
    Returns paginated list of files associated with the project.
    Only the creator of the project can access it.
    
    Args:
        project_uuid: Encoded UUID of the project
        page: Page number for pagination (default: 1)
        per_page: Number of items per page (default: 20, max: 100)
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        PaginatedSuccessResponse: List of files with pagination info
    """
    auth_service = AuthService(db)
    user_info = auth_service.get_current_user(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="PROJ_FILES_GET_001"
        )
    
    try:
        decoded_uuid = uuid_service.decode_uuid(project_uuid)
    except ValueError:
        raise_http_exception(
            error_type=ERROR_INVALID_ENCODED_UUID,
            error_id="PROJ_FILES_GET_002"
        )
    
    project_service = ProjectService(db)
    result = project_service.get_project_files(
        project_uuid=decoded_uuid,
        user_id=user_info["id"],
        page=page,
        per_page=per_page
    )
    
    files_data = handle_service_response(result)
    
    return {
        "success": True,
        "data": files_data
    }

@router.delete("/{project_uuid}/files/{file_uuid}", response_model=SimpleSuccessResponse)
async def remove_project_file(
    project_uuid: str,
    file_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Remove a file from a project.
    
    Removes the file from the project and deletes associated embeddings.
    Only the creator of the project can remove files.
    
    Args:
        project_uuid: Encoded UUID of the project
        file_uuid: Encoded UUID of the file
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        SimpleSuccessResponse: Success message
    """
    auth_service = AuthService(db)
    user_info = auth_service.get_current_user(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="PROJ_FILE_REMOVE_001"
        )
    
    try:
        decoded_project_uuid = uuid_service.decode_uuid(project_uuid)
        decoded_file_uuid = uuid_service.decode_uuid(file_uuid)
    except ValueError:
        raise_http_exception(
            error_type=ERROR_INVALID_ENCODED_UUID,
            error_id="PROJ_FILE_REMOVE_002"
        )
    
    project_service = ProjectService(db)
    result = await project_service.remove_project_file(
        project_uuid=decoded_project_uuid,
        file_uuid=decoded_file_uuid,
        user_id=user_info["id"]
    )
    
    if not result["success"]:
        raise_http_exception(
            error_type=result.get("error_type", "ERROR_INTERNAL_SERVER_ERROR"),
            custom_message=result.get("error_message", "Failed to remove file from project"),
            error_id=result.get("error_id", "PROJ_FILE_REMOVE_003")
        )
    
    return {
        "success": True,
        "data": {
            "message": result.get("message", "File removed from project successfully")
        }
    }

@router.post("/{project_uuid}/conversations/{conversation_uuid}/link", response_model=SuccessResponse[ProjectConversationResponse])
async def link_conversation_to_project(
    project_uuid: str,
    conversation_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Link a conversation to a project.
    
    Links a conversation to a project with the following validations:
    - Project must exist and belong to the authenticated user
    - Conversation must exist and belong to the authenticated user
    - If conversation is already linked to another project, removes that link first
    
    Args:
        project_uuid: Encoded UUID of the project
        conversation_uuid: Encoded UUID of the conversation
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        SuccessResponse: Project-conversation relationship details
    """
    auth_service = AuthService(db)
    user_info = auth_service.get_current_user(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="PROJ_CONV_LINK_ROUTE_001"
        )
    
    try:
        decoded_project_uuid = uuid_service.decode_uuid(project_uuid)
        decoded_conversation_uuid = uuid_service.decode_uuid(conversation_uuid)
    except ValueError:
        raise_http_exception(
            error_type=ERROR_INVALID_ENCODED_UUID,
            error_id="PROJ_CONV_LINK_ROUTE_002"
        )
    
    from app.services.project_conversation_service import ProjectConversationService
    project_conversation_service = ProjectConversationService(db)
    result = project_conversation_service.link_conversation_to_project(
        project_uuid=decoded_project_uuid,
        conversation_uuid=decoded_conversation_uuid,
        user_id=user_info["id"]
    )
    
    project_conversation_data = handle_service_response(result)
    
    return {
        "success": True,
        "data": project_conversation_data
    }

