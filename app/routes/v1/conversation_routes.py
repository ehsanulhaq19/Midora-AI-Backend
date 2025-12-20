from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from typing import List, Optional
from app.core.database import get_db
from app.services.auth_service import AuthService
from app.services.conversation_service import ConversationService
from app.services.uuid_service import uuid_service
from app.schemas.conversation import (
    ConversationCreate,
    ConversationResponse,
    ConversationListResponse
)
from app.schemas.response import SuccessResponse, PaginatedSuccessResponse
from app.utils.response_handler import raise_http_exception, handle_service_response
from app.constants.error_types import (
    ERROR_INVALID_TOKEN,
    ERROR_UNAUTHORIZED,
    ERROR_INVALID_ENCODED_UUID
)

router = APIRouter()
security = HTTPBearer()

@router.get("", response_model=PaginatedSuccessResponse[ConversationResponse])
async def get_conversations(
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(10, ge=1, le=100, description="Items per page"),
    order_by: str = Query("created_at", description="Field to order by (e.g., 'id', '-id', 'name', '-name', 'created_at', '-created_at')"),
    message_search: Optional[str] = Query(None, description="Search query to find conversations by message content"),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get conversations for the authenticated user with pagination and ordering.
    
    Returns conversations where the user is a participant, ordered by the specified field.
    If message_search is provided, searches for conversations containing similar messages.
    
    Args:
        page: Page number for pagination (default: 1)
        per_page: Number of items per page (default: 10, max: 100)
        order_by: Field to order by (default: "created_at"). Use "-" prefix for descending order
        message_search: Optional search query to find conversations by message content
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        ConversationListResponse: List of conversations with pagination info
    """
    auth_service = AuthService(db)
    user_info = auth_service.get_current_user(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="CONV_GET_001"
        )
    
    conversation_service = ConversationService(db)
    
    if message_search:
        result = await conversation_service.search_conversations_by_message(
            user_id=user_info["id"],
            search_query=message_search,
            page=page,
            per_page=per_page
        )
    else:
        result = conversation_service.get_conversations_for_user(
            user_id=user_info["id"],
            page=page,
            per_page=per_page,
            order_by=order_by
        )
    
    # Handle service response and get the data
    conversations_data = handle_service_response(result)
    
    return {
        "success": True,
        "data": conversations_data
    }

@router.get("/{conversation_uuid}", response_model=SuccessResponse[ConversationResponse])
async def get_conversation(
    conversation_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get a specific conversation by UUID.
    
    Only users who are participants in the conversation can access it.
    
    Args:
        conversation_uuid: Encoded UUID of the conversation
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        ConversationResponse: Conversation details
    """
    auth_service = AuthService(db)
    user_info = auth_service.get_current_user(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="CONV_GET_002"
        )
    
    try:
        decoded_uuid = uuid_service.decode_uuid(conversation_uuid)
    except ValueError:
        raise_http_exception(
            error_type=ERROR_INVALID_ENCODED_UUID,
            error_id="CONV_GET_003"
        )
    
    conversation_service = ConversationService(db)
    result = conversation_service.get_conversation_by_uuid(
        conversation_uuid=decoded_uuid,
        user_id=user_info["id"]
    )
    
    # Handle service response and get the data
    conversation_data = handle_service_response(result)
    
    return {
        "success": True,
        "data": conversation_data
    }

@router.post("", response_model=SuccessResponse[ConversationResponse])
async def create_conversation(
    conversation_data: ConversationCreate,
    user_ids: List[int] = Query([], description="List of user IDs to add to conversation"),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Create a new conversation.
    
    Creates a conversation with the specified name and adds the creator and specified users as participants.
    
    Args:
        conversation_data: Conversation creation data
        user_ids: List of user IDs to add to the conversation
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        ConversationResponse: Created conversation details
    """
    auth_service = AuthService(db)
    user_info = auth_service.get_current_user(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="CONV_CREATE_001"
        )
    
    conversation_service = ConversationService(db)
    result = conversation_service.create_conversation(
        name=conversation_data.name,
        created_by=user_info["id"],
        user_ids=user_ids
    )
    
    # Handle service response and get the data
    conversation_data = handle_service_response(result)
    
    return {
        "success": True,
        "data": conversation_data
    }

@router.delete("/{conversation_uuid}")
async def delete_conversation(
    conversation_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Soft delete a conversation.
    
    Only the creator of the conversation can delete it.
    This will also remove all vector embeddings from the vector database and conversation_embedding table.
    
    Args:
        conversation_uuid: Encoded UUID of the conversation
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
            error_id="CONV_DELETE_001"
        )
    
    try:
        decoded_uuid = uuid_service.decode_uuid(conversation_uuid)
    except ValueError:
        raise_http_exception(
            error_type=ERROR_INVALID_ENCODED_UUID,
            error_id="CONV_DELETE_002"
        )
    
    conversation_service = ConversationService(db)
    result = await conversation_service.delete_conversation(
        conversation_uuid=decoded_uuid,
        user_id=user_info["id"]
    )
    
    if not result["success"]:
        raise_http_exception(
            error_type=result.get("error_type", ERROR_CONVERSATION_DELETION_FAILED),
            custom_message=result.get("error_message"),
            error_id=result.get("error_id", "CONV_DELETE_003")
        )
    
    return {
        "success": True,
        "data": {
            "message": result.get("message", "Conversation deleted successfully")
        }
    }

@router.post("/{conversation_uuid}/archive", response_model=SuccessResponse[ConversationResponse])
async def archive_conversation(
    conversation_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Archive a conversation.
    
    Only the creator of the conversation can archive it.
    Archived conversations will not appear in GET API responses.
    
    Args:
        conversation_uuid: Encoded UUID of the conversation
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        ConversationResponse: Archived conversation details
    """
    auth_service = AuthService(db)
    user_info = auth_service.get_current_user(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="CONV_ARCHIVE_001"
        )
    
    try:
        decoded_uuid = uuid_service.decode_uuid(conversation_uuid)
    except ValueError:
        raise_http_exception(
            error_type=ERROR_INVALID_ENCODED_UUID,
            error_id="CONV_ARCHIVE_002"
        )
    
    conversation_service = ConversationService(db)
    result = conversation_service.archive_conversation(
        conversation_uuid=decoded_uuid,
        user_id=user_info["id"]
    )
    
    conversation_data = handle_service_response(result)
    
    return {
        "success": True,
        "data": conversation_data
    }

@router.post("/{conversation_uuid}/unarchive", response_model=SuccessResponse[ConversationResponse])
async def unarchive_conversation(
    conversation_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Unarchive a conversation.
    
    Only the creator of the conversation can unarchive it.
    
    Args:
        conversation_uuid: Encoded UUID of the conversation
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        ConversationResponse: Unarchived conversation details
    """
    auth_service = AuthService(db)
    user_info = auth_service.get_current_user(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="CONV_UNARCHIVE_001"
        )
    
    try:
        decoded_uuid = uuid_service.decode_uuid(conversation_uuid)
    except ValueError:
        raise_http_exception(
            error_type=ERROR_INVALID_ENCODED_UUID,
            error_id="CONV_UNARCHIVE_002"
        )
    
    conversation_service = ConversationService(db)
    result = conversation_service.unarchive_conversation(
        conversation_uuid=decoded_uuid,
        user_id=user_info["id"]
    )
    
    conversation_data = handle_service_response(result)
    
    return {
        "success": True,
        "data": conversation_data
    } 