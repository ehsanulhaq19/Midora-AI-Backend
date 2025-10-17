"""
AI Content Generation Routes
FastAPI routes for AI content generation with simplified routing
"""

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional, Dict, Any, AsyncGenerator
import json
import asyncio
from app.services.ai_routing_service import AIRoutingService
from app.services.auth_service import AuthService
from app.services.conversation_service import ConversationService
from app.services.message_service import MessageService
from app.services.bot_user_service import BotUserService
from app.services.uuid_service import UUIDService
from app.services.query_usage_service import QueryUsageService
from app.services.ai_status_message_service import AIStatusMessageService
from app.services.ai_content_streaming_service import AIContentStreamingService
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.core.database import get_db
from sqlalchemy.orm import Session
from app.constants.error_types import (
    ERROR_CONTENT_GENERATION_FAILED, 
    ERROR_INVALID_TOKEN,
    ERROR_BOT_USER_NOT_FOUND,
    ERROR_CONVERSATION_CREATION_FAILED,
    ERROR_MESSAGE_CREATION_FAILED,
    ERROR_INVALID_CONVERSATION_UUID,
    ERROR_UNETHICAL_CONTENT,
    ERROR_AI_MODEL_NOT_FOUND,
    ERROR_MESSAGE_NOT_FOUND
)
from app.models.query_usage import STATUS_SUCCESS, STATUS_FAILURE, STATUS_DECLINED
from app.schemas.response import SuccessResponse
from app.utils.response_handler import raise_http_exception

router = APIRouter()
security = HTTPBearer()
uuid_service = UUIDService()

def get_ai_routing_service(db: Session = Depends(get_db)) -> AIRoutingService:
    """Get AI routing service with database session"""
    return AIRoutingService(db)

class ContentGenerationRequest(BaseModel):
    """Request model for content generation"""
    query: str
    conversation_uuid: Optional[str] = None
    stream: Optional[bool] = False
    ai_model_uuid: Optional[str] = None

class RegenerateRequest(BaseModel):
    """Request model for message regeneration"""
    message_uuid: str
    ai_model_uuid: Optional[str] = None


class ContentGenerationData(BaseModel):
    """Data model for content generation response"""
    content: Optional[str]
    model_used: str
    query_category: Optional[str]
    # category_confidence: Optional[float]
    selected_provider: Optional[str]
    selected_model: Optional[str]
    conversation_uuid: Optional[str] = None


