"""
AI Content Streaming Service
Handles streaming content generation with ranking-based model selection
"""

import logging
import json
import asyncio
from asyncio import Queue
from sqlalchemy.orm import Session
from typing import Dict, Any, AsyncGenerator, List
from app.services.ai_routing_service import AIRoutingService
from app.services.conversation_service import ConversationService
from app.services.message_service import MessageService
from app.services.bot_user_service import BotUserService
from app.services.uuid_service import UUIDService
from app.services.query_usage_service import QueryUsageService
from app.services.ai_status_message_service import AIStatusMessageService
from app.services.query_categorization_service import QueryCategorizationService
from app.services.conversation_embedding_service import ConversationEmbeddingService
from app.repositories.user_repository import UserRepository
from app.models.query_usage import STATUS_SUCCESS, STATUS_FAILURE, STATUS_DECLINED
from app.utils.response_handler import make_json_serializable
from app.schemas.message import MessageResponse
from app.services.uuid_service import uuid_service
from app.services.gemini_service import GeminiService

logger = logging.getLogger(__name__)


class AIContentStreamingService:
    """
    Service for handling AI content streaming with intelligent model selection.
    Supports both manual mode (specific model UUID) and auto mode (ranking-based selection).
    """

    def __init__(self, db: Session):
        """
        Initialize AIContentStreamingService with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.ai_routing_service = AIRoutingService(db)
        self.conversation_service = ConversationService(db)
        self.message_service = MessageService(db)
        self.bot_service = BotUserService(db)
        self.uuid_service = UUIDService()
        self.query_usage_service = QueryUsageService(db)
        self.status_message_service = AIStatusMessageService()
        self.query_categorization_service = QueryCategorizationService(db)
        self.conversation_embedding_service = ConversationEmbeddingService(db)
        self.user_repo = UserRepository(db)

    async def _save_to_database(
        self,
        content: str,
        user_id: int,
        conversation_original_uuid: str,
        user_message_uuid: str,
        user_query: str,
        selected_model: str,
        selected_provider: str,
        query_category: str,
        model_selection_type: int,
        categorization_input_tokens: int = 0,
        categorization_output_tokens: int = 0,
        parent_message_id: int = None
    ) -> Dict[str, Any]:
        try:
            parent_message_result = self.message_service.get_message_by_uuid(user_message_uuid)
            if parent_message_result.get("success"):
                parent_message_id = parent_message_result.get("data", {}).get("id")
                parent_message_uuid = parent_message_result.get("data", {}).get("uuid")
            else:
                logger.warning(f"Failed to get parent message by UUID {user_message_uuid}")
                parent_message_uuid = None
            
            conversation_result = self.conversation_service.get_conversation_by_uuid(conversation_original_uuid, user_id)
            if not conversation_result.get("success"):
                logger.error(f"Failed to get conversation {conversation_original_uuid}")
                return {"success": False, "error": "Conversation not found"}
            
            conversation_data = conversation_result.get("data", {})
            conversation_id = conversation_data.get("id")
            
            bot_user_obj = self.user_repo.get_user_by_email("bot@midora.ai")
            if not bot_user_obj:
                logger.error("Bot user not found")
                return {"success": False, "error": "Bot user not found"}
            
            ai_message_result = self.message_service.create_message(
                content=content,
                sender_id=bot_user_obj.id,
                conversation_uuid=conversation_original_uuid,
                parent_message_id=parent_message_id
            )
            
            if not ai_message_result.get("success"):
                logger.error(f"Failed to create AI message: {ai_message_result}")
                return {"success": False, "error": "Failed to create AI message"}
            
            ai_message_data = ai_message_result.get("data", {})
            ai_message_id = ai_message_data.get("id")
            ai_message_uuid = ai_message_data.get("uuid")
            
            query_usage_result = self.query_usage_service.create_query_usage_record(
                user_id=user_id,
                input_content=user_query,
                output_content=content,
                selected_model=selected_model,
                selected_provider=selected_provider,
                query_category=query_category,
                model_selection_type=model_selection_type,
                input_message_uuid=parent_message_uuid,
                output_message_uuid=ai_message_uuid,
                status=STATUS_SUCCESS,
                additional_input_tokens=categorization_input_tokens,
                additional_output_tokens=categorization_output_tokens
            )
            
            if not query_usage_result.get("success"):
                logger.warning(f"Failed to create query usage record: {query_usage_result}")
            
            return {
                "success": True,
                "data": {
                    "ai_message": ai_message_data,
                    "query_usage": query_usage_result.get("data") if query_usage_result.get("success") else None,
                    "parent_message_uuid": parent_message_uuid,
                    "ai_message_uuid": ai_message_uuid
                }
            }
            
        except Exception as e:
            logger.error(f"Failed to save to database: {str(e)}")
            return {"success": False, "error": str(e)}

    async def _save_to_vector_db(
        self,
        content: str,
        user_query: str,
        conversation_original_uuid: str,
        parent_message_uuid: str,
        ai_message_uuid: str,
        selected_model: str,
        selected_provider: str,
        query_category: str,
        model_selection_type: int,
        file_contents: List[Dict[str, Any]] = None,
        skip_file_embedding: bool = False
    ) -> Dict[str, Any]:
        try:
            user_embedding = None
            ai_embedding = None
            
            if parent_message_uuid is not None and conversation_original_uuid is not None:
                user_embedding = await self.conversation_embedding_service.create_message_embedding(
                    message_uuid=parent_message_uuid,
                    conversation_uuid=conversation_original_uuid,
                    content=user_query,
                    content_type="user_message",
                    metadata={
                        "model_selection_type": model_selection_type,
                        "query_category": query_category
                    }
                )
                if not user_embedding:
                    logger.warning(f"Failed to create user message embedding for message {parent_message_uuid}")
            else:
                logger.warning(f"Skipping user message embedding creation - parent_message_uuid: {parent_message_uuid}, conversation_uuid: {conversation_original_uuid}")
            
            if ai_message_uuid is not None and conversation_original_uuid is not None:
                ai_embedding = await self.conversation_embedding_service.create_message_embedding(
                    message_uuid=ai_message_uuid,
                    conversation_uuid=conversation_original_uuid,
                    content=content,
                    content_type="ai_response",
                    metadata={
                        "selected_model": selected_model,
                        "selected_provider": selected_provider,
                        "query_category": query_category,
                        "model_selection_type": model_selection_type
                    }
                )
                if not ai_embedding:
                    logger.warning(f"Failed to create AI response embedding for message {ai_message_uuid}")
            else:
                logger.warning(f"Skipping AI response embedding creation - ai_message_uuid: {ai_message_uuid}, conversation_uuid: {conversation_original_uuid}")
            
            # Create file embeddings if files are provided and not skipping
            file_embeddings_created = 0
            if file_contents and not skip_file_embedding and parent_message_uuid is not None and conversation_original_uuid is not None:
                for file_content in file_contents:
                    if file_content.get("success") or "content" in file_content:
                        filename = file_content.get("filename", "unknown")
                        content = file_content.get("content", "")
                        content_type = file_content.get("content_type", "unknown")
                        
                        if content and content.strip():
                            try:
                                file_embedding = await self.conversation_embedding_service.create_message_embedding(
                                    message_uuid=parent_message_uuid,
                                    conversation_uuid=conversation_original_uuid,
                                    content=content,
                                    content_type="file_attachment",
                                    metadata={
                                        "filename": filename,
                                        "file_content_type": content_type,
                                        "model_selection_type": model_selection_type,
                                        "query_category": query_category
                                    }
                                )
                                if file_embedding:
                                    file_embeddings_created += 1
                                else:
                                    logger.warning(f"Failed to create file embedding for {filename}")
                            except Exception as e:
                                logger.error(f"Failed to create file embedding for {filename}: {str(e)}")
            
            return {
                "success": True,
                "data": {
                    "user_embedding_created": user_embedding is not None,
                    "ai_embedding_created": ai_embedding is not None,
                    "file_embeddings_created": file_embeddings_created
                }
            }
            
        except Exception as e:
            logger.error(f"Failed to save to vector database: {str(e)}")
            return {"success": False, "error": str(e)}

    async def _retrieve_conversation_context(
        self,
        conversation_original_uuid: str,
        user_query: str,
        user_id: int,
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Retrieve relevant context from conversation history using vector similarity.
        
        Args:
            conversation_original_uuid: Original conversation UUID
            user_query: User query to search for similar context
            user_id: ID of the user requesting access
            top_k: Number of relevant contexts to retrieve
            
        Returns:
            List of relevant context dictionaries
        """
        try:
            # Get conversation information
            conversation_result = self.conversation_service.get_conversation_by_uuid(conversation_original_uuid, user_id)
            if not conversation_result.get("success"):
                logger.warning(f"Failed to get conversation {conversation_original_uuid} for context retrieval")
                return []
            
            # Search for relevant context using vector similarity with conversation UUID
            relevant_contexts = await self.conversation_embedding_service.search_conversation_context(
                conversation_uuid=conversation_original_uuid,
                query=user_query,
                top_k=top_k
            )
            
            logger.info(f"Retrieved {len(relevant_contexts)} relevant contexts for query")
            return relevant_contexts
            
        except Exception as e:
            logger.error(f"Failed to retrieve conversation context: {str(e)}")
            return []

    async def _build_context_prompt(
        self,
        user_query: str,
        recent_messages: List[Dict[str, Any]],
        relevant_contexts: List[Dict[str, Any]],
        system_instructions: str = None,
        file_contents: List[Dict[str, Any]] = None
    ) -> str:
        """
        Build a context-aware prompt combining recent messages, relevant contexts, system instructions, and file contents.
        
        Args:
            user_query: Current user query
            recent_messages: Recent conversation messages (excluding current query)
            relevant_contexts: Relevant contexts from vector search
            system_instructions: System instructions (optional)
            file_contents: List of file contents with metadata (optional)
            
        Returns:
            Formatted context prompt
        """
        try:
            context_parts = []
            
            # Get bot user ID for proper sender type detection
            bot_user_obj = self.user_repo.get_user_by_email("bot@midora.ai")
            bot_user_id = bot_user_obj.id if bot_user_obj else None
            
            # Add system instructions if provided
            if system_instructions:
                context_parts.append(f"System Instructions:\n{system_instructions}\n")
            
            # Add relevant context from vector search (prioritize user messages for personal info)
            if relevant_contexts:
                context_parts.append("Relevant Context from Previous Conversations:")
                
                # Filter out contexts that match the current user query to avoid circular reference
                filtered_contexts = []
                filtered_count = 0
                for context in relevant_contexts:
                    context_content = context.get("content", "")
                    
                    # Skip if the context content is too similar to the current query
                    if not self._is_similar_query(context_content, user_query):
                        filtered_contexts.append(context)
                    else:
                        filtered_count += 1
                        logger.debug(f"Filtered out similar context: '{context_content[:50]}...' (similar to current query)")
                
                if filtered_count > 0:
                    logger.info(f"Filtered out {filtered_count} contexts that were too similar to current query")
                
                # Separate user and AI contexts for better organization
                user_contexts = [ctx for ctx in filtered_contexts if ctx.get("content_type") == "user_message"]
                ai_contexts = [ctx for ctx in filtered_contexts if ctx.get("content_type") == "ai_response"]
                
                # Prioritize user messages for personal information
                for i, context in enumerate(user_contexts[:3], 1):  # Top 3 user contexts
                    content = context.get("content", "")
                    created_at = context.get("created_at", "")
                    context_parts.append(f"{i}. User: {content}")
                    if created_at:
                        context_parts.append(f"   (from {created_at})")
                
                # Add relevant AI responses
                for i, context in enumerate(ai_contexts[:2], len(user_contexts[:3]) + 1):  # Top 2 AI contexts
                    content = context.get("content", "")
                    created_at = context.get("created_at", "")
                    context_parts.append(f"{i}. Assistant: {content}")
                    if created_at:
                        context_parts.append(f"   (from {created_at})")
                        
                context_parts.append("")
                
            # Add recent conversation history (more comprehensive)
            if recent_messages:
                context_parts.append("Recent Conversation History:")
                
                # Process messages in chronological order (newest first - data comes from origin in desc order)
                for message in reversed(recent_messages):
                    sender_id = message.get("sender_id")
                    # Use bot user ID if available, otherwise fallback to checking if sender_id is 1
                    if bot_user_id is not None:
                        sender_type = "Assistant" if sender_id == bot_user_id else "User"
                    else:
                        # Fallback to hardcoded check if bot user not found (should not happen in normal operation)
                        sender_type = "Assistant" if sender_id == 1 else "User"
                        logger.warning("Bot user not found, using fallback sender type detection")
                    
                    content = message.get("content", "")
                    context_parts.append(f"{sender_type}: {content}")
                context_parts.append("")
            
            # Add file contents if provided
            if file_contents:
                context_parts.append("Attached Files:")
                for i, file_content in enumerate(file_contents, 1):
                    if file_content.get("success") or "content" in file_content:
                        filename = file_content.get("filename", f"File {i}")
                        content_type = file_content.get("content_type", "unknown")
                        content = file_content.get("content", "")
                        
                        if content and content.strip():
                            context_parts.append(f"{i}. {filename} ({content_type}):")
                            context_parts.append(f"   {content.strip()}")
                        else:
                            context_parts.append(f"{i}. {filename} ({content_type}): [No readable content]")
                    else:
                        filename = file_content.get("filename", f"File {i}")
                        error = file_content.get("error", "Unknown error")
                        context_parts.append(f"{i}. {filename}: [Error reading file: {error}]")
                context_parts.append("")
            print("-------context_parts---------", context_parts)
            # Add current user query
            context_parts.append(f"Current User Query: {user_query}")
            # Log context for debugging (remove in production)
            logger.debug(f"Context built with {len(recent_messages)} recent messages and {len(relevant_contexts)} relevant contexts")
            return "\n".join(context_parts)
            
        except Exception as e:
            logger.error(f"Failed to build context prompt: {str(e)}")
            return user_query  # Fallback to just the user query
    
    def _is_similar_query(self, context_content: str, current_query: str) -> bool:
        """
        Check if the context content is too similar to the current query.
        
        Args:
            context_content: Content from the context
            current_query: Current user query
            
        Returns:
            bool: True if the content is too similar to the current query
        """
        try:
            context_lower = context_content.strip().lower()
            query_lower = current_query.strip().lower()
            
            # Exact match
            if context_lower == query_lower:
                return True
            
            # One starts with the other
            if context_lower.startswith(query_lower) or query_lower.startswith(context_lower):
                return True
            
            # Check for high word overlap (more than 80% of words match)
            context_words = set(context_lower.split())
            query_words = set(query_lower.split())
            
            if len(query_words) > 0:
                overlap_ratio = len(context_words.intersection(query_words)) / len(query_words)
                if overlap_ratio > 0.8:  # More than 80% word overlap
                    return True
            
            return False
            
        except Exception as e:
            logger.warning(f"Error in similarity check: {str(e)}")
            return False

    async def generate_stream(
        self,
        user_query: str,
        user_id: int,
        conversation_uuid: str,
        conversation_original_uuid: str,
        user_message_uuid: str,
        user_message_data: Dict[str, Any],
        ai_model_uuid: str = None,
        file_uuids: List[str] = None,
        skip_file_embedding: bool = False
    ) -> AsyncGenerator[str, None]:
        """
        Generate streaming content with intelligent model selection.
        
        Args:
            user_query: User's query
            user_id: ID of the user
            conversation_uuid: Encoded conversation UUID
            conversation_original_uuid: Original conversation UUID
            user_message_uuid: User message UUID
            user_message_data: User message data
            ai_model_uuid: Optional encoded AI model UUID (manual mode)
            file_uuids: List of encoded file UUIDs to process
            skip_file_embedding: Whether to skip creating file embeddings
            
        Yields:
            SSE formatted stream messages
        """
        try:
            # Read file contents if file UUIDs are provided
            file_contents = []
            if file_uuids:
                try:
                    from app.services.file_read.file_read_service import FileReadService
                    file_read_service = FileReadService(self.db)
                    files_result = await file_read_service.read_multiple_files_content(file_uuids)
                    print("-------files_result---------", files_result)
                    if files_result.get("success"):
                        file_contents = files_result.get("data", {}).get("files", [])
                except Exception as e:
                    logger.error(f"Failed to read file contents: {str(e)}")
                    # Continue without file contents if reading fails
            
            metadata = {
                "type": "initial_metadata",
                "conversation_uuid": conversation_uuid,
                "message": get_stream_message(user_message_data)
            }
            yield f"data: {json.dumps(metadata)}\n\n"
            
            analyzing_msg = self.status_message_service.create_analyzing_stream_message(conversation_uuid)
            yield f"data: {json.dumps(analyzing_msg)}\n\n"
            await asyncio.sleep(0.1)
            
            if ai_model_uuid:
                async for chunk in self._handle_manual_mode(
                    user_query, user_id, conversation_uuid, conversation_original_uuid,
                    user_message_uuid, user_message_data, ai_model_uuid, file_contents, skip_file_embedding
                ):
                    yield chunk
            else:
                async for chunk in self._handle_auto_mode(
                    user_query, user_id, conversation_uuid, conversation_original_uuid,
                    user_message_uuid, user_message_data, file_contents, skip_file_embedding
                ):
                    yield chunk
                    
        except Exception as e:
            logger.exception(f"Streaming error: {str(e)}")
            error_data = {"type": "error", "error": f"Streaming error: {str(e)}"}
            yield f"data: {json.dumps(error_data)}\n\n"

    async def _build_simple_prompt(
        self,
        user_query: str,
        recent_messages: List[Dict[str, Any]],
        file_contents: List[Dict[str, Any]] = None
    ) -> str:
        """
        Build a simple prompt for local model using only recent messages.
        Faster than full context prompt as it skips vector search.
        
        Args:
            user_query: Current user query
            recent_messages: Recent conversation messages (excluding current query)
            file_contents: List of file contents with metadata (optional)
            
        Returns:
            Formatted prompt string
        """
        try:
            context_parts = []
            
            # Get bot user ID for proper sender type detection
            bot_user_obj = self.user_repo.get_user_by_email("bot@midora.ai")
            bot_user_id = bot_user_obj.id if bot_user_obj else None
            
            # Add recent conversation history
            if recent_messages:
                context_parts.append("Recent Conversation History:")
                
                # Process messages in chronological order (newest first - data comes from origin in desc order)
                for message in reversed(recent_messages):
                    sender_id = message.get("sender_id")
                    if bot_user_id is not None:
                        sender_type = "Assistant" if sender_id == bot_user_id else "User"
                    else:
                        sender_type = "Assistant" if sender_id == 1 else "User"
                    
                    content = message.get("content", "")
                    context_parts.append(f"{sender_type}: {content}")
                context_parts.append("")
            
            # Add file contents if provided
            if file_contents:
                context_parts.append("Attached Files:")
                for i, file_content in enumerate(file_contents, 1):
                    if file_content.get("success") or "content" in file_content:
                        filename = file_content.get("filename", f"File {i}")
                        content_type = file_content.get("content_type", "unknown")
                        content = file_content.get("content", "")
                        
                        if content and content.strip():
                            context_parts.append(f"{i}. {filename} ({content_type}):")
                            context_parts.append(f"   {content.strip()}")
                        else:
                            context_parts.append(f"{i}. {filename} ({content_type}): [No readable content]")
                    else:
                        filename = file_content.get("filename", f"File {i}")
                        error = file_content.get("error", "Unknown error")
                        context_parts.append(f"{i}. {filename}: [Error reading file: {error}]")
                context_parts.append("")
            
            # Add current user query
            context_parts.append(f"Current User Query: {user_query}")
            
            return "\n".join(context_parts)
            
        except Exception as e:
            logger.error(f"Failed to build simple prompt: {str(e)}")
            return user_query  # Fallback to just the user query

    async def _generate_local_model_stream(
        self,
        user_query: str,
        conversation_uuid: str,
        conversation_original_uuid: str,
        user_id: int,
        recent_messages: List[Dict[str, Any]] = None,
        file_contents: List[Dict[str, Any]] = None
    ) -> AsyncGenerator[str, None]:
        """
        Generate local model stream as initial content placeholder.
        
        Local model responses are NOT saved to database, vector DB, or query usage.
        They are only used as temporary placeholder content until actual AI starts.
        Uses only recent messages for fastest response (skips vector search).
        
        Args:
            user_query: User's query
            conversation_uuid: Encoded conversation UUID
            conversation_original_uuid: Original conversation UUID
            user_id: ID of the user
            recent_messages: Recent conversation messages (excluding current query)
            file_contents: List of file contents with metadata
            
        Yields:
            SSE formatted stream messages with type="initial_content"
        """
        try:
            simple_prompt = await self._build_simple_prompt(
                user_query=user_query,
                recent_messages=recent_messages or [],
                file_contents=file_contents
            )
            
            gemini_service = GeminiService(self.db)
            result = await gemini_service.generate_local_gemini_model_stream(
                user_query=simple_prompt,
                max_tokens=500,
                temperature=0.7
            )
            
            if result.get("error"):
                logger.warning(f"Local model stream error: {result.get('error')}")
                return
            
            stream = result.get("stream")
            if stream:
                async for chunk in stream:
                    if chunk:
                        chunk_str = str(chunk) if not isinstance(chunk, str) else chunk
                        initial_content_data = {
                            "type": "initial_content",
                            "chunk": chunk_str
                        }
                        yield f"data: {json.dumps(initial_content_data)}\n\n"
                        
        except Exception as e:
            logger.warning(f"Local model streaming error: {str(e)}")
            return

    async def _handle_manual_mode_with_local_model(
        self,
        user_query: str,
        user_id: int,
        conversation_uuid: str,
        conversation_original_uuid: str,
        user_message_uuid: str,
        user_message_data: Dict[str, Any],
        ai_model_uuid: str,
        file_contents: List[Dict[str, Any]] = None,
        skip_file_embedding: bool = False
    ) -> AsyncGenerator[str, None]:
        """
        Handle manual mode with local model streaming in parallel.
        
        Args:
            user_query: User's query
            user_id: ID of the user
            conversation_uuid: Encoded conversation UUID
            conversation_original_uuid: Original conversation UUID
            user_message_uuid: User message UUID
            user_message_data: User message data
            ai_model_uuid: Encoded AI model UUID
            file_contents: List of file contents
            skip_file_embedding: Whether to skip file embeddings
            
        Yields:
            SSE formatted stream messages
        """
        local_queue = Queue()
        ai_queue = Queue()
        actual_ai_started = False
        local_model_done = False
        ai_done = False
        
        recent_messages_result = self.message_service.get_messages_by_conversation_uuid(conversation_original_uuid, limit=10)
        all_recent_messages = recent_messages_result.get("data", []) if recent_messages_result.get("success") else []
        
        current_user_message_uuid = user_message_data.get("uuid")
        recent_messages = [
            msg for msg in all_recent_messages 
            if msg.get("uuid") != current_user_message_uuid
        ][:8]
        
        async def local_model_producer():
            nonlocal local_model_done
            try:
                async for chunk in self._generate_local_model_stream(
                    user_query=user_query,
                    conversation_uuid=conversation_uuid,
                    conversation_original_uuid=conversation_original_uuid,
                    user_id=user_id,
                    recent_messages=recent_messages,
                    file_contents=file_contents
                ):
                    if not actual_ai_started:
                        await local_queue.put(("local", chunk))
                local_model_done = True
                await local_queue.put(("local", None))
            except Exception as e:
                logger.warning(f"Local model producer error: {str(e)}")
                local_model_done = True
                await local_queue.put(("local", None))
        
        async def ai_producer():
            nonlocal actual_ai_started, ai_done
            try:
                async for chunk in self._handle_manual_mode(
                    user_query, user_id, conversation_uuid, conversation_original_uuid,
                    user_message_uuid, user_message_data, ai_model_uuid, file_contents, skip_file_embedding
                ):
                    chunk_str = chunk.strip()
                    if chunk_str.startswith("data: "):
                        chunk_data_str = chunk_str[6:]
                        try:
                            chunk_data = json.loads(chunk_data_str)
                            if chunk_data.get("type") == "content" and not actual_ai_started:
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
        
        asyncio.create_task(local_model_producer())
        asyncio.create_task(ai_producer())
        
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
                                meta_msg = self.status_message_service.create_stream_message(
                                    self.status_message_service.get_analyzing_message(),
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
            logger.error(f"Error in manual mode with local model: {str(e)}")
            while not ai_queue.empty():
                source, chunk = await ai_queue.get()
                if chunk is not None:
                    yield chunk

    async def _handle_auto_mode_with_local_model(
        self,
        user_query: str,
        user_id: int,
        conversation_uuid: str,
        conversation_original_uuid: str,
        user_message_uuid: str,
        user_message_data: Dict[str, Any],
        file_contents: List[Dict[str, Any]] = None,
        skip_file_embedding: bool = False
    ) -> AsyncGenerator[str, None]:
        """
        Handle auto mode with local model streaming in parallel.
        
        Args:
            user_query: User's query
            user_id: ID of the user
            conversation_uuid: Encoded conversation UUID
            conversation_original_uuid: Original conversation UUID
            user_message_uuid: User message UUID
            user_message_data: User message data
            file_contents: List of file contents
            skip_file_embedding: Whether to skip file embeddings
            
        Yields:
            SSE formatted stream messages
        """
        local_queue = Queue()
        ai_queue = Queue()
        actual_ai_started = False
        local_model_done = False
        ai_done = False
        
        recent_messages_result = self.message_service.get_messages_by_conversation_uuid(conversation_original_uuid, limit=15)
        all_recent_messages = recent_messages_result.get("data", []) if recent_messages_result.get("success") else []
        
        current_user_message_uuid = user_message_data.get("uuid")
        recent_messages = [
            msg for msg in all_recent_messages 
            if msg.get("uuid") != current_user_message_uuid
        ][:12]
        
        async def local_model_producer():
            nonlocal local_model_done
            try:
                async for chunk in self._generate_local_model_stream(
                    user_query=user_query,
                    conversation_uuid=conversation_uuid,
                    conversation_original_uuid=conversation_original_uuid,
                    user_id=user_id,
                    recent_messages=recent_messages,
                    file_contents=file_contents
                ):
                    if not actual_ai_started:
                        await local_queue.put(("local", chunk))
                local_model_done = True
                await local_queue.put(("local", None))
            except Exception as e:
                logger.warning(f"Local model producer error: {str(e)}")
                local_model_done = True
                await local_queue.put(("local", None))
        
        async def ai_producer():
            nonlocal actual_ai_started, ai_done
            try:
                async for chunk in self._handle_auto_mode(
                    user_query, user_id, conversation_uuid, conversation_original_uuid,
                    user_message_uuid, user_message_data, file_contents, skip_file_embedding
                ):
                    chunk_str = chunk.strip()
                    if chunk_str.startswith("data: "):
                        chunk_data_str = chunk_str[6:]
                        try:
                            chunk_data = json.loads(chunk_data_str)
                            if chunk_data.get("type") == "content" and not actual_ai_started:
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
        
        asyncio.create_task(local_model_producer())
        asyncio.create_task(ai_producer())
        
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
                                meta_msg = self.status_message_service.create_stream_message(
                                    self.status_message_service.get_analyzing_message(),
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
            logger.error(f"Error in auto mode with local model: {str(e)}")
            while not ai_queue.empty():
                source, chunk = await ai_queue.get()
                if chunk is not None:
                    yield chunk

    async def _handle_manual_mode(
        self,
        user_query: str,
        user_id: int,
        conversation_uuid: str,
        conversation_original_uuid: str,
        user_message_uuid: str,
        user_message_data: Dict[str, Any],
        ai_model_uuid: str,
        file_contents: List[Dict[str, Any]] = None,
        skip_file_embedding: bool = False
    ) -> AsyncGenerator[str, None]:
        """
        Handle manual mode where user specifies a model UUID.
        
        Only checks if query is ethical/appropriate, then uses specified model.
        
        Args:
            user_query: User's query
            user_id: ID of the user
            conversation_uuid: Encoded conversation UUID
            conversation_original_uuid: Original conversation UUID
            user_message_uuid: User message UUID
            user_message_data: User message data
            ai_model_uuid: Encoded AI model UUID
            
        Yields:
            SSE formatted stream messages
        """
        try:
            decoded_uuid = self.uuid_service.decode_uuid(ai_model_uuid)
        except ValueError:
            error_data = {"type": "error", "error": "Invalid AI model UUID format"}
            yield f"data: {json.dumps(error_data)}\n\n"
            return
        
        categorization_result = await self.query_categorization_service.categorize_and_rank_query(user_query)
        
        categorization_input_tokens = categorization_result.get("input_tokens", 0)
        categorization_output_tokens = categorization_result.get("output_tokens", 0)
        query_category = categorization_result.get("query_category", "unknown")
        rank = categorization_result.get("rank", 0)
        
        # Send categorization and ranking metadata
        metadata_data = {
            "type": "metadata",
            "query_category": query_category,
            "rank": rank,
            "categorization_input_tokens": categorization_input_tokens,
            "categorization_output_tokens": categorization_output_tokens
        }
        yield f"data: {json.dumps(metadata_data)}\n\n"
        
        # Retrieve relevant context from conversation history
        relevant_contexts = await self._retrieve_conversation_context(
            conversation_original_uuid=conversation_original_uuid,
            user_query=user_query,
            user_id=user_id,
            top_k=10
        )
        
        # Get recent messages for context (excluding the current user message)
        # Data comes from original source: database query with order_by(desc(Message.created_at))
        recent_messages_result = self.message_service.get_messages_by_conversation_uuid(conversation_original_uuid, limit=10)
        all_recent_messages = recent_messages_result.get("data", []) if recent_messages_result.get("success") else []
        
        # Filter out the current user message to avoid circular reference
        current_user_message_uuid = user_message_data.get("uuid")
        recent_messages = [
            msg for msg in all_recent_messages 
            if msg.get("uuid") != current_user_message_uuid
        ][:8]  # Take up to 8 messages (excluding current)
        
        # Build context-aware prompt
        context_prompt = await self._build_context_prompt(
            user_query=user_query,
            recent_messages=recent_messages,
            relevant_contexts=relevant_contexts,
            file_contents=file_contents
        )
        
        if categorization_result.get("type") == "error" or categorization_result.get("query_category") == "unethical":
            deepseek_info = self.query_categorization_service.get_default_deepseek_model()
            
            unethical_data = {
                "type": "unethical",
                "message": categorization_result.get("ai_message", "I cannot assist with unethical or harmful requests."),
                "selected_provider": deepseek_info.get("provider_name", "DeepSeek"),
                "selected_model": deepseek_info.get("model_name", "deepseek-chat")
            }
            yield f"data: {json.dumps(unethical_data)}\n\n"
            
            self.query_usage_service.create_query_usage_record(
                user_id=user_id,
                input_content=user_query,
                output_content=categorization_result.get("ai_message", ""),
                selected_model=deepseek_info.get("model_name", "deepseek-chat"),
                selected_provider=deepseek_info.get("provider_name", "DeepSeek"),
                query_category="unethical",
                model_selection_type=1,
                input_message_uuid=user_message_uuid,
                output_message_uuid=None,
                status=STATUS_DECLINED,
                additional_input_tokens=categorization_input_tokens,
                additional_output_tokens=categorization_output_tokens
            )
            return
        
        result = await self.ai_routing_service.generate_content_stream(
            user_query=context_prompt,
            ai_model_uuid=ai_model_uuid
        )
        
        if result.get("success") == False or result.get("error"):
            error_data = {
                "type": "error",
                "error": result.get("error_message") or result.get("error") or "Unknown error occurred"
            }
            yield f"data: {json.dumps(error_data)}\n\n"
            return
        
        query_category = result.get("query_category", "unknown")
        selected_provider = result.get("selected_provider", "unknown")
        selected_model = result.get("selected_model", "unknown")
        rank = result.get("rank", 0)
        
        model_selection_msg = self.status_message_service.create_model_selection_stream_message(conversation_uuid)
        yield f"data: {json.dumps(model_selection_msg)}\n\n"
        
        selection_data = {
            "type": "model_selection",
            "selected_model": selected_model,
            "selected_provider": selected_provider,
            "query_category": query_category,
            "rank": rank
        }
        yield f"data: {json.dumps(selection_data)}\n\n"
        
        generating_msg = self.status_message_service.create_generating_stream_message(conversation_uuid)
        yield f"data: {json.dumps(generating_msg)}\n\n"
        await asyncio.sleep(0.1)
        
        full_content = ""
        stream = result.get("stream")
        if stream:
            async for chunk in stream:
                if chunk:
                    chunk_str = str(chunk) if not isinstance(chunk, str) else chunk
                    full_content += chunk_str
                    chunk_data = {"type": "content", "chunk": chunk_str}
                    yield f"data: {json.dumps(chunk_data)}\n\n"
                    await asyncio.sleep(0.01)
        
        save_result = await self._save_to_database(
            content=full_content,
            user_id=user_id,
            conversation_original_uuid=conversation_original_uuid,
            user_message_uuid=user_message_uuid,
            user_query=user_query,
            selected_model=selected_model,
            selected_provider=selected_provider,
            query_category=query_category,
            model_selection_type=1,
            categorization_input_tokens=categorization_input_tokens,
            categorization_output_tokens=categorization_output_tokens
        )
        
        completion_data = {
            "type": "completion",
            "model_used": selected_model,
            "query_category": query_category,
            "selected_provider": selected_provider,
            "selected_model": selected_model,
            "rank": rank,
            "message": get_stream_message(save_result.get("data", {}).get("ai_message", {})) if save_result.get("success") else None,
        }
        yield f"data: {json.dumps(completion_data)}\n\n"
        
        if save_result.get("success"):
            await self._save_to_vector_db(
                content=full_content,
                user_query=user_query,
                conversation_original_uuid=conversation_original_uuid,
                parent_message_uuid=save_result.get("data", {}).get("parent_message_uuid"),
                ai_message_uuid=save_result.get("data", {}).get("ai_message_uuid"),
                selected_model=selected_model,
                selected_provider=selected_provider,
                query_category=query_category,
                model_selection_type=1,
                file_contents=file_contents,
                skip_file_embedding=skip_file_embedding
            )

    async def _handle_auto_mode(
        self,
        user_query: str,
        user_id: int,
        conversation_uuid: str,
        conversation_original_uuid: str,
        user_message_uuid: str,
        user_message_data: Dict[str, Any],
        file_contents: List[Dict[str, Any]] = None,
        skip_file_embedding: bool = False
    ) -> AsyncGenerator[str, None]:
        """
        Handle auto mode where system selects model based on categorization and ranking.
        
        Args:
            user_query: User's query
            user_id: ID of the user
            conversation_uuid: Encoded conversation UUID
            conversation_original_uuid: Original conversation UUID
            user_message_uuid: User message UUID
            user_message_data: User message data
            
        Yields:
            SSE formatted stream messages
        """
        # Retrieve relevant context from conversation history
        relevant_contexts = await self._retrieve_conversation_context(
            conversation_original_uuid=conversation_original_uuid,
            user_query=user_query,
            user_id=user_id,
            top_k=10
        )
        
        # Get recent messages for context (excluding the current user message)
        # Data comes from original source: database query with order_by(desc(Message.created_at))
        recent_messages_result = self.message_service.get_messages_by_conversation_uuid(conversation_original_uuid, limit=15)
        all_recent_messages = recent_messages_result.get("data", []) if recent_messages_result.get("success") else []
        
        # Filter out the current user message to avoid circular reference
        current_user_message_uuid = user_message_data.get("uuid")
        recent_messages = [
            msg for msg in all_recent_messages 
            if msg.get("uuid") != current_user_message_uuid
        ][:12]  # Take up to 12 messages (excluding current)
        
        # Build context-aware prompt
        context_prompt = await self._build_context_prompt(
            user_query=user_query,
            recent_messages=recent_messages,
            relevant_contexts=relevant_contexts,
            file_contents=file_contents
        )
        
        result = await self.ai_routing_service.generate_content_stream(
            user_query=context_prompt,
            ai_model_uuid=None
        )
        
        if result.get("success") == False or result.get("error"):
            error_data = {
                "type": "error",
                "error": result.get("error_message") or result.get("error") or "Unknown error occurred"
            }
            yield f"data: {json.dumps(error_data)}\n\n"
            return
        
        result_type = result.get("type")
        query_category = result.get("query_category", "unknown")
        rank = result.get("rank", 0)
        categorization_input_tokens = result.get("input_tokens", 0)
        categorization_output_tokens = result.get("output_tokens", 0)
        
        deepseek_info = self.query_categorization_service.get_default_deepseek_model()
        default_provider = deepseek_info.get("provider_name", "DeepSeek")
        default_model = deepseek_info.get("model_name", "deepseek-chat")
        
        if result_type == "error_unethical":
            async for chunk in self._handle_unethical_query(
                result, user_id, conversation_uuid, user_message_uuid, user_message_data,
                default_provider, default_model, query_category,
                categorization_input_tokens, categorization_output_tokens,
                file_contents, skip_file_embedding
            ):
                yield chunk
            return
        
        if result_type == "low_rank_direct_answer":
            async for chunk in self._handle_low_rank_query(
                result, user_id, conversation_uuid, conversation_original_uuid,
                user_message_uuid, user_message_data, default_provider, default_model, query_category, rank,
                categorization_input_tokens, categorization_output_tokens,
                file_contents, skip_file_embedding
            ):
                yield chunk
            return
        
        if result_type == "model_list":
            async for chunk in self._handle_high_rank_query(
                result, user_id, conversation_uuid, conversation_original_uuid,
                user_message_uuid, user_message_data, query_category, rank,
                categorization_input_tokens, categorization_output_tokens,
                file_contents, skip_file_embedding
            ):
                yield chunk
            return
        
        if result_type == "fallback":
            async for chunk in self._handle_fallback_query(
                result, user_id, conversation_uuid, conversation_original_uuid,
                user_message_uuid, user_message_data, default_provider, default_model, query_category, rank,
                categorization_input_tokens, categorization_output_tokens,
                file_contents, skip_file_embedding
            ):
                yield chunk
            return
        
        logger.warning(f"Unexpected result_type: {result_type}. Using default fallback.")
        fallback_result = {
            "content": result.get("ai_message") or result.get("content") or "I apologize, but I encountered an issue processing your request. Please try again.",
            "query_category": query_category,
            "rank": rank
        }
        async for chunk in self._handle_fallback_query(
            fallback_result, user_id, conversation_uuid, conversation_original_uuid,
            user_message_uuid, user_message_data, default_provider, default_model, query_category, rank,
            categorization_input_tokens, categorization_output_tokens,
            file_contents, skip_file_embedding
        ):
            yield chunk

    async def _handle_unethical_query(
        self,
        result: Dict[str, Any],
        user_id: int,
        conversation_uuid: str,
        user_message_uuid: str,
        user_message_data: Dict[str, Any],
        selected_provider: str,
        selected_model: str,
        query_category: str,
        categorization_input_tokens: int,
        categorization_output_tokens: int,
        file_contents: List[Dict[str, Any]] = None,
        skip_file_embedding: bool = False
    ) -> AsyncGenerator[str, None]:
        """
        Handle unethical query response.
        
        Args:
            result: Categorization result
            user_id: User ID
            conversation_uuid: Encoded conversation UUID
            user_message_uuid: User message UUID
            user_message_data: User message data
            selected_provider: Provider name (DeepSeek)
            selected_model: Model name
            query_category: Query category
            categorization_input_tokens: Input tokens from categorization
            categorization_output_tokens: Output tokens from categorization
            
        Yields:
            SSE formatted stream messages
        """
        unethical_data = {
            "type": "unethical",
            "message": result.get("error", "I cannot assist with unethical or harmful requests."),
            "selected_provider": selected_provider,
            "selected_model": selected_model
        }
        yield f"data: {json.dumps(unethical_data)}\n\n"
        
        self.query_usage_service.create_query_usage_record(
            user_id=user_id,
            input_content="[Query declined due to ethical concerns]",
            output_content=result.get("error", ""),
            selected_model=selected_model,
            selected_provider=selected_provider,
            query_category=query_category,
            model_selection_type=0,
            input_message_uuid=user_message_uuid,
            output_message_uuid=None,
            status=STATUS_DECLINED,
            additional_input_tokens=categorization_input_tokens,
            additional_output_tokens=categorization_output_tokens
        )

    async def _handle_low_rank_query(
        self,
        result: Dict[str, Any],
        user_id: int,
        conversation_uuid: str,
        conversation_original_uuid: str,
        user_message_uuid: str,
        user_message_data: Dict[str, Any],
        selected_provider: str,
        selected_model: str,
        query_category: str,
        rank: int,
        categorization_input_tokens: int,
        categorization_output_tokens: int,
        file_contents: List[Dict[str, Any]] = None,
        skip_file_embedding: bool = False
    ) -> AsyncGenerator[str, None]:
        """
        Handle low rank query (≤ 30) with direct DeepSeek answer.
        
        Args:
            result: Categorization result
            user_id: User ID
            conversation_uuid: Encoded conversation UUID
            conversation_original_uuid: Original conversation UUID
            user_message_id: User message ID
            selected_provider: Provider name (DeepSeek)
            selected_model: Model name
            query_category: Query category
            rank: Complexity rank
            categorization_input_tokens: Input tokens from categorization
            categorization_output_tokens: Output tokens from categorization
            
        Yields:
            SSE formatted stream messages
        """
        model_selection_msg = self.status_message_service.create_model_selection_stream_message(conversation_uuid)
        yield f"data: {json.dumps(model_selection_msg)}\n\n"
        await asyncio.sleep(0.1)
        
        selection_data = {
            "type": "model_selection",
            "selected_model": selected_model,
            "selected_provider": selected_provider,
            "query_category": query_category,
            "rank": rank
        }
        yield f"data: {json.dumps(selection_data)}\n\n"
        
        direct_content = result.get("content", "")
        for i in range(0, len(direct_content), 50):
            chunk = direct_content[i:i+50]
            chunk_data = {"type": "content", "chunk": chunk}
            yield f"data: {json.dumps(chunk_data)}\n\n"
            await asyncio.sleep(0.01)
        
        save_result = await self._save_to_database(
            content=direct_content,
            user_id=user_id,
            conversation_original_uuid=conversation_original_uuid,
            user_message_uuid=user_message_uuid,
            user_query="[Query answered directly]",
            selected_model=selected_model,
            selected_provider=selected_provider,
            query_category=query_category,
            model_selection_type=0,
            categorization_input_tokens=categorization_input_tokens,
            categorization_output_tokens=categorization_output_tokens
        )
        
        completion_data = {
            "type": "completion",
            "model_used": selected_model,
            "query_category": query_category,
            "selected_provider": selected_provider,
            "selected_model": selected_model,
            "rank": rank,
            "message": get_stream_message(save_result.get("data", {}).get("ai_message", {})) if save_result.get("success") else None,
        }
        yield f"data: {json.dumps(completion_data)}\n\n"
        
        if save_result.get("success"):
            await self._save_to_vector_db(
                content=direct_content,
                user_query="[Query answered directly]",
                conversation_original_uuid=conversation_original_uuid,
                parent_message_uuid=save_result.get("data", {}).get("parent_message_uuid"),
                ai_message_uuid=save_result.get("data", {}).get("ai_message_uuid"),
                selected_model=selected_model,
                selected_provider=selected_provider,
                query_category=query_category,
                model_selection_type=0,
                file_contents=file_contents,
                skip_file_embedding=skip_file_embedding
            )

    async def _handle_high_rank_query(
        self,
        result: Dict[str, Any],
        user_id: int,
        conversation_uuid: str,
        conversation_original_uuid: str,
        user_message_uuid: str,
        user_message_data: Dict[str, Any],
        query_category: str,
        rank: int,
        categorization_input_tokens: int,
        categorization_output_tokens: int,
        file_contents: List[Dict[str, Any]] = None,
        skip_file_embedding: bool = False
    ) -> AsyncGenerator[str, None]:
        """
        Handle high rank query (> 30) by trying models in ranking order.
        
        Args:
            result: Categorization result with models list
            user_id: User ID
            conversation_uuid: Encoded conversation UUID
            conversation_original_uuid: Original conversation UUID
            user_message_id: User message ID
            query_category: Query category
            rank: Complexity rank
            categorization_input_tokens: Input tokens from categorization
            categorization_output_tokens: Output tokens from categorization
            
        Yields:
            SSE formatted stream messages
        """
        models = result.get("models", [])
        fallback_message = result.get("fallback_message", "")
        user_query = result.get("user_query")
        max_tokens = result.get("max_output_tokens")
        
        model_selection_msg = self.status_message_service.create_model_selection_stream_message(conversation_uuid)
        yield f"data: {json.dumps(model_selection_msg)}\n\n"
        await asyncio.sleep(0.1)
        
        full_content = ""
        success_model = None
        selected_provider = None
        selected_model = None
        
        for model_info in models:
            try:
                progress_msg = self.status_message_service.create_progress_stream_message(conversation_uuid)
                yield f"data: {json.dumps(progress_msg)}\n\n"
                
                generate_result = await self.ai_routing_service.try_generate_with_model(
                    model_info, user_query, max_tokens
                )
                
                if generate_result.get("success"):
                    selected_provider = generate_result.get("provider_name")
                    selected_model = generate_result.get("model_name")
                    
                    selection_data = {
                        "type": "model_selection",
                        "selected_model": selected_model,
                        "selected_provider": selected_provider,
                        "query_category": query_category,
                        "rank": rank
                    }
                    yield f"data: {json.dumps(selection_data)}\n\n"
                    
                    generating_msg = self.status_message_service.create_generating_stream_message(conversation_uuid)
                    yield f"data: {json.dumps(generating_msg)}\n\n"
                    await asyncio.sleep(0.1)
                    
                    stream = generate_result.get("stream")
                    if stream:
                        async for chunk in stream:
                            if chunk:
                                chunk_str = str(chunk) if not isinstance(chunk, str) else chunk
                                full_content += chunk_str
                                chunk_data = {"type": "content", "chunk": chunk_str}
                                yield f"data: {json.dumps(chunk_data)}\n\n"
                                await asyncio.sleep(0.01)
                    
                    success_model = model_info
                    break
            except Exception as e:
                logger.error(f"Failed to generate with model {model_info.get('model_name')}: {str(e)}")
                continue
        
        if not success_model:
            deepseek_info = self.query_categorization_service.get_default_deepseek_model()
            selected_provider = deepseek_info.get("provider_name", "DeepSeek")
            selected_model = deepseek_info.get("model_name", "deepseek-chat")
            full_content = fallback_message
            
            selection_data = {
                "type": "model_selection_fallback",
                "selected_model": selected_model,
                "selected_provider": selected_provider,
                "query_category": query_category,
                "rank": rank
            }
            yield f"data: {json.dumps(selection_data)}\n\n"
            
            for i in range(0, len(full_content), 50):
                chunk = full_content[i:i+50]
                chunk_data = {"type": "content", "chunk": chunk}
                yield f"data: {json.dumps(chunk_data)}\n\n"
                await asyncio.sleep(0.01)
        
        save_result = await self._save_to_database(
            content=full_content,
            user_id=user_id,
            conversation_original_uuid=conversation_original_uuid,
            user_message_uuid=user_message_uuid,
            user_query=user_query,
            selected_model=selected_model,
            selected_provider=selected_provider,
            query_category=query_category,
            model_selection_type=0,
            categorization_input_tokens=categorization_input_tokens,
            categorization_output_tokens=categorization_output_tokens
        )
        
        completion_data = {
            "type": "completion",
            "model_used": selected_model,
            "query_category": query_category,
            "selected_provider": selected_provider,
            "selected_model": selected_model,
            "rank": rank,
            "message": get_stream_message(save_result.get("data", {}).get("ai_message", {})) if save_result.get("success") else None,
        }
        yield f"data: {json.dumps(completion_data)}\n\n"
        
        if save_result.get("success"):
            await self._save_to_vector_db(
                content=full_content,
                user_query=user_query,
                conversation_original_uuid=conversation_original_uuid,
                parent_message_uuid=save_result.get("data", {}).get("parent_message_uuid"),
                ai_message_uuid=save_result.get("data", {}).get("ai_message_uuid"),
                selected_model=selected_model,
                selected_provider=selected_provider,
                query_category=query_category,
                model_selection_type=0,
                file_contents=file_contents,
                skip_file_embedding=skip_file_embedding
            )

    async def _handle_fallback_query(
        self,
        result: Dict[str, Any],
        user_id: int,
        conversation_uuid: str,
        conversation_original_uuid: str,
        user_message_uuid: str,
        user_message_data: Dict[str, Any],
        selected_provider: str,
        selected_model: str,
        query_category: str,
        rank: int,
        categorization_input_tokens: int,
        categorization_output_tokens: int,
        file_contents: List[Dict[str, Any]] = None,
        skip_file_embedding: bool = False
    ) -> AsyncGenerator[str, None]:
        """
        Handle fallback scenario when no suitable models found.
        
        Args:
            result: Categorization result
            user_id: User ID
            conversation_uuid: Encoded conversation UUID
            conversation_original_uuid: Original conversation UUID
            user_message_id: User message ID
            selected_provider: Provider name (DeepSeek)
            selected_model: Model name
            query_category: Query category
            rank: Complexity rank
            categorization_input_tokens: Input tokens from categorization
            categorization_output_tokens: Output tokens from categorization
            
        Yields:
            SSE formatted stream messages
        """
        fallback_content = result.get("content", "")
        
        model_selection_msg = self.status_message_service.create_model_selection_stream_message(conversation_uuid)
        yield f"data: {json.dumps(model_selection_msg)}\n\n"
        
        selection_data = {
            "type": "model_selection",
            "selected_model": selected_model,
            "selected_provider": selected_provider,
            "query_category": query_category,
            "rank": rank
        }
        yield f"data: {json.dumps(selection_data)}\n\n"
        
        for i in range(0, len(fallback_content), 50):
            chunk = fallback_content[i:i+50]
            chunk_data = {"type": "content", "chunk": chunk}
            yield f"data: {json.dumps(chunk_data)}\n\n"
            await asyncio.sleep(0.01)
        
        save_result = await self._save_to_database(
            content=fallback_content,
            user_id=user_id,
            conversation_original_uuid=conversation_original_uuid,
            user_message_uuid=user_message_uuid,
            user_query="[Query fallback]",
            selected_model=selected_model,
            selected_provider=selected_provider,
            query_category=query_category,
            model_selection_type=0,
            categorization_input_tokens=categorization_input_tokens,
            categorization_output_tokens=categorization_output_tokens
        )
        
        completion_data = {
            "type": "completion",
            "model_used": selected_model,
            "query_category": query_category,
            "selected_provider": selected_provider,
            "selected_model": selected_model,
            "rank": rank,
            "message": get_stream_message(save_result.get("data", {}).get("ai_message", {})) if save_result.get("success") else None,
        }
        yield f"data: {json.dumps(completion_data)}\n\n"
        
        if save_result.get("success"):
            await self._save_to_vector_db(
                content=fallback_content,
                user_query="[Query fallback]",
                conversation_original_uuid=conversation_original_uuid,
                parent_message_uuid=save_result.get("data", {}).get("parent_message_uuid"),
                ai_message_uuid=save_result.get("data", {}).get("ai_message_uuid"),
                selected_model=selected_model,
                selected_provider=selected_provider,
                query_category=query_category,
                model_selection_type=0,
                file_contents=file_contents,
                skip_file_embedding=skip_file_embedding
            )

def get_stream_message(message_data: Dict[str, Any]) -> str:
    """
    Convert message data to JSON string for streaming response.
    
    Args:
        message_data: Message data dictionary (already contains encoded UUID)
        
    Returns:
        JSON string representation of the message
    """
    # The message_data already contains encoded UUID from MessageData schema
    # No need to encode again
    return make_json_serializable(MessageResponse(**message_data).model_dump())