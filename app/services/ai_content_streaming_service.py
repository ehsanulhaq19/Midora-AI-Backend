"""
AI Content Streaming Service
Handles streaming content generation with ranking-based model selection
"""

import logging
import json
import asyncio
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

    async def _save_ai_response_with_context(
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
        """
        Common function to save AI response, query usage, and create embeddings.
        
        Args:
            content: AI response content
            user_id: ID of the user
            conversation_original_uuid: Original conversation UUID
            user_message_uuid: User message UUID
            user_query: Original user query
            selected_model: Selected AI model
            selected_provider: Selected AI provider
            query_category: Query category
            model_selection_type: Model selection type (1=manual, 2=auto)
            categorization_input_tokens: Input tokens for categorization
            categorization_output_tokens: Output tokens for categorization
            parent_message_id: Parent message ID
            
        Returns:
            Dict containing AI message data and success status
        """
        try:
            # Get parent message information
            parent_message_result = self.message_service.get_message_by_uuid(user_message_uuid)
            if parent_message_result.get("success"):
                parent_message_id = parent_message_result.get("data", {}).get("id")
                parent_message_uuid = parent_message_result.get("data", {}).get("uuid")
            else:
                logger.warning(f"Failed to get parent message by UUID {user_message_uuid}")
                parent_message_uuid = None
            
            # Get conversation information
            conversation_result = self.conversation_service.get_conversation_by_uuid(conversation_original_uuid, user_id)
            if not conversation_result.get("success"):
                logger.error(f"Failed to get conversation {conversation_original_uuid}")
                return {"success": False, "error": "Conversation not found"}
            
            conversation_data = conversation_result.get("data", {})
            conversation_id = conversation_data.get("id")
            
            # Get bot user
            bot_user_obj = self.user_repo.get_user_by_email("bot@midora.ai")
            if not bot_user_obj:
                logger.error("Bot user not found")
                return {"success": False, "error": "Bot user not found"}
            
            # Create AI message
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
            
            # Create query usage record
            output_message_uuid = uuid_service.decode_uuid(ai_message_uuid) if ai_message_uuid else None
            query_usage_result = self.query_usage_service.create_query_usage_record(
                user_id=user_id,
                input_content=user_query,
                output_content=content,
                selected_model=selected_model,
                selected_provider=selected_provider,
                query_category=query_category,
                model_selection_type=model_selection_type,
                input_message_uuid=parent_message_uuid,
                output_message_uuid=output_message_uuid,
                status=STATUS_SUCCESS,
                additional_input_tokens=categorization_input_tokens,
                additional_output_tokens=categorization_output_tokens
            )
            
            if not query_usage_result.get("success"):
                logger.warning(f"Failed to create query usage record: {query_usage_result}")
            
            # Create embeddings for both user message and AI response
            try:
                user_embedding = None
                ai_embedding = None
                
                # Only create embeddings if we have valid IDs
                if parent_message_id is not None and conversation_id is not None:
                    # Create embedding for user message
                    user_embedding = await self.conversation_embedding_service.create_message_embedding(
                        message_id=parent_message_id,
                        conversation_id=conversation_id,
                        content=user_query,
                        content_type="user_message",
                        metadata={
                            "model_selection_type": model_selection_type,
                            "query_category": query_category
                        }
                    )
                    
                    if not user_embedding:
                        logger.warning(f"Failed to create user message embedding for message {parent_message_id}")
                else:
                    logger.warning(f"Skipping user message embedding creation - parent_message_id: {parent_message_id}, conversation_id: {conversation_id}")
                
                if ai_message_id is not None and conversation_id is not None:
                    # Create embedding for AI response
                    ai_embedding = await self.conversation_embedding_service.create_message_embedding(
                        message_id=ai_message_id,
                        conversation_id=conversation_id,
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
                        logger.warning(f"Failed to create AI response embedding for message {ai_message_id}")
                else:
                    logger.warning(f"Skipping AI response embedding creation - ai_message_id: {ai_message_id}, conversation_id: {conversation_id}")
                
            except Exception as e:
                logger.error(f"Failed to create embeddings: {str(e)}")
                # Don't fail the entire operation if embeddings fail
            
            return {
                "success": True,
                "data": {
                    "ai_message": ai_message_data,
                    "query_usage": query_usage_result.get("data") if query_usage_result.get("success") else None,
                    "user_embedding_created": user_embedding is not None,
                    "ai_embedding_created": ai_embedding is not None
                }
            }
            
        except Exception as e:
            logger.error(f"Failed to save AI response with context: {str(e)}")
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
            
            conversation_data = conversation_result.get("data", {})
            conversation_id = conversation_data.get("id")
            
            # Search for relevant context using vector similarity
            relevant_contexts = await self.conversation_embedding_service.search_conversation_context(
                conversation_id=conversation_id,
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
        system_instructions: str = None
    ) -> str:
        """
        Build a context-aware prompt combining recent messages, relevant contexts, and system instructions.
        
        Args:
            user_query: Current user query
            recent_messages: Recent conversation messages
            relevant_contexts: Relevant contexts from vector search
            system_instructions: System instructions (optional)
            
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
            
            # Add relevant context from vector search
            if relevant_contexts:
                context_parts.append("Relevant Context from Previous Conversations:")
                for i, context in enumerate(relevant_contexts, 1):
                    content_type = context.get("content_type", "unknown")
                    content = context.get("content", "")
                    created_at = context.get("created_at", "")
                    
                    context_parts.append(f"{i}. [{content_type}] {content}")
                    if created_at:
                        context_parts.append(f"   (from {created_at})")
                context_parts.append("")
            
            # Add recent conversation history
            if recent_messages:
                context_parts.append("Recent Conversation History:")
                for message in recent_messages[-5:]:  # Limit to last 5 messages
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
            
            # Add current user query
            context_parts.append(f"Current User Query: {user_query}")
            
            return "\n".join(context_parts)
            
        except Exception as e:
            logger.error(f"Failed to build context prompt: {str(e)}")
            return user_query  # Fallback to just the user query

    async def generate_stream(
        self,
        user_query: str,
        user_id: int,
        conversation_uuid: str,
        conversation_original_uuid: str,
        user_message_uuid: str,
        user_message_data: Dict[str, Any],
        ai_model_uuid: str = None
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
            
        Yields:
            SSE formatted stream messages
        """
        try:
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
                    user_message_uuid, user_message_data, ai_model_uuid
                ):
                    yield chunk
            else:
                async for chunk in self._handle_auto_mode(
                    user_query, user_id, conversation_uuid, conversation_original_uuid,
                    user_message_uuid, user_message_data
                ):
                    yield chunk
                    
        except Exception as e:
            logger.exception(f"Streaming error: {str(e)}")
            error_data = {"type": "error", "error": f"Streaming error: {str(e)}"}
            yield f"data: {json.dumps(error_data)}\n\n"

    async def _handle_manual_mode(
        self,
        user_query: str,
        user_id: int,
        conversation_uuid: str,
        conversation_original_uuid: str,
        user_message_uuid: str,
        user_message_data: Dict[str, Any],
        ai_model_uuid: str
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
            top_k=5
        )
        
        # Get recent messages for context
        recent_messages_result = self.message_service.get_messages_by_conversation_uuid(conversation_original_uuid, limit=5)
        recent_messages = recent_messages_result.get("data", []) if recent_messages_result.get("success") else []
        
        # Build context-aware prompt
        context_prompt = await self._build_context_prompt(
            user_query=user_query,
            recent_messages=recent_messages,
            relevant_contexts=relevant_contexts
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
        
        # Save AI response with context and embeddings
        save_result = await self._save_ai_response_with_context(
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

    async def _handle_auto_mode(
        self,
        user_query: str,
        user_id: int,
        conversation_uuid: str,
        conversation_original_uuid: str,
        user_message_uuid: str,
        user_message_data: Dict[str, Any]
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
            top_k=5
        )
        
        # Get recent messages for context
        recent_messages_result = self.message_service.get_messages_by_conversation_uuid(conversation_original_uuid, limit=10)
        recent_messages = recent_messages_result.get("data", []) if recent_messages_result.get("success") else []
        
        # Build context-aware prompt
        context_prompt = await self._build_context_prompt(
            user_query=user_query,
            recent_messages=recent_messages,
            relevant_contexts=relevant_contexts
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
                categorization_input_tokens, categorization_output_tokens
            ):
                yield chunk
            return
        
        if result_type == "low_rank_direct_answer":
            async for chunk in self._handle_low_rank_query(
                result, user_id, conversation_uuid, conversation_original_uuid,
                user_message_uuid, user_message_data, default_provider, default_model, query_category, rank,
                categorization_input_tokens, categorization_output_tokens
            ):
                yield chunk
            return
        
        if result_type == "model_list":
            async for chunk in self._handle_high_rank_query(
                result, user_id, conversation_uuid, conversation_original_uuid,
                user_message_uuid, user_message_data, query_category, rank,
                categorization_input_tokens, categorization_output_tokens
            ):
                yield chunk
            return
        
        if result_type == "fallback":
            async for chunk in self._handle_fallback_query(
                result, user_id, conversation_uuid, conversation_original_uuid,
                user_message_uuid, user_message_data, default_provider, default_model, query_category, rank,
                categorization_input_tokens, categorization_output_tokens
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
            categorization_input_tokens, categorization_output_tokens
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
        categorization_output_tokens: int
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
        categorization_output_tokens: int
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
        
        # Save AI response with context and embeddings
        save_result = await self._save_ai_response_with_context(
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
        categorization_output_tokens: int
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
        
        # Save AI response with context and embeddings
        save_result = await self._save_ai_response_with_context(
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
        categorization_output_tokens: int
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
        
        # Save AI response with context and embeddings
        save_result = await self._save_ai_response_with_context(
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