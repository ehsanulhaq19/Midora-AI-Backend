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
    query: str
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

class LocalModelRequest(BaseModel):
    """Request model for local model content generation"""
    query: str
    max_tokens: Optional[int] = None
    temperature: Optional[float] = 0.7
    stream: Optional[bool] = True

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
    
    # Get recent messages for local model
    recent_messages_result = message_service.get_messages_by_conversation_uuid(conversation_original_uuid, limit=10)
    all_recent_messages = recent_messages_result.get("data", []) if recent_messages_result.get("success") else []
    
    current_user_message_uuid = user_message_result.get("data", {}).get("uuid")
    recent_messages = [
        msg for msg in all_recent_messages 
        if msg.get("uuid") != current_user_message_uuid
    ][:8]
    
    streaming_service = AIContentStreamingService(db)
    user_message_data = user_message_result.get("data", {})
    
    async def generate_stream() -> AsyncGenerator[str, None]:
        """
        Generate streaming content with immediate engaging message and local model starting right away.
        Yields engaging message word-by-word immediately, then local model, then actual AI content.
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
        
        # Immediately yield engaging message word-by-word
        engaging_message_template = random.choice(ENGAGING_STARTING_MESSAGES)
        engaging_message = engaging_message_template.format(query=request.query)
        
        # Yield engaging message word by word
        words = engaging_message.split()
        for word in words:
            if word:
                chunk_data = {
                    "type": "initial_content",
                    "chunk": word + " "
                }
                yield f"data: {json.dumps(chunk_data)}\n\n"
                await asyncio.sleep(0.1)  # Small delay between words for readability
        
        status_msg_service = AIStatusMessageService()
        analyzing_msg = status_msg_service.create_analyzing_stream_message(conversation_uuid)
        yield f"data: {json.dumps(analyzing_msg)}\n\n"
        
        # Initialize queues and start local model immediately
        local_queue = Queue()
        ai_queue = Queue()
        actual_ai_started = False
        local_model_done = False
        ai_done = False
        initial_metadata_sent = False
        
        # Start local model immediately - no delay
        async def local_model_producer():
            nonlocal local_model_done
            try:
                # Create simple engaging prompt without context
                engaging_prompt = f"User asks: {request.query}\n\nProvide a helpful, engaging, and conversational response to the user's question. Be concise and friendly."
                
                gemini_service = GeminiService(db)
                result = await gemini_service.generate_local_gemini_model_stream(
                    user_query=engaging_prompt,
                    max_tokens=500,
                    temperature=0.7
                )
                
                if result.get("error"):
                    logger.warning(f"Local model stream error: {result.get('error')}")
                    local_model_done = True
                    await local_queue.put(("local", None))
                    return
                
                stream = result.get("stream")
                if stream:
                    async for chunk in stream:
                        if chunk and not actual_ai_started:
                            chunk_str = str(chunk) if not isinstance(chunk, str) else chunk
                            initial_content_data = {
                                "type": "initial_content",
                                "chunk": chunk_str
                            }
                            await local_queue.put(("local", f"data: {json.dumps(initial_content_data)}\n\n"))
                
                local_model_done = True
                await local_queue.put(("local", None))
            except Exception as e:
                logger.warning(f"Local model producer error: {str(e)}")
                local_model_done = True
                await local_queue.put(("local", None))
        
        async def ai_producer():
            nonlocal actual_ai_started, ai_done, initial_metadata_sent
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
                    project_uuid=project_original_uuid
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
                            elif chunk_type == "content" and not actual_ai_started:
                                actual_ai_started = True
                        except json.JSONDecodeError:
                            pass
                    await ai_queue.put(("ai", chunk))
                ai_done = True
                await ai_queue.put(("ai", None))
            except Exception as e:
                logger.error(f"AI producer error: {str(e)}")
                ai_done = True
                await ai_queue.put(("ai", None))
        
        # Start local model producer immediately for fastest response (no context, just user query)
        local_task = asyncio.create_task(local_model_producer())
        # Start AI producer in parallel (with full context)
        ai_task = asyncio.create_task(ai_producer())
        
        try:
            while not (local_model_done and ai_done):
                if actual_ai_started:
                    try:
                        source, chunk = await asyncio.wait_for(ai_queue.get(), timeout=0.1)
                        if chunk is None:
                            ai_done = True
                            continue
                        yield chunk
                    except asyncio.TimeoutError:
                        if ai_done:
                            break
                        continue
                else:
                    local_chunk_available = not local_queue.empty()
                    ai_chunk_available = not ai_queue.empty()
                    
                    if local_chunk_available:
                        source, chunk = await local_queue.get()
                        if chunk is None:
                            local_model_done = True
                            if not actual_ai_started:
                                status_msg_service = AIStatusMessageService()
                                meta_msg = status_msg_service.create_stream_message(
                                    status_msg_service.get_analyzing_message(),
                                    conversation_uuid
                                )
                                yield f"data: {json.dumps(meta_msg)}\n\n"
                            continue
                        yield chunk
                    elif ai_chunk_available:
                        source, chunk = await ai_queue.get()
                        if chunk is None:
                            ai_done = True
                            continue
                        yield chunk
                    else:
                        await asyncio.sleep(0.01)
            
            while not ai_queue.empty():
                source, chunk = await ai_queue.get()
                if chunk is not None:
                    yield chunk
                    
        except Exception as e:
            logger.error(f"Error in stream merger: {str(e)}")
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
    
    async def generate_regenerate_stream() -> AsyncGenerator[str, None]:
        """
        Generate streaming content for regeneration with immediate engaging message and local model.
        Yields engaging message word-by-word immediately, then local model, then actual AI content.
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
        
        # Immediately yield engaging message word-by-word
        engaging_message_template = random.choice(ENGAGING_STARTING_MESSAGES)
        parent_query = parent_message_data.get("content", "")
        engaging_message = engaging_message_template.format(query=parent_query)
        
        # Yield engaging message word by word
        words = engaging_message.split()
        for word in words:
            if word:
                chunk_data = {
                    "type": "initial_content",
                    "chunk": word + " "
                }
                yield f"data: {json.dumps(chunk_data)}\n\n"
                await asyncio.sleep(0.1)  # Small delay between words for readability
        
        status_msg_service = AIStatusMessageService()
        analyzing_msg = status_msg_service.create_analyzing_stream_message(conversation_uuid)
        yield f"data: {json.dumps(analyzing_msg)}\n\n"
        
        # Initialize queues and start local model immediately
        local_queue = Queue()
        ai_queue = Queue()
        actual_ai_started = False
        local_model_done = False
        ai_done = False
        initial_metadata_sent = False
        
        async def local_model_producer():
            nonlocal local_model_done
            try:
                # Create simple engaging prompt without context
                engaging_prompt = f"User asks: {parent_message_data['content']}\n\nProvide a helpful, engaging, and conversational response to the user's question. Be concise and friendly."
                
                gemini_service = GeminiService(db)
                result = await gemini_service.generate_local_gemini_model_stream(
                    user_query=engaging_prompt,
                    max_tokens=500,
                    temperature=0.7
                )
                
                if result.get("error"):
                    logger.warning(f"Local model stream error: {result.get('error')}")
                    local_model_done = True
                    await local_queue.put(("local", None))
                    return
                
                stream = result.get("stream")
                if stream:
                    async for chunk in stream:
                        if chunk and not actual_ai_started:
                            chunk_str = str(chunk) if not isinstance(chunk, str) else chunk
                            initial_content_data = {
                                "type": "initial_content",
                                "chunk": chunk_str
                            }
                            await local_queue.put(("local", f"data: {json.dumps(initial_content_data)}\n\n"))
                
                local_model_done = True
                await local_queue.put(("local", None))
            except Exception as e:
                logger.warning(f"Local model producer error: {str(e)}")
                local_model_done = True
                await local_queue.put(("local", None))
        
        async def ai_producer():
            nonlocal actual_ai_started, ai_done, initial_metadata_sent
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
                    skip_file_embedding=True  # Skip file embedding for regeneration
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
                            elif chunk_type == "content" and not actual_ai_started:
                                actual_ai_started = True
                        except json.JSONDecodeError:
                            pass
                    await ai_queue.put(("ai", chunk))
                ai_done = True
                await ai_queue.put(("ai", None))
            except Exception as e:
                logger.error(f"AI producer error: {str(e)}")
                ai_done = True
                await ai_queue.put(("ai", None))
        
        # Start local model producer immediately for fastest response
        local_task = asyncio.create_task(local_model_producer())
        # Start AI producer in parallel (with full context)
        ai_task = asyncio.create_task(ai_producer())
        
        try:
            while not (local_model_done and ai_done):
                if actual_ai_started:
                    # Once actual AI starts, only yield AI content
                    try:
                        source, chunk = await asyncio.wait_for(ai_queue.get(), timeout=0.1)
                        if chunk is None:
                            ai_done = True
                            continue
                        yield chunk
                    except asyncio.TimeoutError:
                        if ai_done:
                            break
                        continue
                else:
                    # Before AI starts, prioritize local model content
                    local_chunk_available = not local_queue.empty()
                    ai_chunk_available = not ai_queue.empty()
                    
                    if local_chunk_available:
                        source, chunk = await local_queue.get()
                        if chunk is None:
                            local_model_done = True
                            if not actual_ai_started:
                                status_msg_service = AIStatusMessageService()
                                meta_msg = status_msg_service.create_stream_message(
                                    status_msg_service.get_analyzing_message(),
                                    conversation_uuid
                                )
                                yield f"data: {json.dumps(meta_msg)}\n\n"
                            continue
                        yield chunk
                    elif ai_chunk_available:
                        source, chunk = await ai_queue.get()
                        if chunk is None:
                            ai_done = True
                            continue
                        # Check if this is content type to switch to AI
                        chunk_str = chunk.strip()
                        if chunk_str.startswith("data: "):
                            chunk_data_str = chunk_str[6:]
                            try:
                                chunk_data = json.loads(chunk_data_str)
                                chunk_type = chunk_data.get("type")
                                if chunk_type == "content" and not actual_ai_started:
                                    actual_ai_started = True
                            except json.JSONDecodeError:
                                pass
                        yield chunk
                    else:
                        await asyncio.sleep(0.01)
            
            while not ai_queue.empty():
                source, chunk = await ai_queue.get()
                if chunk is not None:
                    yield chunk
                    
        except Exception as e:
            logger.error(f"Error in regenerate stream merger: {str(e)}")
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