@router.post("/generate", response_model=SuccessResponse[ContentGenerationData])
async def generate_content(
    request: ContentGenerationRequest,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
    ai_routing_service: AIRoutingService = Depends(get_ai_routing_service)
):
    """
    Generate AI content with simplified routing and conversation management
    
    This endpoint:
    1. Authenticates the user
    2. Creates a new conversation if conversation_uuid is not provided
    3. Categorizes the user query using query category service
    4. Routes to appropriate AI provider based on category
    5. Uses default models for each provider
    6. Saves user query and AI response as messages
    7. Returns generated content with metadata and conversation_uuid
    """
    auth_service = AuthService(db)
    current_user = auth_service.get_current_user(credentials.credentials)
    
    if not current_user:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="AI_GEN_001"
        )
    
    conversation_service = ConversationService(db)
    message_service = MessageService(db)
    bot_service = BotUserService(db)
    
    bot_user = bot_service.get_bot_user()
    if not bot_user:
        raise_http_exception(
            error_type=ERROR_BOT_USER_NOT_FOUND,
            custom_message="Bot user not found in the system",
            error_id="AI_GEN_002"
        )
    
    from app.repositories.user_repository import UserRepository
    user_repo = UserRepository(db)
    bot_user_obj = user_repo.get_user_by_email("bot@midora.ai")
    if not bot_user_obj:
        raise_http_exception(
            error_type=ERROR_BOT_USER_NOT_FOUND,
            custom_message="Bot user not found in the system",
            error_id="AI_GEN_002"
        )
    
    conversation_uuid = request.conversation_uuid
    conversation_original_uuid = None
    
    if not conversation_uuid:
        conversation_name = f"{request.query[:50]}..." if len(request.query) > 50 else f"{request.query}"
        
        conversation_result = conversation_service.create_conversation(
            name=conversation_name,
            created_by=current_user["id"],
            user_ids=[bot_user_obj.id]
        )
        
        if not conversation_result.get("success"):
            raise_http_exception(
                error_type=ERROR_CONVERSATION_CREATION_FAILED,
                custom_message="Failed to create conversation",
                error_id="AI_GEN_003"
            )
        
        conversation_original_uuid = conversation_result["data"]["uuid"]
        conversation_uuid = conversation_result["data"]["encoded_uuid"]
    else:
        try:
            conversation_original_uuid = uuid_service.decode_uuid(conversation_uuid)
            from app.repositories.conversation_repository import ConversationRepository
            conv_repo = ConversationRepository(db)
            conversation = conv_repo.get_conversation_by_uuid(conversation_original_uuid)
            if not conversation:
                raise_http_exception(
                    error_type=ERROR_INVALID_CONVERSATION_UUID,
                    custom_message="Conversation not found",
                    error_id="AI_GEN_004"
                )
        except ValueError:
            raise_http_exception(
                error_type=ERROR_INVALID_CONVERSATION_UUID,
                custom_message="Invalid conversation UUID format",
                error_id="AI_GEN_005"
            )
    
    user_message_result = message_service.create_message(
        content=request.query,
        sender_id=current_user["id"],
        conversation_uuid=conversation_original_uuid
    )
    
    if not user_message_result.get("success"):
        raise_http_exception(
            error_type=ERROR_MESSAGE_CREATION_FAILED,
            custom_message="Failed to save user message",
            error_id="AI_GEN_006"
        )
    
    # Validate AI model UUID if provided
    if request.ai_model_uuid:
        try:
            uuid_service.decode_uuid(request.ai_model_uuid)
        except ValueError:
            raise_http_exception(
                error_type=ERROR_AI_MODEL_NOT_FOUND,
                custom_message="Invalid AI model UUID format",
                error_id="AI_GEN_008"
            )
    
    result = await ai_routing_service.generate_content(
        user_query=request.query,
        ai_model_uuid=request.ai_model_uuid,
        max_output_tokens=4000
    )
    
    # Initialize query usage service
    query_usage_service = QueryUsageService(db)
    
    # Determine status based on result
    if result.get("error"):
        status = STATUS_FAILURE
    elif result.get("is_unethical"):
        status = STATUS_DECLINED
    else:
        status = STATUS_SUCCESS
    
    if result.get("error"):
        # Check if it's an AI model not found error
        if "not found" in result.get("error", "").lower():
            raise_http_exception(
                error_type=ERROR_AI_MODEL_NOT_FOUND,
                custom_message=result.get("error", "AI model not found"),
                error_id="AI_GEN_009"
            )
        else:
            raise_http_exception(
                error_type=ERROR_CONTENT_GENERATION_FAILED,
                custom_message=result.get("error", "Content generation failed"),
                error_id="AI_GEN_010"
            )
    
    # Get parent message ID from UUID
    parent_message_result = message_service.get_message_by_uuid(user_message_result.get("data", {}).get("uuid"))
    parent_message_id = parent_message_result.get("data", {}).get("id") if parent_message_result.get("success") else None
    
    ai_message_result = message_service.create_message(
        content=result.get("content", ""),
        sender_id=bot_user_obj.id,
        conversation_uuid=conversation_original_uuid,
        parent_message_id=parent_message_id
    )
    
    # Create query usage record after AI message is created
    query_usage_result = query_usage_service.create_query_usage_record(
        user_id=current_user["id"],
        input_content=request.query,
        output_content=result.get("content", ""),
        selected_model=result.get("selected_model", "unknown"),
        selected_provider=result.get("selected_provider", "unknown"),
        query_category=result.get("query_category", "unknown"),
        model_selection_type=0,  # Auto selection
        input_message_uuid=user_message_result.get("data", {}).get("uuid"),
        output_message_uuid=ai_message_result.get("data", {}).get("uuid") if ai_message_result.get("success") else None,
        status=status
    )
    
    result["conversation_uuid"] = conversation_uuid
    
    if result.get("is_unethical"):
        raise_http_exception(
            error_type=ERROR_UNETHICAL_CONTENT,
            custom_message="Unethical content detected",
            error_id="AI_GEN_007"
        )
    
    # Create the response data
    response_data = ContentGenerationData(
        content=result.get("content"),
        model_used=result.get("model_used", "unknown"),
        query_category=result.get("query_category"),
        selected_provider=result.get("selected_provider"),
        selected_model=result.get("selected_model"),
        conversation_uuid=conversation_uuid
    )
    
    return {
        "success": True,
        "data": response_data
    }

