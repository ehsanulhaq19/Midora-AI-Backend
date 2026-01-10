from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.uuid_service import uuid_service
from app.utils.response_handler import handle_service_response, raise_http_exception
from app.constants.error_types import (
    ERROR_INVALID_ENCODED_UUID,
    ERROR_CONVERSATION_NOT_FOUND,
)
from app.schemas.response import SuccessResponse
from app.schemas.conversation import ConversationResponse

router = APIRouter()


@router.get("/{conversation_uuid}/details", response_model=SuccessResponse[ConversationResponse])
async def get_public_conversation_details(
    conversation_uuid: str,
    db: Session = Depends(get_db),
):
    """
    Public API to get conversation details without requiring user authentication.
    Access to this endpoint is protected by domain validation middleware; callers must provide
    a valid `X-Calling-Domain` header matching configured allowed domains.
    
    Args:
        conversation_uuid: Encoded UUID of the conversation
        db: Database session
        
    Returns:
        ConversationResponse: Conversation details
    """
    try:
        decoded_uuid = uuid_service.decode_uuid(conversation_uuid)
    except ValueError:
        raise_http_exception(
            error_type=ERROR_INVALID_ENCODED_UUID,
            error_id="CONV_GET_PUBLIC_001"
        )
    
    from app.repositories.conversation_repository import ConversationRepository
    conversation_repository = ConversationRepository(db)
    
    conversation = conversation_repository.get_conversation_by_uuid(decoded_uuid)
    
    if not conversation:
        raise_http_exception(
            error_type=ERROR_CONVERSATION_NOT_FOUND,
            error_id="CONV_GET_PUBLIC_002"
        )
    
    return {
        "success": True,
        "data": conversation.to_dict()
    }

