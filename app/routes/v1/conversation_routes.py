from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.services.auth_service import AuthService
from app.services.conversation_service import ConversationService
from app.services.uuid_service import uuid_service
from app.schemas.conversation import (
    ConversationCreate,
    ConversationResponse,
    ConversationListResponse
)
from app.constants.error_types import (
    ERROR_INVALID_TOKEN,
    ERROR_UNAUTHORIZED,
    ERROR_INVALID_ENCODED_UUID
)
from app.utils.error_handler import create_error_response

router = APIRouter()
security = HTTPBearer()

@router.get("", response_model=ConversationListResponse)
async def get_conversations(
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(10, ge=1, le=100, description="Items per page"),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get conversations for the authenticated user with pagination.
    
    Returns conversations where the user is a participant.
    
    Args:
        page: Page number for pagination (default: 1)
        per_page: Number of items per page (default: 10, max: 100)
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        ConversationListResponse: List of conversations with pagination info
    """
    auth_service = AuthService(db)
    user_info = auth_service.get_current_user(credentials.credentials)
    
    if not user_info:
        raise HTTPException(
            status_code=401,
            detail={
                "success": False,
                "error": {
                    "type": ERROR_INVALID_TOKEN,
                    "message": "Invalid or expired token",
                    "status_code": 401,
                    "error_id": "CONV_GET_001"
                }
            }
        )
    
    conversation_service = ConversationService(db)
    result = conversation_service.get_conversations_for_user(
        user_id=user_info["id"],
        page=page,
        per_page=per_page
    )
    
    if not result["success"]:
        raise HTTPException(
            status_code=400,
            detail=result
        )
    
    return result["data"]

@router.get("/{conversation_uuid}", response_model=ConversationResponse)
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
        raise HTTPException(
            status_code=401,
            detail={
                "success": False,
                "error": {
                    "type": ERROR_INVALID_TOKEN,
                    "message": "Invalid or expired token",
                    "status_code": 401,
                    "error_id": "CONV_GET_002"
                }
            }
        )
    
    try:
        decoded_uuid = uuid_service.decode_uuid(conversation_uuid)
    except ValueError:
        error_response = create_error_response(
            ERROR_INVALID_ENCODED_UUID,
            error_id="CONV_GET_003"
        )
        raise HTTPException(status_code=400, detail=error_response)
    
    conversation_service = ConversationService(db)
    result = conversation_service.get_conversation_by_uuid(
        conversation_uuid=decoded_uuid,
        user_id=user_info["id"]
    )
    
    if not result["success"]:
        raise HTTPException(
            status_code=400,
            detail=result
        )
    
    return result["data"]

@router.post("/", response_model=ConversationResponse)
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
        raise HTTPException(
            status_code=401,
            detail={
                "success": False,
                "error": {
                    "type": ERROR_INVALID_TOKEN,
                    "message": "Invalid or expired token",
                    "status_code": 401,
                    "error_id": "CONV_CREATE_001"
                }
            }
        )
    
    conversation_service = ConversationService(db)
    result = conversation_service.create_conversation(
        name=conversation_data.name,
        created_by=user_info["id"],
        user_ids=user_ids
    )
    
    if not result["success"]:
        raise HTTPException(
            status_code=400,
            detail=result
        )
    
    return result["data"]

@router.delete("/{conversation_uuid}")
async def delete_conversation(
    conversation_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Delete a conversation.
    
    Only the creator of the conversation can delete it.
    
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
        raise HTTPException(
            status_code=401,
            detail={
                "success": False,
                "error": {
                    "type": ERROR_INVALID_TOKEN,
                    "message": "Invalid or expired token",
                    "status_code": 401,
                    "error_id": "CONV_DELETE_001"
                }
            }
        )
    
    try:
        decoded_uuid = uuid_service.decode_uuid(conversation_uuid)
    except ValueError:
        error_response = create_error_response(
            ERROR_INVALID_ENCODED_UUID,
            error_id="CONV_DELETE_002"
        )
        raise HTTPException(status_code=400, detail=error_response)
    
    conversation_service = ConversationService(db)
    result = conversation_service.delete_conversation(
        conversation_uuid=decoded_uuid,
        user_id=user_info["id"]
    )
    
    if not result["success"]:
        raise HTTPException(
            status_code=400,
            detail=result
        )
    
    return result 