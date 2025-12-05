"""
AI Content Generation Routes
FastAPI routes for AI content generation with simplified routing
"""

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, AsyncGenerator, List
import json
import asyncio
import logging
import time
from asyncio import Queue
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
    ERROR_MESSAGE_NOT_FOUND,
    ERROR_EMPTY_QUERY_PROVIDED
)
from app.models.query_usage import STATUS_SUCCESS, STATUS_FAILURE, STATUS_DECLINED
from app.schemas.response import SuccessResponse
from app.utils.response_handler import raise_http_exception
from app.services.deepseek_service import DeepSeekService
from app.services.gemini_service import GeminiService
from app.services.local_llm_service import LocalLLMService
from app.services.embedding_background_service import EmbeddingBackgroundService
from app.constants.engaging_starting_messages import ENGAGING_STARTING_MESSAGES
import random

logger = logging.getLogger(__name__)
router = APIRouter()
security = HTTPBearer()
uuid_service = UUIDService()

def get_ai_routing_service(db: Session = Depends(get_db)) -> AIRoutingService:
    """Get AI routing service with database session"""
    return AIRoutingService(db)

class ContentGenerationRequest(BaseModel):
    """Request model for content generation"""
    query: str = Field(..., min_length=1, max_length=2000)
    conversation_uuid: Optional[str] = None
    stream: Optional[bool] = False
    ai_model_uuid: Optional[str] = None
    file_uuids: Optional[List[str]] = None
    project_uuid: Optional[str] = None

class RegenerateRequest(BaseModel):
    """Request model for message regeneration"""
    message_uuid: str
    ai_model_uuid: Optional[str] = None
    project_uuid: Optional[str] = None

class LocalLLMRequest(BaseModel):
    """Request model for local LLM query"""
    query: str
    provider: Optional[str] = None