@router.post("/generate-stream")
async def generate_content_stream(
    request: ContentGenerationRequest,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
    ai_routing_service: AIRoutingService = Depends(get_ai_routing_service)
):
    """
    Generate AI content with streaming response using intelligent model selection.
    
    This endpoint provides real-time streaming with two modes:
    1. Manual Mode: ai_model_uuid provided - Uses specific model after ethical check
    2. Auto Mode: No ai_model_uuid - Uses categorization and ranking for model selection
    
    The response is streamed as Server-Sent Events (SSE) with status messages at each step.
    Creates a parent-child relationship between the user query message and AI response message.
    
    Args:
        request: Content generation request with query and optional conversation UUID and model UUID
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        StreamingResponse: Real-time content stream with status messages
    """
    auth_service = AuthService(db)
    current_user = auth_service.get_current_user(credentials.credentials)
    
    if not current_user:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="AI_GEN_STREAM_001"
        )
    
    conversation_service = ConversationService(db)
    message_service = MessageService(db)
    bot_service = BotUserService(db)
    
    bot_user = bot_service.get_bot_user()
    if not bot_user:
        raise_http_exception(
            error_type=ERROR_BOT_USER_NOT_FOUND,
            custom_message="Bot user not found in the system",
            error_id="AI_GEN_STREAM_002"
        )
    
    from app.repositories.user_repository import UserRepository
    user_repo = UserRepository(db)
    bot_user_obj = user_repo.get_user_by_email("bot@midora.ai")
    if not bot_user_obj:
        raise_http_exception(
            error_type=ERROR_BOT_USER_NOT_FOUND,
            custom_message="Bot user not found in the system",
            error_id="AI_GEN_STREAM_002"
        )
    
    conversation_uuid = request.conversation_uuid
    conversation_original_uuid = None
    
    if not conversation_uuid:
        conversation_result = conversation_service.create_conversation(
            name=f"{request.query[:50]}...",
            created_by=current_user["id"]
        )
        
        if not conversation_result.get("success"):
            raise_http_exception(
                error_type=ERROR_CONVERSATION_CREATION_FAILED,
                custom_message="Failed to create conversation",
                error_id="AI_GEN_STREAM_003"
            )
        
        conversation_original_uuid = conversation_result.get("data", {}).get("uuid")
        conversation_uuid = uuid_service.encode_uuid(conversation_original_uuid)
    else:
        conversation_original_uuid = uuid_service.decode_uuid(conversation_uuid)
    
    from app.repositories.conversation_repository import ConversationRepository
    conv_repo = ConversationRepository(db)
    conversation = conv_repo.get_conversation_by_uuid(conversation_original_uuid)
    if not conversation:
        raise_http_exception(
            error_type=ERROR_INVALID_CONVERSATION_UUID,
            custom_message="Conversation not found",
            error_id="AI_GEN_STREAM_004"
        )
    conv_repo.add_conversation_users(conversation.id, [current_user["id"], bot_user_obj.id])
    
    user_message_result = message_service.create_message(
        content=request.query,
        sender_id=current_user["id"],
        conversation_uuid=conversation_original_uuid
    )
    
    if not user_message_result.get("success"):
        raise_http_exception(
            error_type=ERROR_MESSAGE_CREATION_FAILED,
            custom_message="Failed to save user message",
            error_id="AI_GEN_STREAM_004"
        )
    
    streaming_service = AIContentStreamingService(db)
    async def generate_stream() -> AsyncGenerator[str, None]:
        """
        Generate streaming content using AIContentStreamingService.
        Delegates all streaming logic to the dedicated service.
        """
        
        async for chunk in streaming_service.generate_stream(
            user_query=request.query,
            user_id=current_user["id"],
            conversation_uuid=conversation_uuid,
            conversation_original_uuid=conversation_original_uuid,
            user_message_uuid=user_message_result.get("data", {}).get("uuid"),
            user_message_data=user_message_result.get("data", {}),
            ai_model_uuid=request.ai_model_uuid
        ):
            yield chunk
    
    return StreamingResponse(
        generate_stream(),
        media_type="text/plain",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Content-Type": "text/event-stream",
        }
    )

