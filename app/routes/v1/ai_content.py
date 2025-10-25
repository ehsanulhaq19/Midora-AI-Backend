"""
AI Content Generation Routes
FastAPI routes for AI content generation with simplified routing
"""

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional, Dict, Any, AsyncGenerator, List
import json
import asyncio
import logging
from app.services.ai_routing_service import AIRoutingService
from app.services.auth_service import AuthService
from app.services.conversation_service import ConversationService
from app.services.message_service import MessageService
from app.services.bot_user_service import BotUserService
from app.services.uuid_service import UUIDService
from app.services.query_usage_service import QueryUsageService
from app.services.ai_status_message_service import AIStatusMessageService
from app.services.ai_content_streaming_service import AIContentStreamingService
from app.services.conversation_embedding_service import ConversationEmbeddingService
from app.services.file_read.file_read_service import FileReadService
from app.repositories.message_file_repository import MessageFileRepository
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

logger = logging.getLogger(__name__)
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
    file_uuids: Optional[List[str]] = None

class RegenerateRequest(BaseModel):
    """Request model for message regeneration"""
    message_uuid: str
    ai_model_uuid: Optional[str] = None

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
    
    # Create embedding for user message
    try:
        conversation_embedding_service = ConversationEmbeddingService(db)
        user_message_data = user_message_result.get("data", {})
        user_message_uuid = user_message_data.get("uuid")
        # Only create embedding if we have a valid message UUID
        if user_message_uuid is not None:
            # Create user message embedding
            user_embedding = await conversation_embedding_service.create_message_embedding(
                message_uuid=user_message_uuid,
                conversation_uuid=conversation_original_uuid,
                content=request.query,
                content_type="user_message",
                metadata={
                    "model_selection_type": 1 if request.ai_model_uuid else 2,  # 1=manual, 2=auto
                    "query_category": "pending_categorization"
                }
            )
        else:
            logger.warning(f"Failed to create user message embedding - user_message_uuid is None")
            user_embedding = None
        
        if not user_embedding:
            # Log warning but don't fail the request
            logger.warning(f"Failed to create user message embedding for message {user_message_uuid}")
            
    except Exception as e:
        # Log error but don't fail the request
        logger.error(f"Failed to create user message embedding: {str(e)}")
    
    # Handle file attachments if provided
    if request.file_uuids:
        try:
            message_file_repo = MessageFileRepository(db)
            from app.repositories.file_repository import FileRepository
            file_repo = FileRepository(db)
            
            # Decode file UUIDs and fetch related files
            file_ids = []
            for file_uuid in request.file_uuids:
                try:
                    decoded_file_uuid = uuid_service.decode_uuid(file_uuid)
                    file_result = file_repo.get_file_by_uuid(decoded_file_uuid)
                    if file_result.get("success"):
                        file_ids.append(file_result.get("data", {}).get("id"))
                    else:
                        logger.warning(f"File not found for UUID: {file_uuid}")
                except ValueError:
                    logger.warning(f"Invalid file UUID format: {file_uuid}")
            
            # Link files with message
            user_message_id = user_message_result.get("data", {}).get("id")
            if user_message_id and file_ids:
                message_file_repo.create_multiple_message_files(user_message_id, file_ids)
                user_message_result = message_service.get_message_by_uuid(user_message_uuid)
            
        except Exception as e:
            logger.error(f"Failed to handle file attachments: {str(e)}")
            # Don't fail the request if file handling fails
    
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
            ai_model_uuid=request.ai_model_uuid,
            file_uuids=request.file_uuids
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
    
    # Get file attachments from the parent message
    file_uuids = []
    try:
        message_file_repo = MessageFileRepository(db)
        parent_message_id = parent_message_data.get("id")
        if parent_message_id:
            files_result = message_file_repo.get_files_for_message(parent_message_id)
            if files_result.get("success"):
                files = files_result.get("data", [])
                if files:
                    # Extract file UUIDs from the files
                    file_uuids = [file_data.get("encoded_uuid") for file_data in files if file_data.get("encoded_uuid")]
    except Exception as e:
        logger.error(f"Failed to get file attachments for regeneration: {str(e)}")
        # Don't fail the request if file handling fails
    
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
            ai_model_uuid=request.ai_model_uuid,
            file_uuids=file_uuids,
            skip_file_embedding=True  # Skip file embedding for regeneration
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