from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.auth_service import AuthService
from app.services.message_service import MessageService
from app.services.uuid_service import uuid_service
from app.schemas.message import (
    MessageCreate,
    MessageUpdate,
    MessageResponse,
    MessageListResponse,
    GroupedMessageItem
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

@router.get("/conversations/{conversation_uuid}", response_model=PaginatedSuccessResponse[GroupedMessageItem])
async def get_messages(
    conversation_uuid: str,
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(20, ge=1, le=100, description="Items per page"),
    order_by: str = Query("-created_at", description="Order by field (e.g., 'id', '-id', 'created_at', '-created_at', 'updated_at', '-updated_at', 'content', '-content', 'sender_id', '-sender_id')"),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get grouped messages for a specific conversation with pagination and ordering.
    
    Messages are grouped by parent_message_id:
    - Single messages (no parent) are returned as "single_message" type
    - Multiple messages with same parent are returned as "multi_message" type
    
    Only users who are participants in the conversation can access its messages.
    
    Args:
        conversation_uuid: Encoded UUID of the conversation
        page: Page number for pagination (default: 1)
        per_page: Number of items per page (default: 20, max: 100)
        order_by: Order by field with optional '-' prefix for descending (default: '-created_at')
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        GroupedMessageListResponse: List of grouped messages with pagination info
    """
    auth_service = AuthService(db)
    user_info = auth_service.get_current_user_with_roles(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="MSG_GET_001"
        )
    
    try:
        decoded_conversation_uuid = uuid_service.decode_uuid(conversation_uuid)
    except ValueError:
        raise_http_exception(
            error_type=ERROR_INVALID_ENCODED_UUID,
            error_id="MSG_GET_002"
        )
    
    message_service = MessageService(db)
    result = message_service.get_grouped_messages_for_conversation(
        conversation_uuid=decoded_conversation_uuid,
        user_id=user_info["id"],
        page=page,
        per_page=per_page,
        order_by=order_by
    )
    
    # Handle service response and get the data
    messages_data = handle_service_response(result)
    
    return {
        "success": True,
        "data": messages_data
    }

@router.post("/conversations/{conversation_uuid}", response_model=SuccessResponse[MessageResponse])
async def create_message(
    conversation_uuid: str,
    message_data: MessageCreate,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Create a new message in a conversation.
    
    Only users who are participants in the conversation can create messages.
    
    Args:
        conversation_uuid: Encoded UUID of the conversation
        message_data: Message creation data
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        MessageResponse: Created message details
    """
    auth_service = AuthService(db)
    user_info = auth_service.get_current_user_with_roles(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="MSG_CREATE_001"
        )
    
    try:
        decoded_conversation_uuid = uuid_service.decode_uuid(conversation_uuid)
        
        print("decoded_uuid = ", conversation_uuid, decoded_conversation_uuid)
    except ValueError:
        raise_http_exception(
            error_type=ERROR_INVALID_ENCODED_UUID,
            error_id="MSG_CREATE_002"
        )
    
    message_service = MessageService(db)
    result = message_service.create_message(
        content=message_data.content,
        sender_id=user_info["id"],
        conversation_uuid=decoded_conversation_uuid
    )
    
    # Handle service response and get the data
    message_data = handle_service_response(result)
    
    return {
        "success": True,
        "data": message_data
    }

@router.put("/{message_uuid}", response_model=SuccessResponse[MessageResponse])
async def update_message(
    message_uuid: str,
    message_data: MessageUpdate,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Update a message.
    
    Only the sender of the message can update it.
    
    Args:
        message_uuid: Encoded UUID of the message
        message_data: Message update data
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        MessageResponse: Updated message details
    """
    auth_service = AuthService(db)
    user_info = auth_service.get_current_user_with_roles(credentials.credentials)
    
    if not user_info:
        raise HTTPException(
            status_code=401,
            detail={
                "success": False,
                "error": {
                    "type": ERROR_INVALID_TOKEN,
                    "message": "Invalid or expired token",
                    "status_code": 401,
                    "error_id": "MSG_UPDATE_001"
                }
            }
        )
    
    if not message_data.content:
        raise HTTPException(
            status_code=400,
            detail={
                "success": False,
                "error": {
                    "type": "EMPTY_MESSAGE_CONTENT",
                    "message": "Message content cannot be empty",
                    "status_code": 400,
                    "error_id": "MSG_UPDATE_002"
                }
            }
        )
    
    try:
        decoded_message_uuid = uuid_service.decode_uuid(message_uuid)
    except ValueError:
        error_response = create_error_response(
            ERROR_INVALID_ENCODED_UUID,
            error_id="MSG_UPDATE_003"
        )
        raise HTTPException(status_code=400, detail=error_response)
    
    message_service = MessageService(db)
    result = message_service.update_message(
        message_uuid=decoded_message_uuid,
        content=message_data.content,
        user_id=user_info["id"]
    )
    
    if not result["success"]:
        raise HTTPException(
            status_code=400,
            detail=result
        )
    
    return result["data"]

@router.delete("/{message_uuid}")
async def delete_message(
    message_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Delete a message.
    
    Only the sender of the message can delete it.
    
    Args:
        message_uuid: Encoded UUID of the message
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        Dict: Success message
    """
    auth_service = AuthService(db)
    user_info = auth_service.get_current_user_with_roles(credentials.credentials)
    
    if not user_info:
        raise HTTPException(
            status_code=401,
            detail={
                "success": False,
                "error": {
                    "type": ERROR_INVALID_TOKEN,
                    "message": "Invalid or expired token",
                    "status_code": 401,
                    "error_id": "MSG_DELETE_001"
                }
            }
        )
    
    try:
        decoded_message_uuid = uuid_service.decode_uuid(message_uuid)
    except ValueError:
        error_response = create_error_response(
            ERROR_INVALID_ENCODED_UUID,
            error_id="MSG_DELETE_002"
        )
        raise HTTPException(status_code=400, detail=error_response)
    
    message_service = MessageService(db)
    result = message_service.delete_message(
        message_uuid=decoded_message_uuid,
        user_id=user_info["id"]
    )
    
    if not result["success"]:
        raise HTTPException(
            status_code=400,
            detail=result
        )
    
    return result 