@router.post("/local-model-generate")
async def generate_local_model_content(
    request: LocalModelRequest,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Generate content using local Gemma-3 model via Ollama.
    
    This endpoint generates content using the local gemma-3-survival-270m-f32 model
    served by Ollama.
    
    Args:
        request: Local model generation request with query and optional parameters
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        JSON response with generated content or StreamingResponse for streaming
    """
    auth_service = AuthService(db)
    current_user = auth_service.get_current_user(credentials.credentials)
    
    if not current_user:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="LOCAL_MODEL_GEN_001"
        )
    
    if not request.query or not request.query.strip():
        raise_http_exception(
            error_type=ERROR_EMPTY_QUERY_PROVIDED,
            custom_message="Query cannot be empty",
            error_id="LOCAL_MODEL_GEN_002"
        )
    
    gemini_service = GeminiService(db)
    
    try:
        if request.stream:
            result = await gemini_service.generate_local_gemini_model_stream(
                user_query=request.query,
                max_tokens=request.max_tokens,
                temperature=request.temperature
            )
            if result.get("error"):
                raise_http_exception(
                    error_type=ERROR_CONTENT_GENERATION_FAILED,
                    custom_message=result.get("error", "Failed to generate content"),
                    error_id="LOCAL_MODEL_GEN_004"
                )
            async def sse():
                try:
                    async for chunk in result["stream"]:
                        if chunk:
                            yield f"data: {json.dumps({ 'type': 'content', 'chunk': chunk })}\n\n"
                    yield f"data: {json.dumps({ 'type': 'completion', 'model_used': 'gemma-3-survival-270m-f32' })}\n\n"
                except Exception as e:
                    yield f"data: {json.dumps({ 'type': 'error', 'error': str(e) })}\n\n"
            return StreamingResponse(sse(), media_type="text/event-stream", headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
            })
        else:
            result = await gemini_service.generate_local_gemini_model(
                user_query=request.query,
                max_tokens=request.max_tokens,
                temperature=request.temperature
            )
        
        if result.get("error"):
            raise_http_exception(
                error_type=ERROR_CONTENT_GENERATION_FAILED,
                custom_message=result.get("error", "Failed to generate content"),
                error_id="LOCAL_MODEL_GEN_004"
            )
        
        return SuccessResponse(
            success=True,
            data={
                "content": result.get("content", ""),
                "model_used": result.get("model_used", "gemma-3-survival-270m-f32"),
                "input_tokens": result.get("input_tokens", 0),
                "output_tokens": result.get("output_tokens", 0),
                "total_tokens": result.get("total_tokens", 0)
            }
        )
        
    except Exception as e:
        logger.exception(f"Error generating local model content: {str(e)}")
        raise_http_exception(
            error_type=ERROR_CONTENT_GENERATION_FAILED,
            custom_message=f"Failed to generate content: {str(e)}",
            error_id="LOCAL_MODEL_GEN_005"
        )