@router.post("/regenerate-stream")
async def regenerate_content_stream(
    request: RegenerateRequest,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
    ai_routing_service: AIRoutingService = Depends(get_ai_routing_service)
):
    """
    Regenerate AI content stream based on parent message.
    
    This endpoint:
    1. Takes a message UUID and finds its parent message
    2. Uses the parent message content as the query for regeneration
    3. Generates a new AI response stream
    4. Saves the new response as a message with the same parent_message_id
    
    Args:
        request: Regeneration request with message UUID and optional AI model UUID
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        StreamingResponse: Real-time content stream with status messages
    """
    auth_service = AuthService(db)
    current_user = auth_service.get_current_user(credentials.credentials)
    
    if not current_user:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="AI_REGENERATE_STREAM_001"
        )
    
    message_service = MessageService(db)
    bot_service = BotUserService(db)
    
    bot_user = bot_service.get_bot_user()
    if not bot_user:
        raise_http_exception(
            error_type=ERROR_BOT_USER_NOT_FOUND,
            custom_message="Bot user not found in the system",
            error_id="AI_REGENERATE_STREAM_002"
        )
    
    from app.repositories.user_repository import UserRepository
    user_repo = UserRepository(db)
    bot_user_obj = user_repo.get_user_by_email("bot@midora.ai")
    if not bot_user_obj:
        raise_http_exception(
            error_type=ERROR_BOT_USER_NOT_FOUND,
            custom_message="Bot user not found in the system",
            error_id="AI_REGENERATE_STREAM_002"
        )
    
    try:
        message_original_uuid = uuid_service.decode_uuid(request.message_uuid)
    except ValueError:
        raise_http_exception(
            error_type=ERROR_INVALID_CONVERSATION_UUID,
            custom_message="Invalid message UUID format",
            error_id="AI_REGENERATE_STREAM_003"
        )
    
    message_result = message_service.get_message_for_regeneration(
        message_original_uuid, 
        current_user["id"]
    )
    
    if not message_result.get("success"):
        raise_http_exception(
            error_type=ERROR_MESSAGE_NOT_FOUND,
            custom_message=message_result.get("error_message", "Message not found or access denied"),
            error_id="AI_REGENERATE_STREAM_004"
        )
    
    parent_message_data = message_result["data"]["parent_message"]
    current_message_data = message_result["data"]["current_message"]
    conversation_service = ConversationService(db)
    conversation_result = conversation_service.get_conversation_by_message_uuid(current_message_data["uuid"])
    if not conversation_result:
        raise_http_exception(
            error_type=ERROR_INVALID_CONVERSATION_UUID,
            custom_message="Conversation not found",
            error_id="AI_REGENERATE_STREAM_005"
        )
    conversation_original_uuid = conversation_result.uuid
    conversation_uuid = uuid_service.encode_uuid(conversation_original_uuid)
    streaming_service = AIContentStreamingService(db)
    
    async def generate_regenerate_stream() -> AsyncGenerator[str, None]:
        """
        Generate streaming content for regeneration using AIContentStreamingService.
        """
        
        async for chunk in streaming_service.generate_stream(
            user_query=parent_message_data["content"],
            user_id=current_user["id"],
            conversation_uuid=conversation_uuid,
            conversation_original_uuid=conversation_original_uuid,
            user_message_uuid=parent_message_data["uuid"],
            user_message_data=parent_message_data,
            ai_model_uuid=request.ai_model_uuid
        ):
            yield chunk
    
    return StreamingResponse(
        generate_regenerate_stream(),
        media_type="text/plain",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Content-Type": "text/event-stream",
        }
    ) 