@router.post("/local-llm-stream")
async def local_llm_stream(
    request: LocalLLMRequest,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Generate streaming AI response using local LLM service
    
    This endpoint uses the local LLM service to generate streaming responses for user queries.
    Supports multiple providers: deepseek, openai, gemini, claude.
    Default provider is deepseek with DeepSeek-Reasoner model.
    
    Args:
        request: Local LLM request with query and optional provider
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        StreamingResponse: Real-time content stream with timing information
    """
    auth_service = AuthService(db)
    current_user = auth_service.get_current_user(credentials.credentials)
    
    if not current_user:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="LOCAL_LLM_STREAM_001"
        )
    
    if not request.query or not request.query.strip():
        raise_http_exception(
            error_type=ERROR_EMPTY_QUERY_PROVIDED,
            custom_message="Query cannot be empty",
            error_id="LOCAL_LLM_STREAM_002"
        )
    
    local_llm_service = LocalLLMService(db)
    
    api_start_time = time.time()
    first_chunk_time = None
    last_chunk_time = None
    
    try:
        result = await local_llm_service.generate_stream_response(
            query=request.query,
            provider=request.provider
        )
        
        if result.get("error"):
            raise_http_exception(
                error_type=ERROR_CONTENT_GENERATION_FAILED,
                custom_message=result.get("error", "Failed to generate content"),
                error_id="LOCAL_LLM_STREAM_003"
            )
        
        stream = result.get("stream")
        if not stream:
            raise_http_exception(
                error_type=ERROR_CONTENT_GENERATION_FAILED,
                custom_message="Failed to generate stream",
                error_id="LOCAL_LLM_STREAM_004"
            )
        
        async def generate_local_stream() -> AsyncGenerator[str, None]:
            """
            Generate streaming content from local LLM service with timing tracking
            """
            nonlocal first_chunk_time, last_chunk_time
            try:
                chunk_count = 0
                async for chunk in stream:
                    if chunk:
                        current_time = time.time()
                        
                        if first_chunk_time is None:
                            first_chunk_time = current_time
                        
                        last_chunk_time = current_time
                        chunk_count += 1
                        
                        chunk_data = {
                            "type": "content",
                            "chunk": chunk
                        }
                        yield f"data: {json.dumps(chunk_data)}\n\n"
                
                completion_data = {
                    "type": "completion",
                    "model_used": result.get("model_used"),
                    "provider": result.get("provider"),
                    "timing": {
                        "first_stream_response_time": round((first_chunk_time - api_start_time) * 1000, 2) if first_chunk_time else None,
                        "last_stream_response_time": round((last_chunk_time - api_start_time) * 1000, 2) if last_chunk_time else None,
                        "total_chunks": chunk_count
                    }
                }
                yield f"data: {json.dumps(completion_data)}\n\n"
            except Exception as e:
                logger.error(f"Error in local LLM stream: {str(e)}")
                error_data = {
                    "type": "error",
                    "error": str(e),
                    "timing": {
                        "first_stream_response_time": round((first_chunk_time - api_start_time) * 1000, 2) if first_chunk_time else None,
                        "last_stream_response_time": round((last_chunk_time - api_start_time) * 1000, 2) if last_chunk_time else None
                    }
                }
                yield f"data: {json.dumps(error_data)}\n\n"
        
        return StreamingResponse(
            generate_local_stream(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Content-Type": "text/event-stream",
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"Error generating local LLM content: {str(e)}")
        raise_http_exception(
            error_type=ERROR_CONTENT_GENERATION_FAILED,
            custom_message=f"Failed to generate content: {str(e)}",
            error_id="LOCAL_LLM_STREAM_005"
        )

@router.post("/generate-stream")
async def generate_content_stream(
    request: ContentGenerationRequest,
    background_tasks: BackgroundTasks,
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
    project_original_uuid = None
    
    # Decode project UUID if provided
    if request.project_uuid:
        try:
            project_original_uuid = uuid_service.decode_uuid(request.project_uuid)
        except ValueError:
            raise_http_exception(
                error_type=ERROR_INVALID_CONVERSATION_UUID,
                custom_message="Invalid project UUID format",
                error_id="AI_GEN_STREAM_005"
            )
            
    if not conversation_uuid:
        conversation_result = conversation_service.create_conversation(
            name=f"{request.query[:50]}...",
            created_by=current_user["id"],
            user_ids=[bot_user_obj.id]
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
    
    # Link conversation to project if project_uuid is provided
    if project_original_uuid:
        from app.services.project_service import ProjectService
        project_service = ProjectService(db)
        link_result = project_service.link_conversation_to_project(
            project_uuid=project_original_uuid,
            conversation_id=conversation.id,
            user_id=current_user["id"]
        )
        if not link_result.get("success"):
            logger.warning(f"Failed to link conversation to project: {link_result.get('error_message', 'Unknown error')}")
            # Don't fail the request if linking fails, just log a warning
    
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
    # Get recent messages for local model
    recent_messages_result = message_service.get_messages_by_conversation_uuid(conversation_original_uuid, limit=10)
    all_recent_messages = recent_messages_result.get("data", []) if recent_messages_result.get("success") else []
    
    current_user_message_uuid = user_message_result.get("data", {}).get("uuid")
    recent_messages = [
        msg for msg in all_recent_messages 
        if msg.get("uuid") != current_user_message_uuid
    ][:8]
    
    is_auto_mode = request.ai_model_uuid is None
    
    user_message_data = user_message_result.get("data", {})
    user_message_uuid = user_message_data.get("uuid")
    
    if user_message_uuid is not None:
        background_tasks.add_task(
            EmbeddingBackgroundService.create_user_message_embedding,
            message_uuid=user_message_uuid,
            conversation_uuid=conversation_original_uuid,
            content=request.query,
            metadata={
                "model_selection_type": 1 if request.ai_model_uuid else 2,
                "query_category": "pending_categorization"
            }
        )
    
    # Handle file attachments if provided
    file_contents = []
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
            
            # Read file contents for local model
            try:
                file_read_service = FileReadService(db)
                decoded_file_uuids = []
                for file_uuid in request.file_uuids:
                    try:
                        decoded_file_uuid = uuid_service.decode_uuid(file_uuid)
                        decoded_file_uuids.append(file_uuid)
                    except ValueError:
                        logger.warning(f"Invalid file UUID format for reading: {file_uuid}")
                        
                files_result = await file_read_service.read_multiple_files_content(decoded_file_uuids)
                if files_result.get("success"):
                    file_contents = files_result.get("data", {}).get("files", [])
            except Exception as e:
                logger.error(f"Failed to read file contents for local model: {str(e)}")
            
        except Exception as e:
            logger.error(f"Failed to handle file attachments: {str(e)}")
            # Don't fail the request if file handling fails
    
    user_message_data = user_message_result.get("data", {})
    
    async def generate_stream() -> AsyncGenerator[str, None]:
        """
        Generate streaming content with immediate engaging message.
        Yields engaging message word-by-word immediately, then actual AI content.
        Runs local LLM streaming in parallel and stops it when AI producer starts streaming content.
        """
        from app.utils.response_handler import make_json_serializable
        from app.schemas.message import MessageResponse
        
        def get_stream_message(message_data: Dict[str, Any]) -> str:
            return make_json_serializable(MessageResponse(**message_data).model_dump())
        
        metadata = {
            "type": "initial_metadata",
            "conversation_uuid": conversation_uuid,
            "message": get_stream_message(user_message_data)
        }
        yield f"data: {json.dumps(metadata)}\n\n"
        
        status_msg_service = AIStatusMessageService()
        analyzing_msg = status_msg_service.create_analyzing_stream_message(conversation_uuid)
        yield f"data: {json.dumps(analyzing_msg)}\n\n"
        
        # Initialize queues and flags
        ai_queue = Queue()
        local_llm_queue = Queue()
        ai_done = False
        local_llm_done = False
        initial_metadata_sent = False
        stop_local_llm = asyncio.Event()
        ai_content_started = asyncio.Event()
        
        async def local_llm_producer():
            """
            Local LLM streaming producer that runs in parallel.
            Stops when stop_local_llm event is set.
            """
            nonlocal local_llm_done
            if not is_auto_mode:
                local_llm_done = True
                await local_llm_queue.put(("local_llm", None))
                return
            
            try:
                from app.constants.prompts import build_local_llm_prompt
                from app.services.local_llm_service import LocalLLMService
                
                last_5_messages = recent_messages[-5:] if len(recent_messages) > 5 else recent_messages
                bot_user_obj = user_repo.get_user_by_email("bot@midora.ai")
                bot_user_id = bot_user_obj.id if bot_user_obj else None
                
                messages_text = []
                for msg in last_5_messages:
                    sender_id = msg.get("sender_id")
                    if bot_user_id is not None:
                        sender_type = "Assistant" if sender_id == bot_user_id else "User"
                    else:
                        sender_type = "Assistant" if sender_id == 1 else "User"
                    content = msg.get("content", "")
                    if content and content.strip():
                        messages_text.append(f"{sender_type}: {content}")
                
                chat_context = ""
                if messages_text:
                    chat_context = "\n".join(messages_text)
                
                local_llm_prompt = build_local_llm_prompt(
                    user_query=request.query,
                    recent_messages_context=chat_context
                )
                
                local_llm_service = LocalLLMService(db)
                local_llm_result = await local_llm_service.generate_stream_response(
                    query=local_llm_prompt,
                    provider="openai"
                )
                
                if local_llm_result.get("error"):
                    logger.warning(f"Local LLM service error: {local_llm_result.get('error')}")
                    local_llm_done = True
                    await local_llm_queue.put(("local_llm", None))
                    return
                
                stream = local_llm_result.get("stream")
                if stream:
                    try:
                        async for chunk in stream:
                            # Check if we should stop
                            if stop_local_llm.is_set():
                                logger.info("Stopping local LLM streaming as AI content has started")
                                break
                            
                            if chunk:
                                streaming_service.local_llm_response_content += chunk
                                chunk_data = {
                                    "type": "initial_content",
                                    "chunk": chunk
                                }
                                await local_llm_queue.put(("local_llm", f"data: {json.dumps(chunk_data)}\n\n"))
                                await asyncio.sleep(0.01)
                    except asyncio.CancelledError:
                        logger.info("Local LLM streaming was cancelled")
                    except Exception as e:
                        logger.error(f"Error in local LLM streaming: {str(e)}")
                
                local_llm_done = True
                await local_llm_queue.put(("local_llm", None))
            except Exception as e:
                logger.error(f"Local LLM producer error: {str(e)}")
                local_llm_done = True
                await local_llm_queue.put(("local_llm", None))
        
        async def ai_producer():
            """
            AI producer that streams content from the main AI service.
            Signals when content starts to stop local LLM streaming.
            """
            nonlocal ai_done, initial_metadata_sent
            try:
                decoded_file_uuids = []
                if request.file_uuids:
                    for file_uuid in request.file_uuids:
                        try:
                            decoded_file_uuid = uuid_service.decode_uuid(file_uuid)
                            decoded_file_uuids.append(decoded_file_uuid)
                        except ValueError:
                            logger.warning(f"Invalid file UUID format for AI producer: {file_uuid}")
                            
                async for chunk in streaming_service.generate_stream(
                    user_query=request.query,
                    user_id=current_user["id"],
                    conversation_uuid=conversation_uuid,
                    conversation_original_uuid=conversation_original_uuid,
                    user_message_uuid=user_message_data.get("uuid"),
                    user_message_data=user_message_data,
                    ai_model_uuid=request.ai_model_uuid,
                    file_uuids=decoded_file_uuids,
                    project_uuid=project_original_uuid,
                    background_tasks=background_tasks
                ):
                    chunk_str = chunk.strip()
                    if chunk_str.startswith("data: "):
                        chunk_data_str = chunk_str[6:]
                        try:
                            chunk_data = json.loads(chunk_data_str)
                            chunk_type = chunk_data.get("type")
                            
                            if chunk_type == "initial_metadata":
                                if not initial_metadata_sent:
                                    initial_metadata_sent = True
                                    continue
                            elif chunk_type == "content":
                                # Signal that AI content has started
                                if not ai_content_started.is_set():
                                    ai_content_started.set()
                                    stop_local_llm.set()
                        except json.JSONDecodeError:
                            pass
                    await ai_queue.put(("ai", chunk))
                ai_done = True
                await ai_queue.put(("ai", None))
            except Exception as e:
                logger.error(f"AI producer error: {str(e)}")
                ai_done = True
                await ai_queue.put(("ai", None))
        
        # Start producers - only start local LLM in auto mode
        local_llm_task = None
        if is_auto_mode:
            local_llm_task = asyncio.create_task(local_llm_producer())
        else:
            # In manual mode, mark local LLM as done immediately
            local_llm_done = True
        
        ai_task = asyncio.create_task(ai_producer())
        
        try:
            # Process both queues, prioritizing AI content
            while not (ai_done and local_llm_done):
                # Check for AI content first (higher priority)
                try:
                    source, chunk = await asyncio.wait_for(ai_queue.get(), timeout=0.01)
                    if chunk is None:
                        ai_done = True
                        continue
                    
                    # If AI content starts, stop local LLM (only if in auto mode)
                    if is_auto_mode and not ai_content_started.is_set():
                        chunk_str = chunk.strip()
                        if chunk_str.startswith("data: "):
                            chunk_data_str = chunk_str[6:]
                            try:
                                chunk_data = json.loads(chunk_data_str)
                                if chunk_data.get("type") == "content":
                                    ai_content_started.set()
                                    stop_local_llm.set()
                            except json.JSONDecodeError:
                                pass
                    
                    yield chunk
                    continue
                except asyncio.TimeoutError:
                    pass
                
                # Check for local LLM content (only if in auto mode, AI content hasn't started, and local LLM not done)
                if is_auto_mode and not ai_content_started.is_set() and not local_llm_done:
                    try:
                        source, chunk = await asyncio.wait_for(local_llm_queue.get(), timeout=0.01)
                        if chunk is None:
                            local_llm_done = True
                            continue
                        yield chunk
                    except asyncio.TimeoutError:
                        pass
                
                # Small sleep to prevent busy waiting
                await asyncio.sleep(0.001)
            
            # Flush remaining items from both queues
            while not ai_queue.empty():
                source, chunk = await ai_queue.get()
                if chunk is not None:
                    yield chunk
            
            # Cancel local LLM task if still running (only in auto mode)
            if is_auto_mode and local_llm_task and not local_llm_task.done():
                local_llm_task.cancel()
                try:
                    await local_llm_task
                except asyncio.CancelledError:
                    pass
                    
        except Exception as e:
            logger.error(f"Error in stream: {str(e)}")
            # Cancel local LLM task on error (only in auto mode)
            if is_auto_mode and local_llm_task and not local_llm_task.done():
                local_llm_task.cancel()
                try:
                    await local_llm_task
                except asyncio.CancelledError:
                    pass
            
            # Flush remaining items
            while not ai_queue.empty():
                source, chunk = await ai_queue.get()
                if chunk is not None:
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
    background_tasks: BackgroundTasks,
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
    
    # Get conversation object for linking
    from app.repositories.conversation_repository import ConversationRepository
    conv_repo = ConversationRepository(db)
    conversation = conv_repo.get_conversation_by_uuid(conversation_original_uuid)
    
    # Decode project UUID if provided
    project_original_uuid = None
    if request.project_uuid:
        try:
            project_original_uuid = uuid_service.decode_uuid(request.project_uuid)
        except ValueError:
            raise_http_exception(
                error_type=ERROR_INVALID_CONVERSATION_UUID,
                custom_message="Invalid project UUID format",
                error_id="AI_REGENERATE_STREAM_006"
            )
    
    # Link conversation to project if project_uuid is provided
    if project_original_uuid and conversation:
        from app.services.project_service import ProjectService
        project_service = ProjectService(db)
        link_result = project_service.link_conversation_to_project(
            project_uuid=project_original_uuid,
            conversation_id=conversation.id,
            user_id=current_user["id"]
        )
        if not link_result.get("success"):
            logger.warning(f"Failed to link conversation to project: {link_result.get('error_message', 'Unknown error')}")
            # Don't fail the request if linking fails, just log a warning
    
    # Get file attachments from the parent message
    file_uuids = []
    file_contents = []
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
                    
                    # Read file contents for local model
                    try:
                        file_read_service = FileReadService(db)
                        decoded_file_uuids = []
                        for file_uuid in file_uuids:
                            try:
                                decoded_file_uuid = uuid_service.decode_uuid(file_uuid)
                                decoded_file_uuids.append(decoded_file_uuid)
                            except ValueError:
                                logger.warning(f"Invalid file UUID format for reading: {file_uuid}")
                                
                        files_result_read = await file_read_service.read_multiple_files_content(decoded_file_uuids)
                        if files_result_read.get("success"):
                            file_contents = files_result_read.get("data", {}).get("files", [])
                    except Exception as e:
                        logger.error(f"Failed to read file contents for local model: {str(e)}")
    except Exception as e:
        logger.error(f"Failed to get file attachments for regeneration: {str(e)}")
        # Don't fail the request if file handling fails
    
    # Get recent messages for local model
    message_service_for_recent = MessageService(db)
    recent_messages_result = message_service_for_recent.get_messages_by_conversation_uuid(conversation_original_uuid, limit=10)
    all_recent_messages = recent_messages_result.get("data", []) if recent_messages_result.get("success") else []
    
    parent_message_uuid = parent_message_data.get("uuid")
    recent_messages = [
        msg for msg in all_recent_messages 
        if msg.get("uuid") != parent_message_uuid
    ][:8]
    
    streaming_service = AIContentStreamingService(db)
    
    is_auto_mode = request.ai_model_uuid is None
    
    async def generate_regenerate_stream() -> AsyncGenerator[str, None]:
        """
        Generate streaming content for regeneration with immediate engaging message.
        Yields engaging message word-by-word immediately, then actual AI content.
        Runs local LLM streaming in parallel and stops it when AI producer starts streaming content.
        """
        from app.utils.response_handler import make_json_serializable
        from app.schemas.message import MessageResponse
        
        def get_stream_message(message_data: Dict[str, Any]) -> str:
            return make_json_serializable(MessageResponse(**message_data).model_dump())
        
        metadata = {
            "type": "initial_metadata",
            "conversation_uuid": conversation_uuid,
            "message": get_stream_message(parent_message_data)
        }
        yield f"data: {json.dumps(metadata)}\n\n"
        
        # Initialize queues and flags
        ai_queue = Queue()
        local_llm_queue = Queue()
        ai_done = False
        local_llm_done = False
        initial_metadata_sent = False
        stop_local_llm = asyncio.Event()
        ai_content_started = asyncio.Event()
        
        async def local_llm_producer():
            """
            Local LLM streaming producer that runs in parallel.
            Stops when stop_local_llm event is set.
            """
            nonlocal local_llm_done
            if not is_auto_mode:
                local_llm_done = True
                await local_llm_queue.put(("local_llm", None))
                return
            
            try:
                from app.constants.prompts import build_local_llm_prompt
                from app.services.local_llm_service import LocalLLMService
                
                last_5_messages = recent_messages[-5:] if len(recent_messages) > 5 else recent_messages
                bot_user_obj = user_repo.get_user_by_email("bot@midora.ai")
                bot_user_id = bot_user_obj.id if bot_user_obj else None
                
                messages_text = []
                for msg in last_5_messages:
                    sender_id = msg.get("sender_id")
                    if bot_user_id is not None:
                        sender_type = "Assistant" if sender_id == bot_user_id else "User"
                    else:
                        sender_type = "Assistant" if sender_id == 1 else "User"
                    content = msg.get("content", "")
                    if content and content.strip():
                        messages_text.append(f"{sender_type}: {content}")
                
                chat_context = ""
                if messages_text:
                    chat_context = "\n".join(messages_text)
                
                local_llm_prompt = build_local_llm_prompt(
                    user_query=parent_message_data["content"],
                    recent_messages_context=chat_context
                )
                
                local_llm_service = LocalLLMService(db)
                local_llm_result = await local_llm_service.generate_stream_response(
                    query=local_llm_prompt,
                    provider="openai"
                )
                
                if local_llm_result.get("error"):
                    logger.warning(f"Local LLM service error: {local_llm_result.get('error')}")
                    local_llm_done = True
                    await local_llm_queue.put(("local_llm", None))
                    return
                
                stream = local_llm_result.get("stream")
                if stream:
                    try:
                        async for chunk in stream:
                            # Check if we should stop
                            if stop_local_llm.is_set():
                                logger.info("Stopping local LLM streaming as AI content has started")
                                break
                            
                            if chunk:
                                streaming_service.local_llm_response_content += chunk
                                chunk_data = {
                                    "type": "initial_content",
                                    "chunk": chunk
                                }
                                await local_llm_queue.put(("local_llm", f"data: {json.dumps(chunk_data)}\n\n"))
                                await asyncio.sleep(0.01)
                    except asyncio.CancelledError:
                        logger.info("Local LLM streaming was cancelled")
                    except Exception as e:
                        logger.error(f"Error in local LLM streaming: {str(e)}")
                
                local_llm_done = True
                await local_llm_queue.put(("local_llm", None))
            except Exception as e:
                logger.error(f"Local LLM producer error: {str(e)}")
                local_llm_done = True
                await local_llm_queue.put(("local_llm", None))
        
        async def ai_producer():
            """
            AI producer that streams content from the main AI service.
            Signals when content starts to stop local LLM streaming.
            """
            nonlocal ai_done, initial_metadata_sent
            try:
                async for chunk in streaming_service.generate_stream(
                    user_query=parent_message_data["content"],
                    user_id=current_user["id"],
                    conversation_uuid=conversation_uuid,
                    conversation_original_uuid=conversation_original_uuid,
                    user_message_uuid=parent_message_data["uuid"],
                    user_message_data=parent_message_data,
                    ai_model_uuid=request.ai_model_uuid,
                    file_uuids=file_uuids,
                    project_uuid=project_original_uuid,
                    skip_file_embedding=True,
                    background_tasks=background_tasks
                ):
                    chunk_str = chunk.strip()
                    if chunk_str.startswith("data: "):
                        chunk_data_str = chunk_str[6:]
                        try:
                            chunk_data = json.loads(chunk_data_str)
                            chunk_type = chunk_data.get("type")
                            
                            if chunk_type == "initial_metadata":
                                if not initial_metadata_sent:
                                    initial_metadata_sent = True
                                    continue
                            elif chunk_type == "content":
                                # Signal that AI content has started
                                if not ai_content_started.is_set():
                                    ai_content_started.set()
                                    stop_local_llm.set()
                        except json.JSONDecodeError:
                            pass
                    await ai_queue.put(("ai", chunk))
                ai_done = True
                await ai_queue.put(("ai", None))
            except Exception as e:
                logger.error(f"AI producer error: {str(e)}")
                ai_done = True
                await ai_queue.put(("ai", None))
        
        # Start producers - only start local LLM in auto mode
        local_llm_task = None
        if is_auto_mode:
            local_llm_task = asyncio.create_task(local_llm_producer())
        else:
            # In manual mode, mark local LLM as done immediately
            local_llm_done = True
        
        ai_task = asyncio.create_task(ai_producer())
        
        try:
            # Process both queues, prioritizing AI content
            while not (ai_done and local_llm_done):
                # Check for AI content first (higher priority)
                try:
                    source, chunk = await asyncio.wait_for(ai_queue.get(), timeout=0.01)
                    if chunk is None:
                        ai_done = True
                        continue
                    
                    # If AI content starts, stop local LLM (only if in auto mode)
                    if is_auto_mode and not ai_content_started.is_set():
                        chunk_str = chunk.strip()
                        if chunk_str.startswith("data: "):
                            chunk_data_str = chunk_str[6:]
                            try:
                                chunk_data = json.loads(chunk_data_str)
                                if chunk_data.get("type") == "content":
                                    ai_content_started.set()
                                    stop_local_llm.set()
                            except json.JSONDecodeError:
                                pass
                    
                    yield chunk
                    continue
                except asyncio.TimeoutError:
                    pass
                
                # Check for local LLM content (only if in auto mode, AI content hasn't started, and local LLM not done)
                if is_auto_mode and not ai_content_started.is_set() and not local_llm_done:
                    try:
                        source, chunk = await asyncio.wait_for(local_llm_queue.get(), timeout=0.01)
                        if chunk is None:
                            local_llm_done = True
                            continue
                        yield chunk
                    except asyncio.TimeoutError:
                        pass
                
                # Small sleep to prevent busy waiting
                await asyncio.sleep(0.001)
            
            # Flush remaining items from both queues
            while not ai_queue.empty():
                source, chunk = await ai_queue.get()
                if chunk is not None:
                    yield chunk
            
            # Cancel local LLM task if still running (only in auto mode)
            if is_auto_mode and local_llm_task and not local_llm_task.done():
                local_llm_task.cancel()
                try:
                    await local_llm_task
                except asyncio.CancelledError:
                    pass
                    
        except Exception as e:
            logger.error(f"Error in regenerate stream: {str(e)}")
            # Cancel local LLM task on error (only in auto mode)
            if is_auto_mode and local_llm_task and not local_llm_task.done():
                local_llm_task.cancel()
                try:
                    await local_llm_task
                except asyncio.CancelledError:
                    pass
            
            # Flush remaining items
            while not ai_queue.empty():
                source, chunk = await ai_queue.get()
                if chunk is not None:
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