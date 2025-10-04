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
    ERROR_AI_MODEL_NOT_FOUND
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
        conversation_name = f"AI Chat - {request.query[:50]}..." if len(request.query) > 50 else f"AI Chat - {request.query}"
        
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
    
    ai_message_result = message_service.create_message(
        content=result.get("content", ""),
        sender_id=bot_user_obj.id,
        conversation_uuid=conversation_original_uuid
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
        input_message_id=user_message_result.get("data", {}).get("id"),
        output_message_id=ai_message_result.get("data", {}).get("id") if ai_message_result.get("success") else None,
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
    Generate AI content with streaming response
    
    This endpoint provides real-time streaming of AI-generated content in markdown format.
    The response is streamed as Server-Sent Events (SSE) for real-time display on the frontend.
    
    Args:
        request: Content generation request with query and optional conversation UUID
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        StreamingResponse: Real-time markdown content stream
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
            name=f"Chat - {request.query[:50]}...",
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
    
    # Check if conversation user has access to it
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
    
    async def generate_stream() -> AsyncGenerator[str, None]:
        """Generate streaming content"""
        try:
            # Send completion metadata
            from app.utils.response_handler import make_json_serializable
            
            # Send initial metadata
            metadata = {
                "type": "initial_metadata",
                "conversation_uuid": conversation_uuid,
                "message_id": user_message_result.get("data", {}).get("message", {}).get("id"),
                "message": make_json_serializable(user_message_result.get("data", {}))
            }
            yield f"data: {json.dumps(metadata)}\n\n"
            
            # Validate AI model UUID if provided
            if request.ai_model_uuid:
                try:
                    uuid_service.decode_uuid(request.ai_model_uuid)
                except ValueError:
                    error_data = {
                        "type": "error",
                        "error": "Invalid AI model UUID format"
                    }
                    yield f"data: {json.dumps(error_data)}\n\n"
                    return
            
            # Generate content with streaming
            result = await ai_routing_service.generate_content_stream(
                user_query=request.query,
                ai_model_uuid=request.ai_model_uuid
            )
            
            # Check for error responses (from create_error_response)
            if result.get("success") == False or result.get("error"):
                error_data = {
                    "type": "error",
                    "error": result.get("error_message") or result.get("error") or "Unknown error occurred"
                }
                yield f"data: {json.dumps(error_data)}\n\n"
                return
            
            if result.get("is_unethical"):
                unethical_data = {
                    "type": "unethical",
                    "message": "I cannot assist with unethical or harmful requests."
                }
                yield f"data: {json.dumps(unethical_data)}\n\n"
                return
            
            # Send model and provider selection announcements
            model_announcement = {
                "type": "model_selection",
                "selected_model": result.get("selected_model", "unknown"),
                "selected_provider": result.get("selected_provider", "unknown"),
                "query_category": result.get("query_category", "unknown")
            }
            yield f"data: {json.dumps(model_announcement)}\n\n"
            
            # Stream the content
            full_content = ""
            stream = result.get("stream")
            if stream:
                async for chunk in stream:
                    if chunk:
                        # Ensure chunk is a string
                        chunk_str = str(chunk) if not isinstance(chunk, str) else chunk
                        full_content += chunk_str
                        chunk_data = {
                            "type": "content",
                            "chunk": chunk_str
                        }
                        yield f"data: {json.dumps(chunk_data)}\n\n"
                        await asyncio.sleep(0.01)  # Small delay for smooth streaming

            bot_user_obj = user_repo.get_user_by_email("bot@midora.ai")
            # Save the complete AI message
            ai_message_result = message_service.create_message(
                content=full_content,
                sender_id=bot_user_obj.id,
                conversation_uuid=conversation_original_uuid
            )
            
            ai_message_data = ai_message_result.get("data", {})
            serialized_ai_message = make_json_serializable(ai_message_data) if ai_message_data else None
            
            completion_data = {
                "type": "completion",
                "model_used": result.get("model_used", "unknown"),
                "query_category": result.get("query_category", "unknown"),
                "selected_provider": result.get("selected_provider", "unknown"),
                "selected_model": result.get("selected_model", "unknown"),
                "ai_message_id": ai_message_result.get("data", {}).get("message", {}).get("id") if ai_message_result.get("success") else None,
                "message": serialized_ai_message
            }
            yield f"data: {json.dumps(completion_data)}\n\n"

            # Create query usage record
            query_usage_service = QueryUsageService(db)
            status = STATUS_SUCCESS
            if result.get("error"):
                status = STATUS_FAILURE
            elif result.get("is_unethical"):
                status = STATUS_DECLINED
            
            query_usage_result = query_usage_service.create_query_usage_record(
                user_id=current_user["id"],
                input_content=request.query,
                output_content=full_content,
                selected_model=result.get("selected_model", "unknown"),
                selected_provider=result.get("selected_provider", "unknown"),
                query_category=result.get("query_category", "unknown"),
                model_selection_type=0,  # Auto selection
                input_message_id=user_message_result.get("data", {}).get("message", {}).get("id"),
                output_message_id=ai_message_result.get("data", {}).get("message", {}).get("id") if ai_message_result.get("success") else None,
                status=status
            )
            
        except Exception as e:
            error_data = {
                "type": "error",
                "error": f"Streaming error: {str(e)}"
            }
            yield f"data: {json.dumps(error_data)}\n\n"
    
    return StreamingResponse(
        generate_stream(),
        media_type="text/plain",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Content-Type": "text/event-stream",
        }
    ) 