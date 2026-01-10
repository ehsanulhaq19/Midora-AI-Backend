from fastapi import APIRouter, Query, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.message_service import MessageService
from app.services.uuid_service import uuid_service
from app.utils.response_handler import handle_service_response, raise_http_exception
from app.constants.error_types import (
    ERROR_INVALID_ENCODED_UUID,
)

router = APIRouter()


@router.get("/conversations/{conversation_uuid}")
async def get_public_grouped_messages(
    conversation_uuid: str,
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(20, ge=1, le=100, description="Items per page"),
    order_by: str = Query("-created_at", description="Order by field"),
    db: Session = Depends(get_db),
):
    """
    Public API to get grouped messages for a conversation without requiring user authentication.
    Access to this endpoint is protected by domain validation middleware; callers must provide
    a valid `X-Calling-Domain` header matching configured allowed domains.
    """
    try:
        decoded_uuid = uuid_service.decode_uuid(conversation_uuid)
    except ValueError:
        raise_http_exception(
            error_type=ERROR_INVALID_ENCODED_UUID,
            error_id="MSG_GET_GROUPED_PUBLIC_003"
        )

    message_service = MessageService(db)
    result = message_service.get_grouped_messages_for_conversation_public(
        conversation_uuid=decoded_uuid,
        page=page,
        per_page=per_page,
        order_by=order_by
    )

    messages_data = handle_service_response(result)

    return {
        "success": True,
        "data": messages_data
    }
