"""
AI Content Streaming Service
Handles streaming content generation with ranking-based model selection
"""

import logging
import json
import asyncio
from sqlalchemy.orm import Session
from typing import Dict, Any, AsyncGenerator, List, Optional
from app.services.ai_routing_service import AIRoutingService
from app.services.conversation_service import ConversationService
from app.services.message_service import MessageService
from app.services.bot_user_service import BotUserService
from app.services.uuid_service import UUIDService
from app.services.query_usage_service import QueryUsageService
from app.services.ai_status_message_service import AIStatusMessageService
from app.services.query_categorization_service import QueryCategorizationService
from app.services.conversation_embedding_service import ConversationEmbeddingService
from app.services.project_embedding_service import ProjectEmbeddingService
from app.services.project_service import ProjectService
from app.services.vector_database_service import VectorDatabaseService
from app.repositories.user_repository import UserRepository
from app.models.query_usage import STATUS_SUCCESS, STATUS_FAILURE, STATUS_DECLINED
from app.utils.response_handler import make_json_serializable
from app.schemas.message import MessageResponse
from app.services.uuid_service import uuid_service
from app.services.file_write.file_write_service import FileWriteService
from app.repositories.file_repository import FileRepository
from app.repositories.message_file_repository import MessageFileRepository
from app.core.config import settings
from app.constants.prompts import build_file_export_system_prompt, build_local_llm_prompt
from app.constants.file_content_tags import FILE_START_TAG, FILE_END_TAG
from app.services.local_llm_service import LocalLLMService
from app.services.embedding_background_service import EmbeddingBackgroundService
from fastapi import BackgroundTasks
import time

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
        self.project_embedding_service = ProjectEmbeddingService(db)
        self.project_service = ProjectService(db)
        self.vector_db_service = VectorDatabaseService()
        self.user_repo = UserRepository(db)
        self.file_write_service = FileWriteService(db)
        self.file_repository = FileRepository(db)
        self.message_file_repository = MessageFileRepository(db)
        self.local_llm_response_content = ""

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
        parent_message_id: int = None,
        output_file_format: str = None,
        engaging_message: str = None,
        parsed_file_content: Dict[str, Any] = None,
        selected_model_uuid: Optional[str] = None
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
            
            if parsed_file_content and parsed_file_content.get("has_file_tags"):
                parsed_content = parsed_file_content
            else:
                parsed_content = self._parse_file_content_tags(content)
            
            if parsed_content.get("has_file_tags"):
                file_content_for_file = parsed_content.get("file_content", "")
                before_file = parsed_content.get("before_file_start", "")
                after_file = parsed_content.get("after_file_end", "")
                
                message_content_parts = []
                if engaging_message:
                    message_content_parts.append(engaging_message)
                if before_file:
                    message_content_parts.append(before_file)
                if file_content_for_file:
                    message_content_parts.append(file_content_for_file)
                if after_file:
                    message_content_parts.append(after_file)
                
                message_content = "\n\n".join(message_content_parts)
            else:
                file_content_for_file = content
                message_content = engaging_message + "\n\n" + content if engaging_message else content
            
            file_info = None
            
            if output_file_format:
                valid_formats = [
                    'pdf', 'docx', 'xlsx', 'xls', 'txt', 'csv', 'ppt', 'pptx', 'md',
                    'py', 'python', 'js', 'javascript', 'jsx', 'ts', 'typescript', 'tsx',
                    'java', 'cpp', 'c++', 'c', 'cs', 'csharp', 'go', 'golang', 'rs', 'rust',
                    'php', 'rb', 'ruby', 'swift', 'kt', 'kotlin', 'html', 'htm', 'css',
                    'sql', 'sh', 'bash', 'yaml', 'yml', 'json', 'xml'
                ]
                if output_file_format.lower() in valid_formats:
                    temp_content = message_content if parsed_content.get("has_file_tags") else content
                    temp_message_result = self.message_service.create_message(
                        content=temp_content,
                        sender_id=bot_user_obj.id,
                        conversation_uuid=conversation_original_uuid,
                        parent_message_id=parent_message_id
                    )
                    
                    if not temp_message_result.get("success"):
                        logger.error(f"Failed to create AI message: {temp_message_result}")
                        return {"success": False, "error": "Failed to create AI message"}
                    
                    temp_message_data = temp_message_result.get("data", {})
                    temp_message_id = temp_message_data.get("id")
                    temp_message_uuid = temp_message_data.get("uuid")
                    
                    if parsed_content.get("has_file_tags") and file_content_for_file:
                        file_result = await self._generate_and_save_file(
                            content=file_content_for_file,
                            file_format=output_file_format.lower(),
                            user_id=user_id,
                            ai_message_uuid=temp_message_uuid,
                            ai_message_id=temp_message_id
                        )
                    else:
                        file_result = await self._generate_and_save_file(
                            content=file_content_for_file,
                            file_format=output_file_format.lower(),
                            user_id=user_id,
                            ai_message_uuid=temp_message_uuid,
                            ai_message_id=temp_message_id
                        )
                    
                    if file_result.get("success"):
                        file_info = file_result.get("data", {})
                        filename = file_info.get("filename", "generated_file")
                        download_url = file_info.get("download_url", "")
                        
                        file_message = f"\n\n📎 **File Generated**: Your file has been created successfully!\n\n**[Download {filename}]({download_url})**\n\nClick the filename above to download your file."
                        if parsed_content.get("has_file_tags"):
                            message_content = message_content + file_message
                        else:
                            message_content = content + file_message
                        
                        decoded_message_uuid = temp_message_data.get("uuid")
                        update_result = self.message_service.update_message(
                            message_uuid=decoded_message_uuid,
                            content=message_content,
                            user_id=bot_user_obj.id
                        )
                        
                        if not update_result.get("success"):
                            logger.warning(f"Failed to update message with file info: {update_result.get('error')}")
                            ai_message_data = temp_message_data
                            ai_message_id = temp_message_id
                            ai_message_uuid = temp_message_data.get("encoded_uuid")
                        else:
                            updated_data = update_result.get("data", {})
                            ai_message_data = updated_data.copy()
                            ai_message_data["encoded_uuid"] = temp_message_data.get("encoded_uuid")
                            ai_message_id = updated_data.get("id", temp_message_id)
                            ai_message_uuid = temp_message_data.get("encoded_uuid")
                        
                        ai_message_result = temp_message_result
                    else:
                        logger.warning(f"File generation failed: {file_result.get('error')}")
                        error_message = f"\n\n⚠️ Note: File generation failed. The requested format '{output_file_format}' is not supported or there was an error generating the file."
                        if parsed_content.get("has_file_tags"):
                            message_content = message_content + error_message
                        else:
                            message_content = content + error_message
                        
                        decoded_message_uuid = temp_message_data.get("uuid")
                        update_result = self.message_service.update_message(
                            message_uuid=decoded_message_uuid,
                            content=message_content,
                            user_id=bot_user_obj.id
                        )
                        
                        if not update_result.get("success"):
                            logger.warning(f"Failed to update message with error info: {update_result.get('error')}")
                            ai_message_data = temp_message_data
                            ai_message_id = temp_message_id
                            ai_message_uuid = temp_message_data.get("encoded_uuid")
                        else:
                            updated_data = update_result.get("data", {})
                            ai_message_data = updated_data.copy()
                            ai_message_data["encoded_uuid"] = temp_message_data.get("encoded_uuid")
                            ai_message_id = updated_data.get("id", temp_message_id)
                            ai_message_uuid = temp_message_data.get("encoded_uuid")
                        
                        ai_message_result = temp_message_result
                else:
                    error_message = f"\n\n⚠️ Note: The requested file format '{output_file_format}' is not supported. Supported formats: {', '.join(valid_formats)}."
                    if parsed_content.get("has_file_tags"):
                        final_message_content = message_content + error_message
                    else:
                        final_message_content = content + error_message
                    
                    ai_message_result = self.message_service.create_message(
                        content=final_message_content,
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
            else:
                ai_message_result = self.message_service.create_message(
                    content=message_content,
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
                selected_model_uuid=selected_model_uuid,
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
            
            additional_message = None
            if output_file_format:
                if file_info:
                    filename = file_info.get("filename", "generated_file")
                    download_url = file_info.get("download_url", "")
                    additional_message = f"\n\n📎 **File Generated**: Your file has been created successfully!\n\n**[Download {filename}]({download_url})**\n\nClick the filename above to download your file."
                else:
                    saved_content = ai_message_data.get("content", "")
                    if saved_content and saved_content != content:
                        if content in saved_content:
                            additional_message = saved_content[len(content):]
                        elif "⚠️ Note:" in saved_content:
                            error_start = saved_content.find("⚠️")
                            if error_start > 0:
                                additional_message = saved_content[error_start - 2:]
            
            return {
                "success": True,
                "data": {
                    "ai_message": ai_message_data,
                    "query_usage": query_usage_result.get("data") if query_usage_result.get("success") else None,
                    "parent_message_uuid": parent_message_uuid,
                    "ai_message_uuid": ai_message_uuid,
                    "file_info": file_info,
                    "additional_message": additional_message
                }
            }
            
        except Exception as e:
            logger.error(f"Failed to save to database: {str(e)}")
            return {"success": False, "error": str(e)}

    async def _generate_and_save_file(
        self,
        content: str,
        file_format: str,
        user_id: int,
        ai_message_uuid: str,
        ai_message_id: int
    ) -> Dict[str, Any]:
        """
        Generate a file from content and link it to the AI message.
        
        Args:
            content: AI-generated content (markdown format)
            file_format: File format (pdf, docx, xlsx, etc.)
            user_id: ID of the user
            ai_message_uuid: UUID of the AI message
            ai_message_id: ID of the AI message
            
        Returns:
            Dict containing file information or error response
        """
        try:
            base_filename = f"generated_{ai_message_uuid[:8]}"
            
            write_result = await self.file_write_service.write_content_to_file(
                content=content,
                file_format=file_format,
                base_filename=base_filename
            )
            
            if not write_result.get("success"):
                logger.error(f"Failed to generate file: {write_result.get('error_message')}")
                return write_result
            
            file_data = write_result.get("data", {})
            
            file_record_data = {
                "filename": file_data.get("filename"),
                "file_extension": file_data.get("file_extension"),
                "file_type": file_data.get("file_type"),
                "file_size": file_data.get("file_size"),
                "file_path": file_data.get("file_path"),
                "storage_type": file_data.get("storage_type"),
                "user_id": user_id
            }
            
            file_record_result = self.file_repository.create_file(file_record_data)
            if not file_record_result.get("success"):
                logger.error(f"Failed to create file record: {file_record_result.get('error_message')}")
                return file_record_result
            
            file_record = file_record_result.get("data", {})
            file_id = file_record.get("id")
            file_encoded_uuid = file_record.get("encoded_uuid")
            
            link_result = self.message_file_repository.create_message_file(
                message_id=ai_message_id,
                file_id=file_id
            )
            
            if not link_result.get("success"):
                logger.error(f"Failed to link file with message: {link_result.get('error_message')}")
                return link_result
            
            download_url = f"{settings.app_url}/api/v1/files/download/{file_encoded_uuid}"
            return {
                "success": True,
                "data": {
                    "file_uuid": file_encoded_uuid,
                    "filename": file_data.get("filename"),
                    "download_url": download_url,
                    "file_size": file_data.get("file_size")
                }
            }
            
        except Exception as e:
            logger.error(f"Failed to generate and save file: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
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
            conversation_result = self.conversation_service.get_conversation_by_uuid(conversation_original_uuid, user_id)
            if not conversation_result.get("success"):
                logger.warning(f"Failed to get conversation {conversation_original_uuid} for context retrieval")
                return []
            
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
    
    async def _retrieve_project_context(
        self,
        project_uuid: str,
        user_query: str,
        user_id: int,
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Retrieve relevant context from project files and project conversations using vector similarity.
        
        Args:
            project_uuid: Original project UUID
            user_query: User query to search for similar context
            user_id: ID of the user requesting access
            top_k: Number of relevant contexts to retrieve per source (files and conversations)
            
        Returns:
            List of relevant context dictionaries from both project files and conversations
        """
        try:
            project_result = self.project_service.get_project_by_uuid(project_uuid, user_id)
            if not project_result.get("success"):
                logger.warning(f"Failed to get project {project_uuid} for context retrieval")
                return []
            
            all_contexts = []
            
            # Retrieve contexts from project files
            file_contexts = await self.project_embedding_service.search_project_context(
                project_uuid=project_uuid,
                query=user_query,
                top_k=top_k
            )
            all_contexts.extend(file_contexts)
            
            # Retrieve project conversations
            conversations_result = self.project_service.get_project_conversations(
                project_uuid=project_uuid,
                user_id=user_id,
                page=1,
                per_page=50  # Get up to 50 conversations to search
            )
            
            if conversations_result.get("success"):
                conversations_data = conversations_result.get("data", {}).get("items", [])
                
                # Retrieve contexts from each project conversation
                for conv_data in conversations_data:
                    conv_original_uuid = conv_data.get("uuid")
                    if not conv_original_uuid:
                        continue
                    
                    try:
                        # Search for relevant contexts in this conversation
                        conv_contexts = await self.conversation_embedding_service.search_conversation_context(
                            conversation_uuid=conv_original_uuid,
                            query=user_query,
                            top_k=top_k
                        )
                        
                        # Add metadata to indicate these are from project conversations
                        for ctx in conv_contexts:
                            ctx["source"] = "project_conversation"
                            ctx["conversation_uuid"] = conv_original_uuid
                            ctx["conversation_name"] = conv_data.get("name", "Unknown")
                        
                        all_contexts.extend(conv_contexts)
                        
                    except ValueError:
                        logger.warning(f"Failed to decode conversation UUID {conv_original_uuid}")
                        continue
                    except Exception as e:
                        logger.warning(f"Failed to retrieve context from conversation {conv_original_uuid}: {str(e)}")
                        continue
            
            # Mark file contexts with source
            for ctx in file_contexts:
                if "source" not in ctx:
                    ctx["source"] = "project_file"
            
            logger.info(f"Retrieved {len(file_contexts)} contexts from project files and {len(all_contexts) - len(file_contexts)} contexts from project conversations for query")
            
            return all_contexts
            
        except Exception as e:
            logger.error(f"Failed to retrieve project context: {str(e)}")
            return []
    
    def _filter_similar_contexts(
        self,
        contexts: List[Dict[str, Any]],
        user_query: str
    ) -> List[Dict[str, Any]]:
        """
        Filter out contexts that are too similar to the current query.
        
        Args:
            contexts: List of context dictionaries
            user_query: Current user query
            
        Returns:
            Filtered list of contexts
        """
        filtered_contexts = []
        filtered_count = 0
        
        for context in contexts:
            context_content = context.get("content", "")
            if not self._is_similar_query(context_content, user_query):
                filtered_contexts.append(context)
            else:
                filtered_count += 1
                logger.debug(f"Filtered out similar context: '{context_content[:50]}...' (similar to current query)")
        
        if filtered_count > 0:
            logger.info(f"Filtered out {filtered_count} contexts that were too similar to current query")
        
        return filtered_contexts
    
    def _format_context_section(
        self,
        contexts: List[Dict[str, Any]],
        context_type: str,
        start_index: int = 1
    ) -> List[str]:
        """
        Format contexts into readable text sections.
        
        Args:
            contexts: List of context dictionaries
            context_type: Type of context section (e.g., "User", "Assistant", "Project")
            start_index: Starting index for numbering
            
        Returns:
            List of formatted context strings
        """
        formatted = []
        for i, context in enumerate(contexts, start_index):
            content = context.get("content", "")
            created_at = context.get("created_at", "")
            formatted.append(f"{i}. {context_type}: {content}")
            if created_at:
                formatted.append(f"   (from {created_at})")
        return formatted

    async def _collect_all_context_chunks(
        self,
        recent_messages: List[Dict[str, Any]],
        conversation_contexts: List[Dict[str, Any]] = None,
        project_contexts: List[Dict[str, Any]] = None,
        file_contents: List[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Collect all context chunks with metadata for vector similarity search.
        
        Args:
            recent_messages: Recent conversation messages
            conversation_contexts: Relevant contexts from conversation vector search
            project_contexts: Relevant contexts from project vector search
            file_contents: List of file contents with metadata
            
        Returns:
            List of context chunks with metadata
        """
        chunks = []
        
        bot_user_obj = self.user_repo.get_user_by_email("bot@midora.ai")
        bot_user_id = bot_user_obj.id if bot_user_obj else None
        
        # Collect project contexts
        if project_contexts:
            filtered_project_contexts = self._filter_similar_contexts(project_contexts, "")
            for context in filtered_project_contexts:
                content = context.get("content", "")
                if content and content.strip():
                    chunks.append({
                        "content": content,
                        "type": "project_file",
                        "metadata": {
                            "created_at": context.get("created_at", ""),
                            "file_id": context.get("file_id"),
                            "source": context.get("source", "project_file")
                        }
                    })
        
        # Collect conversation contexts
        if conversation_contexts:
            filtered_conversation_contexts = self._filter_similar_contexts(conversation_contexts, "")
            for context in filtered_conversation_contexts:
                content = context.get("content", "")

                if content and content.strip():
                    chunks.append({
                        "content": content,
                        "type": context.get("content_type", "conversation"),
                        "metadata": {
                            "created_at": context.get("created_at", ""),
                            "source": "conversation"
                        }
                    })
        
        # Collect recent messages
        if recent_messages:
            for message in reversed(recent_messages):
                sender_id = message.get("sender_id")
                if bot_user_id is not None:
                    sender_type = "Assistant" if sender_id == bot_user_id else "User"
                else:
                    sender_type = "Assistant" if sender_id == 1 else "User"
                
                content = message.get("content", "")
                if content and content.strip():
                    chunks.append({
                        "content": content,
                        "type": f"recent_{sender_type.lower()}",
                        "metadata": {
                            "sender_type": sender_type,
                            "source": "recent_messages"
                        }
                    })
        
        # Collect file contents
        if file_contents:
            for file_content in file_contents:
                if file_content.get("success") or "content" in file_content:
                    filename = file_content.get("filename", "unknown")
                    content_type = file_content.get("content_type", "unknown")
                    content = file_content.get("content", "")
                    
                    if content and content.strip():
                        chunks.append({
                            "content": content,
                            "type": "file_attachment",
                            "metadata": {
                                "filename": filename,
                                "content_type": content_type,
                                "source": "attached_files"
                            }
                        })
        
        return chunks
    
    async def _select_relevant_chunks(
        self,
        chunks: List[Dict[str, Any]],
        user_query: str,
        max_chunks: int = 10,
        max_process: int = 30
    ) -> List[Dict[str, Any]]:
        """
        Select the most relevant chunks using vector similarity search.
        
        Args:
            chunks: List of context chunks
            user_query: User query to match against
            max_chunks: Maximum number of chunks to return
            max_process: Maximum number of chunks to process (for performance)
            
        Returns:
            List of most relevant chunks sorted by relevance
        """
        if not chunks or not user_query:
            return chunks[:max_chunks] if chunks else []
        
        # Limit the number of chunks to process for performance
        chunks_to_process = chunks[:max_process] if len(chunks) > max_process else chunks
        
        try:
            # Generate embedding for user query
            query_embedding = await self.vector_db_service.generate_embedding(user_query)
            
            # Generate embeddings for chunks and calculate similarity
            chunk_scores = []
            embedding_contents = []
            for chunk in chunks_to_process:
                chunk_content = chunk.get("content", "")
                if not chunk_content or not chunk_content.strip():
                    continue
                
                # Truncate very long chunks for embedding computation only (preserve original for result)
                embedding_content = chunk_content[:2000] if len(chunk_content) > 2000 else chunk_content
                embedding_contents.append(embedding_content)
            try:
                chunk_embeddings = await self.vector_db_service.generate_embedding(embedding_contents)
                for i, chunk_embedding in enumerate(chunk_embeddings):
                    similarity = self._cosine_similarity(query_embedding, chunk_embedding)
                    chunk_scores.append({
                        "chunk": chunks_to_process[i],
                        "similarity": similarity
                    })
            except Exception as e:
                logger.warning(f"Failed to generate embedding for chunk: {str(e)}")
                # Include chunk with low similarity if embedding fails
                chunk_scores.append({
                    "chunk": chunks_to_process[i],
                    "similarity": 0.0
                })
            
            # Sort by similarity (descending) and select top chunks
            chunk_scores.sort(key=lambda x: x["similarity"], reverse=True)
            selected_chunks = [item["chunk"] for item in chunk_scores[:max_chunks]]
            
            logger.debug(f"Selected {len(selected_chunks)} most relevant chunks from {len(chunks_to_process)} processed chunks (out of {len(chunks)} total)")
            return selected_chunks
            
        except Exception as e:
            logger.error(f"Failed to select relevant chunks using vector similarity: {str(e)}")
            # Fallback: return first max_chunks chunks
            return chunks[:max_chunks]
    
    def _cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """
        Calculate cosine similarity between two vectors.
        
        Args:
            vec1: First vector
            vec2: Second vector
            
        Returns:
            Cosine similarity score between 0 and 1
        """
        try:
            if len(vec1) != len(vec2):
                logger.warning(f"Vector length mismatch: {len(vec1)} vs {len(vec2)}")
                return 0.0
            
            # Calculate dot product
            dot_product = sum(a * b for a, b in zip(vec1, vec2))
            
            # Calculate norms
            norm1 = sum(a * a for a in vec1) ** 0.5
            norm2 = sum(b * b for b in vec2) ** 0.5
            
            if norm1 == 0 or norm2 == 0:
                return 0.0
            
            similarity = dot_product / (norm1 * norm2)
            return float(similarity)
        except Exception as e:
            logger.warning(f"Failed to calculate cosine similarity: {str(e)}")
            return 0.0
    
    async def _build_context_prompt(
        self,
        user_query: str,
        recent_messages: List[Dict[str, Any]],
        conversation_contexts: List[Dict[str, Any]] = None,
        project_contexts: List[Dict[str, Any]] = None,
        system_instructions: str = None,
        file_contents: List[Dict[str, Any]] = None
    ) -> str:
        """
        Build a context-aware prompt by collecting all contexts and selecting the most relevant ones using vector similarity.
        
        Args:
            user_query: Current user query
            recent_messages: Recent conversation messages (excluding current query)
            conversation_contexts: Relevant contexts from conversation vector search (optional)
            project_contexts: Relevant contexts from project vector search (optional)
            system_instructions: System instructions (optional)
            file_contents: List of file contents with metadata (optional)
            
        Returns:
            Formatted context prompt with only the most relevant contexts
        """
        try:
            context_parts = []
            
            # Always include system instructions if provided
            if system_instructions:
                context_parts.append(f"System Instructions:\n{system_instructions}\n")
            
            print("---------start collect all context chunks--------")
            start_time = time.time()
            # Collect all context chunks
            all_chunks = await self._collect_all_context_chunks(
                recent_messages=recent_messages,
                conversation_contexts=conversation_contexts,
                project_contexts=project_contexts,
                file_contents=file_contents
            )
            end_time = time.time()
            print("----------------------------------time taken for collect all context chunks----------------------------------", end_time - start_time)
            print("---------start select most relevant chunks--------")
            start_time = time.time()
            # Select most relevant chunks using vector similarity
            relevant_chunks = await self._select_relevant_chunks(
                chunks=all_chunks,
                user_query=user_query,
                max_chunks=10
            )
            end_time = time.time()
            print("----------------------------------time taken for select most relevant chunks----------------------------------", end_time - start_time)

            # Group chunks by type for better formatting
            project_chunks = [c for c in relevant_chunks if c.get("type") == "project_file"]
            conversation_chunks = [c for c in relevant_chunks if c.get("type") in ["user_message", "file_attachment", "ai_response"]]
            recent_chunks = [c for c in relevant_chunks if c.get("type", "").startswith("recent_")]
            file_chunks = [c for c in relevant_chunks if c.get("type") == "file_attachment" and c.get("metadata", {}).get("source") == "attached_files"]
            
            # Format project contexts
            if project_chunks:
                context_parts.append("Relevant Context from Project Files:")
                for i, chunk in enumerate(project_chunks[:5], 1):
                    content = chunk.get("content", "")
                    metadata = chunk.get("metadata", {})
                    context_parts.append(f"{i}. Project File Content: {content}...")
                    if metadata.get("created_at"):
                        context_parts.append(f"   (from {metadata.get('created_at')})")
                context_parts.append("")
            
            # Format conversation contexts
            if conversation_chunks:
                context_parts.append("Relevant Context from Previous Conversations:")
                for i, chunk in enumerate(conversation_chunks[:5], 1):
                    content = chunk.get("content", "")
                    content_type = chunk.get("type", "unknown")
                    sender_type = "User" if content_type in ["user_message", "file_attachment"] else "Assistant"
                    context_parts.append(f"{i}. {sender_type}: {content}...")
                context_parts.append("")
            
            # Format recent messages (limit to most recent 3-4)
            if recent_chunks:
                context_parts.append("Recent Conversation History:")
                bot_user_obj = self.user_repo.get_user_by_email("bot@midora.ai")
                bot_user_id = bot_user_obj.id if bot_user_obj else None
                
                for chunk in recent_chunks[:4]:
                    content = chunk.get("content", "")
                    metadata = chunk.get("metadata", {})
                    sender_type = metadata.get("sender_type", "User")
                    context_parts.append(f"{sender_type}: {content}...")
                context_parts.append("")
            
            # Format file contents
            if file_chunks:
                context_parts.append("Attached Files:")
                for i, chunk in enumerate(file_chunks, 1):
                    content = chunk.get("content", "")
                    metadata = chunk.get("metadata", {})
                    filename = metadata.get("filename", f"File {i}")
                    content_type = metadata.get("content_type", "unknown")
                    
                    if content and content.strip():
                        context_parts.append(f"{i}. {filename} ({content_type}):")
                        context_parts.append(f"   {content}...")
                    else:
                        context_parts.append(f"{i}. {filename} ({content_type}): [No readable content]")
                context_parts.append("")
            
            context_parts.append(f"Current User Query: {user_query}")
            
            total_chunks = len(relevant_chunks)
            logger.debug(f"Context built with {total_chunks} relevant chunks selected from {len(all_chunks)} total chunks")
            
            return "\n".join(context_parts)
            
        except Exception as e:
            logger.error(f"Failed to build context prompt: {str(e)}")
            # Fallback to simple query if context building fails
            return user_query
    
    
    def _create_streaming_parser(self):
        """
        Create a streaming parser for handling FileStart/FileEnd tags during streaming.
        Handles cases where tags are split across multiple chunks by accumulating
        all content and parsing at the end.
        
        Returns:
            Dict containing parser state and methods
        """
        # Accumulate all chunks for parsing at the end (handles split tags)
        accumulated_content = ""
        # Buffer to hold chunks until we can safely detect complete tags
        streaming_buffer = ""
        # Maximum tag length to determine buffer size for tag detection
        max_tag_length = max(len(FILE_START_TAG), len(FILE_END_TAG))
        
        def add_chunk(chunk: str) -> None:
            """
            Add a chunk to the accumulated content for final parsing.
            
            Args:
                chunk: Content chunk to add
            """
            nonlocal accumulated_content
            accumulated_content += chunk
        
        def process_chunk_for_streaming(chunk: str) -> str:
            """
            Process a chunk for real-time streaming, maintaining a buffer
            to detect split tags. Filters out tags before yielding.
            
            Args:
                chunk: Content chunk to process
                
            Returns:
                Content to yield (with tags filtered out)
            """
            nonlocal streaming_buffer
            
            # Add chunk to streaming buffer
            streaming_buffer += chunk
            
            # Content to yield (without tags)
            content_to_yield = ""
            
            # Process buffer to find and filter tags
            # We need to check for tags that might be split across chunks
            # Keep a buffer large enough to detect split tags
            while True:
                # If buffer is too small, wait for more content
                if len(streaming_buffer) < max_tag_length:
                    break
                
                # Check if buffer starts with a complete tag
                if streaming_buffer.startswith(FILE_START_TAG):
                    # Remove tag from buffer, don't yield it
                    streaming_buffer = streaming_buffer[len(FILE_START_TAG):]
                    continue
                elif streaming_buffer.startswith(FILE_END_TAG):
                    # Remove tag from buffer, don't yield it
                    streaming_buffer = streaming_buffer[len(FILE_END_TAG):]
                    continue
                
                # Check if first character(s) could be start of a split tag
                # Look for potential tag start at beginning of buffer
                could_be_tag_start = False
                buffer_len = len(streaming_buffer)
                for tag in [FILE_START_TAG, FILE_END_TAG]:
                    if buffer_len <= len(tag):
                        # Check if buffer is a prefix of a tag
                        if streaming_buffer == tag[:buffer_len]:
                            # Buffer content matches start of a tag, might be split
                            could_be_tag_start = True
                            break
                
                if could_be_tag_start:
                    # Might be a split tag, keep in buffer and wait for more content
                    break
                
                # Safe to yield first character
                content_to_yield += streaming_buffer[0]
                streaming_buffer = streaming_buffer[1:]
            
            return content_to_yield
        
        def flush_streaming_buffer() -> str:
            """
            Flush remaining streaming buffer content after streaming completes.
            Filters out any tags that might remain.
            
            Returns:
                Remaining content to yield (with tags filtered out)
            """
            nonlocal streaming_buffer
            
            # Check if remaining buffer starts with a tag
            if streaming_buffer.startswith(FILE_START_TAG):
                streaming_buffer = streaming_buffer[len(FILE_START_TAG):]
            elif streaming_buffer.startswith(FILE_END_TAG):
                streaming_buffer = streaming_buffer[len(FILE_END_TAG):]
            
            # Also check for partial tags (in case stream ended mid-tag)
            # Remove any characters that look like tag parts
            remaining = ""
            i = 0
            while i < len(streaming_buffer):
                # Check if from this position, we have a potential tag start
                if streaming_buffer[i:].startswith("<File"):
                    # Skip characters that are part of a tag
                    # Check how many characters match
                    if streaming_buffer[i:].startswith(FILE_START_TAG[:min(len(streaming_buffer[i:]), len(FILE_START_TAG))]):
                        # Skip potential tag
                        i += len(streaming_buffer[i:]) if len(streaming_buffer[i:]) < len(FILE_START_TAG) else len(FILE_START_TAG)
                        continue
                    elif streaming_buffer[i:].startswith(FILE_END_TAG[:min(len(streaming_buffer[i:]), len(FILE_END_TAG))]):
                        # Skip potential tag
                        i += len(streaming_buffer[i:]) if len(streaming_buffer[i:]) < len(FILE_END_TAG) else len(FILE_END_TAG)
                        continue
                
                remaining += streaming_buffer[i]
                i += 1
            
            streaming_buffer = ""
            return remaining
        
        def get_parsed_content() -> Dict[str, Any]:
            """
            Get the final parsed content after streaming is complete.
            Parses the full accumulated content to handle split tags correctly.
            
            Returns:
                Dict containing parsed content parts
            """
            nonlocal accumulated_content
            
            # Parse the full accumulated content (handles split tags)
            parsed = self._parse_file_content_tags(accumulated_content)
            
            return parsed
        
        return {
            "add_chunk": add_chunk,
            "process_chunk_for_streaming": process_chunk_for_streaming,
            "flush_streaming_buffer": flush_streaming_buffer,
            "get_parsed_content": get_parsed_content
        }
    
    def _parse_file_content_tags(self, content: str) -> Dict[str, Any]:
        """
        Parse content to extract file content between FileStart and FileEnd tags.
        
        Args:
            content: Full content string that may contain FileStart/FileEnd tags
            
        Returns:
            Dict containing:
                - before_file_start: Content before <FileStart> tag
                - file_content: Content between <FileStart> and <FileEnd> tags
                - after_file_end: Content after <FileEnd> tag
                - has_file_tags: Boolean indicating if tags were found
        """
        has_file_tags = FILE_START_TAG in content or FILE_END_TAG in content
        
        if not has_file_tags:
            return {
                "before_file_start": content,
                "file_content": "",
                "after_file_end": "",
                "has_file_tags": False
            }
        
        file_start_index = content.find(FILE_START_TAG)
        file_end_index = content.find(FILE_END_TAG)
        
        if file_start_index == -1:
            file_content = ""
            before_file_start = content
            after_file_end = ""
        elif file_end_index == -1:
            file_content = content[file_start_index + len(FILE_START_TAG):].strip()
            before_file_start = content[:file_start_index].strip()
            after_file_end = ""
        else:
            before_file_start = content[:file_start_index].strip()
            file_content = content[file_start_index + len(FILE_START_TAG):file_end_index].strip()
            after_file_end = content[file_end_index + len(FILE_END_TAG):].strip()
        
        return {
            "before_file_start": before_file_start,
            "file_content": file_content,
            "after_file_end": after_file_end,
            "has_file_tags": True
        }
    
    async def _stream_content_with_parser(
        self,
        content: str,
        streaming_parser: Dict[str, Any] = None
    ) -> AsyncGenerator[str, None]:
        """
        Stream content with optional file tag parsing and filtering.
        
        Args:
            content: Content to stream
            streaming_parser: Optional streaming parser for file tag handling
            
        Yields:
            SSE formatted content chunks
        """
        if streaming_parser:
            for i in range(0, len(content), 50):
                chunk = content[i:i+50]
                content_to_yield = streaming_parser["process_chunk_for_streaming"](chunk)
                if content_to_yield:
                    chunk_data = {"type": "content", "chunk": content_to_yield}
                    yield f"data: {json.dumps(chunk_data)}\n\n"
                    streaming_parser["add_chunk"](chunk)
                await asyncio.sleep(0.01)
            
            remaining_content = streaming_parser["flush_streaming_buffer"]()
            if remaining_content:
                chunk_data = {"type": "content", "chunk": remaining_content}
                yield f"data: {json.dumps(chunk_data)}\n\n"
        else:
            for i in range(0, len(content), 50):
                chunk = content[i:i+50]
                chunk_data = {"type": "content", "chunk": chunk}
                yield f"data: {json.dumps(chunk_data)}\n\n"
                await asyncio.sleep(0.01)
    
    async def _stream_additional_message(
        self,
        additional_message: str
    ) -> AsyncGenerator[str, None]:
        """
        Stream additional message word by word.
        
        Args:
            additional_message: Additional message to stream
            
        Yields:
            SSE formatted content chunks
        """
        if not additional_message:
            return
        
        words = additional_message.split()
        for word in words:
            if word:
                chunk_data = {"type": "content", "chunk": word + " "}
                yield f"data: {json.dumps(chunk_data)}\n\n"
                await asyncio.sleep(0.02)
    
    async def _finalize_stream_with_save(
        self,
        full_content: str,
        parsed_file_content: Dict[str, Any],
        user_query: str,
        user_id: int,
        conversation_original_uuid: str,
        user_message_uuid: str,
        selected_model: str,
        selected_provider: str,
        query_category: str,
        rank: int,
        model_selection_type: int,
        categorization_input_tokens: int,
        categorization_output_tokens: int,
        output_file_format: str,
        engaging_message: str,
        file_contents: List[Dict[str, Any]],
        skip_file_embedding: bool,
        conversation_uuid: str,
        background_tasks: BackgroundTasks = None,
        selected_model_uuid: Optional[str] = None
    ) -> AsyncGenerator[str, None]:
        """
        Save content to database and vector DB, then yield completion message.
        
        Args:
            full_content: Full content to save
            parsed_file_content: Parsed file content (if file tags present)
            user_query: Original user query
            user_id: User ID
            conversation_original_uuid: Original conversation UUID
            user_message_uuid: User message UUID
            selected_model: Selected AI model
            selected_provider: Selected AI provider
            query_category: Query category
            rank: Complexity rank
            model_selection_type: Model selection type (0=auto, 1=manual)
            categorization_input_tokens: Input tokens from categorization
            categorization_output_tokens: Output tokens from categorization
            output_file_format: Output file format (if applicable)
            engaging_message: Engaging message (if applicable)
            file_contents: List of file contents
            skip_file_embedding: Whether to skip file embeddings
            conversation_uuid: Encoded conversation UUID
            
        Yields:
            SSE formatted completion message
        """
        save_result = await self._save_to_database(
            content=full_content,
            parsed_file_content=parsed_file_content if parsed_file_content and parsed_file_content.get("has_file_tags") else None,
            user_id=user_id,
            conversation_original_uuid=conversation_original_uuid,
            user_message_uuid=user_message_uuid,
            user_query=user_query,
            selected_model=selected_model,
            selected_provider=selected_provider,
            query_category=query_category,
            model_selection_type=model_selection_type,
            categorization_input_tokens=categorization_input_tokens,
            categorization_output_tokens=categorization_output_tokens,
            output_file_format=output_file_format,
            engaging_message=engaging_message,
            selected_model_uuid=selected_model_uuid
        )
        
        if save_result.get("success"):
            additional_message = save_result.get("data", {}).get("additional_message")
            if additional_message:
                async for chunk in self._stream_additional_message(additional_message):
                    yield chunk
        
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
        
        if save_result.get("success") and background_tasks:
            vector_content = full_content
            if parsed_file_content and parsed_file_content.get("has_file_tags"):
                vector_content = parsed_file_content.get("before_file_start", "") + \
                               parsed_file_content.get("file_content", "") + \
                               parsed_file_content.get("after_file_end", "")
            
            background_tasks.add_task(
                EmbeddingBackgroundService.save_to_vector_db,
                content=vector_content,
                user_query=user_query,
                conversation_original_uuid=conversation_original_uuid,
                parent_message_uuid=save_result.get("data", {}).get("parent_message_uuid"),
                ai_message_uuid=save_result.get("data", {}).get("ai_message_uuid"),
                selected_model=selected_model,
                selected_provider=selected_provider,
                query_category=query_category,
                model_selection_type=model_selection_type,
                file_contents=file_contents,
                skip_file_embedding=skip_file_embedding
            )
    
    def _get_content_from_result(
        self,
        result: Dict[str, Any],
        streaming_parser: Dict[str, Any] = None
    ) -> tuple[str, Dict[str, Any]]:
        """
        Extract and parse content from result, handling file tags if present.
        
        Args:
            result: Result dictionary
            streaming_parser: Optional streaming parser for file tag handling
            
        Returns:
            Tuple of (content, parsed_file_content)
        """
        content = result.get("ai_message", result.get("content", ""))
        parsed_file_content = None
        
        if content and streaming_parser:
            parsed_file_content = streaming_parser["get_parsed_content"]()
            if parsed_file_content.get("has_file_tags"):
                content = parsed_file_content.get("before_file_start", "") + \
                         parsed_file_content.get("file_content", "") + \
                         parsed_file_content.get("after_file_end", "")
        elif content:
            parsed_file_content = self._parse_file_content_tags(content)
            if parsed_file_content.get("has_file_tags"):
                content = parsed_file_content.get("before_file_start", "") + \
                         parsed_file_content.get("file_content", "") + \
                         parsed_file_content.get("after_file_end", "")
        
        return content, parsed_file_content
    
    def _build_chat_context_for_categorization(
        self,
        recent_messages: List[Dict[str, Any]]
    ) -> str:
        """
        Build chat context string from recent messages for categorization.
        
        Args:
            recent_messages: List of recent conversation messages (last 5)
            
        Returns:
            Formatted string with recent conversation context
        """
        if not recent_messages or len(recent_messages) == 0:
            return ""
        
        bot_user_obj = self.user_repo.get_user_by_email("bot@midora.ai")
        bot_user_id = bot_user_obj.id if bot_user_obj else None
        
        messages_text = []
        for msg in recent_messages[-5:]:
            sender_id = msg.get("sender_id")
            if bot_user_id is not None:
                sender_type = "Assistant" if sender_id == bot_user_id else "User"
            else:
                sender_type = "Assistant" if sender_id == 1 else "User"
            content = msg.get("content", "")
            if content and content.strip():
                messages_text.append(f"{sender_type}: {content}")
        
        if messages_text:
            return f"\nRECENT CONVERSATION CONTEXT (last 5 messages):\n" + "\n".join(messages_text) + "\n\nUse this context to better understand the user's query and provide a more relevant ai_message.\n"
        
        return ""
    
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
            if context_lower == query_lower:
                return True
            
            # if context_lower.startswith(query_lower) or query_lower.startswith(context_lower):
            #     return True
            
            context_words = set(context_lower.split())
            query_words = set(query_lower.split())
            
            
            if len(query_words) > 0:
                overlap_ratio = len(context_words.intersection(query_words)) / len(query_words)
                if overlap_ratio > 0.8:
                    return True
            
            return False
            
        except Exception as e:
            logger.warning(f"Error in similarity check: {str(e)}")
            return False

    async def _retrieve_all_contexts(
        self,
        conversation_original_uuid: str,
        project_uuid: str,
        user_query: str,
        user_id: int,
        conversation_top_k: int = 5,
        project_top_k: int = 5
    ) -> tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """
        Retrieve contexts from both conversation and project.
        
        Args:
            conversation_original_uuid: Original conversation UUID
            project_uuid: Original project UUID (optional)
            user_query: User query to search for similar context
            user_id: ID of the user requesting access
            conversation_top_k: Number of conversation contexts to retrieve
            project_top_k: Number of project contexts to retrieve
            
        Returns:
            Tuple of (conversation_contexts, project_contexts)
        """
        conversation_contexts = []
        project_contexts = []
        
        # Retrieve conversation contexts
        if conversation_original_uuid:
            conversation_contexts = await self._retrieve_conversation_context(
                conversation_original_uuid=conversation_original_uuid,
                user_query=user_query,
                user_id=user_id,
                top_k=conversation_top_k
            )
        
        # Retrieve project contexts if project_uuid is provided
        if project_uuid:
            project_contexts = await self._retrieve_project_context(
                project_uuid=project_uuid,
                user_query=user_query,
                user_id=user_id,
                top_k=project_top_k
            )
        
        return conversation_contexts, project_contexts
    
    async def _read_file_contents(
        self,
        file_uuids: List[str]
    ) -> List[Dict[str, Any]]:
        """
        Read contents of multiple files.
        
        Args:
            file_uuids: List of encoded file UUIDs
            
        Returns:
            List of file content dictionaries
        """
        try:
            if not file_uuids:
                return []
            
            from app.services.file_read.file_read_service import FileReadService
            file_read_service = FileReadService(self.db)
            files_result = await file_read_service.read_multiple_files_content(file_uuids)
            
            if files_result.get("success"):
                return files_result.get("data", {}).get("files", [])
            
            return []
        except Exception as e:
            logger.error(f"Failed to read file contents: {str(e)}")
            return []

    async def _call_local_llm_service(
        self,
        user_query: str,
        recent_messages: List[Dict[str, Any]]
    ) -> None:
        """
        Call local LLM service and accumulate response content.
        Only for auto mode.
        
        Args:
            user_query: User's query
            recent_messages: List of recent messages (last 5)
        """
        try:
            self.local_llm_response_content = ""
            
            last_5_messages = recent_messages[-5:] if len(recent_messages) > 5 else recent_messages
            chat_context = self._build_chat_context_for_categorization(last_5_messages)
            
            local_llm_prompt = build_local_llm_prompt(
                user_query=user_query,
                recent_messages_context=chat_context
            )
            
            local_llm_service = LocalLLMService(self.db)
            result = await local_llm_service.generate_stream_response(
                query=local_llm_prompt,
                provider="openai"
            )
            
            if result.get("error"):
                logger.warning(f"Local LLM service error: {result.get('error')}")
                return
            
            stream = result.get("stream")
            if stream:
                async for chunk in stream:
                    if chunk:
                        self.local_llm_response_content += chunk
        except Exception as e:
            logger.error(f"Error calling local LLM service: {str(e)}")
            self.local_llm_response_content = ""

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
        project_uuid: str = None,
        skip_file_embedding: bool = False,
        background_tasks: BackgroundTasks = None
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
            project_uuid: Optional original project UUID for project context
            skip_file_embedding: Whether to skip creating file embeddings
            
        Yields:
            SSE formatted stream messages
        """
        try:
            file_contents = await self._read_file_contents(file_uuids)
            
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
                    user_message_uuid, user_message_data, ai_model_uuid, file_contents, 
                    project_uuid, skip_file_embedding, background_tasks
                ):
                    yield chunk
            else:
                async for chunk in self._handle_auto_mode(
                    user_query, user_id, conversation_uuid, conversation_original_uuid,
                    user_message_uuid, user_message_data, file_contents, project_uuid, skip_file_embedding, background_tasks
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
        ai_model_uuid: str,
        file_contents: List[Dict[str, Any]] = None,
        project_uuid: str = None,
        skip_file_embedding: bool = False,
        background_tasks: BackgroundTasks = None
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
        
        recent_messages_result = self.message_service.get_messages_by_conversation_uuid(conversation_original_uuid, limit=10)
        all_recent_messages = recent_messages_result.get("data", []) if recent_messages_result.get("success") else []
        
        current_user_message_uuid = user_message_data.get("uuid")
        # recent_messages = [
        #     msg for msg in all_recent_messages 
        #     if msg.get("uuid") != current_user_message_uuid
        # ][:5]
        
        # chat_context = self._build_chat_context_for_categorization(recent_messages)
        # categorization_result = await self.query_categorization_service.categorize_and_rank_query(
        #     query=user_query,
        #     recent_messages_context=chat_context
        # )
        
        # categorization_input_tokens = categorization_result.get("input_tokens", 0)
        # categorization_output_tokens = categorization_result.get("output_tokens", 0)
        # query_category = categorization_result.get("query_category", "unknown")
        # rank = categorization_result.get("rank", 0)
        # output_file_format = categorization_result.get("output_file_format")
        # file_system_prompt = None
        # engaging_message = None
        # if output_file_format:
        #     file_system_prompt = build_file_export_system_prompt(output_file_format)
        
        categorization_result = {
            "query_category": "Default",
            "rank": 0,
            "input_tokens": 0,
            "output_tokens": 0,
            "output_file_format": None,
            "file_system_prompt": None,
            "engaging_message": None
        }
        categorization_input_tokens = 0
        categorization_output_tokens = 0
        query_category = "Default"
        rank = 0
        output_file_format = None
        file_system_prompt = None
        engaging_message = None
        
        metadata_data = {
            "type": "metadata",
            "query_category": query_category,
            "rank": rank,
            "categorization_input_tokens": categorization_input_tokens,
            "categorization_output_tokens": categorization_output_tokens
        }
        yield f"data: {json.dumps(metadata_data)}\n\n"
        
        print("---------start retrieve contexts--------")
        start_time = time.time()
        # Retrieve contexts from conversation and project
        conversation_contexts, project_contexts = await self._retrieve_all_contexts(
            conversation_original_uuid=conversation_original_uuid,
            project_uuid=project_uuid,
            user_query=user_query,
            user_id=user_id,
            conversation_top_k=10,
            project_top_k=5
        )
        end_time = time.time()
        print("----------------------------------time taken for retrieve contexts----------------------------------", end_time - start_time)
        
        recent_messages_result = self.message_service.get_messages_by_conversation_uuid(conversation_original_uuid, limit=10)
        all_recent_messages = recent_messages_result.get("data", []) if recent_messages_result.get("success") else []
        
        current_user_message_uuid = user_message_data.get("uuid")
        recent_messages = [
            msg for msg in all_recent_messages 
            if msg.get("uuid") != current_user_message_uuid
        ][:8]
        
        print("---------start build context prompt--------")
        start_time = time.time()
        context_prompt = await self._build_context_prompt(
            user_query=user_query,
            recent_messages=recent_messages,
            conversation_contexts=conversation_contexts,
            project_contexts=project_contexts,
            file_contents=file_contents
        )
        end_time = time.time()
        print("----------------------------------time taken for build context prompt----------------------------------", end_time - start_time)
        print("---------start--------")
        start_time = time.time()
        result = await self.ai_routing_service.generate_content_stream(
            user_query=context_prompt,
            ai_model_uuid=ai_model_uuid,
            system_prompt=file_system_prompt,
            categorization_result=categorization_result
        )
        end_time = time.time()
        print("----------------------------------time taken for generate content stream----------------------------------", end_time - start_time)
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
        streaming_parser = None
        
        if output_file_format:
            streaming_parser = self._create_streaming_parser()
        
        if stream:
            async for chunk in stream:
                if chunk:
                    chunk_str = str(chunk) if not isinstance(chunk, str) else chunk
                    
                    if streaming_parser:
                        # Accumulate chunk for final parsing (handles split tags)
                        streaming_parser["add_chunk"](chunk_str)
                        # Process chunk for streaming (filters tags)
                        content_to_yield = streaming_parser["process_chunk_for_streaming"](chunk_str)
                        if content_to_yield:
                            full_content += content_to_yield
                            chunk_data = {"type": "content", "chunk": content_to_yield}
                            yield f"data: {json.dumps(chunk_data)}\n\n"
                    else:
                        full_content += chunk_str
                        chunk_data = {"type": "content", "chunk": chunk_str}
                        yield f"data: {json.dumps(chunk_data)}\n\n"
                    
                    await asyncio.sleep(0.01)
            
            # Flush remaining streaming buffer after stream completes
            if streaming_parser:
                remaining_content = streaming_parser["flush_streaming_buffer"]()
                if remaining_content:
                    full_content += remaining_content
                    chunk_data = {"type": "content", "chunk": remaining_content}
                    yield f"data: {json.dumps(chunk_data)}\n\n"
        
        parsed_file_content = None
        if streaming_parser:
            # Parse full accumulated content (handles split tags)
            parsed_file_content = streaming_parser["get_parsed_content"]()
            if parsed_file_content.get("has_file_tags"):
                # Reconstruct message content without tags
                full_content = parsed_file_content.get("before_file_start", "") + \
                              parsed_file_content.get("file_content", "") + \
                              parsed_file_content.get("after_file_end", "")
        
        selected_model_uuid = result.get("selected_model_uuid")
        
        save_result = await self._save_to_database(
            content=full_content,
            parsed_file_content=parsed_file_content if parsed_file_content and parsed_file_content.get("has_file_tags") else None,
            user_id=user_id,
            conversation_original_uuid=conversation_original_uuid,
            user_message_uuid=user_message_uuid,
            user_query=user_query,
            selected_model=selected_model,
            selected_provider=selected_provider,
            query_category=query_category,
            model_selection_type=1,
            categorization_input_tokens=categorization_input_tokens,
            categorization_output_tokens=categorization_output_tokens,
            output_file_format=output_file_format,
            engaging_message=engaging_message,
            selected_model_uuid=selected_model_uuid
        )
        
        if save_result.get("success"):
            additional_message = save_result.get("data", {}).get("additional_message")
            if additional_message:
                words = additional_message.split()
                for word in words:
                    if word:
                        chunk_data = {"type": "content", "chunk": word + " "}
                        yield f"data: {json.dumps(chunk_data)}\n\n"
                        await asyncio.sleep(0.02)
        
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
        
        if save_result.get("success") and background_tasks:
            vector_content = full_content
            if parsed_file_content and parsed_file_content.get("has_file_tags"):
                vector_content = parsed_file_content.get("before_file_start", "") + \
                               parsed_file_content.get("file_content", "") + \
                               parsed_file_content.get("after_file_end", "")
            
            background_tasks.add_task(
                EmbeddingBackgroundService.save_to_vector_db,
                content=vector_content,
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
        project_uuid: str = None,
        skip_file_embedding: bool = False,
        background_tasks: BackgroundTasks = None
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
        # Retrieve contexts from conversation and project
        print("---------start retrieve contexts--------")
        start_time = time.time()
        conversation_contexts, project_contexts = await self._retrieve_all_contexts(
            conversation_original_uuid=conversation_original_uuid,
            project_uuid=project_uuid,
            user_query=user_query,
            user_id=user_id,
            conversation_top_k=10,
            project_top_k=5
        )
        end_time = time.time()
        print("----------------------------------time taken for retrieve contexts----------------------------------", end_time - start_time)
        
        recent_messages_result = self.message_service.get_messages_by_conversation_uuid(conversation_original_uuid, limit=15)
        all_recent_messages = recent_messages_result.get("data", []) if recent_messages_result.get("success") else []
        current_user_message_uuid = user_message_data.get("uuid")
        recent_messages = [
            msg for msg in all_recent_messages 
            if msg.get("uuid") != current_user_message_uuid
        ][:12]
        last_5_messages = recent_messages[-5:] if len(recent_messages) > 5 else recent_messages
        
        print("---------start build chat context for categorization--------")
        start_time = time.time()
        chat_context = self._build_chat_context_for_categorization(last_5_messages)
        end_time = time.time()
        print("----------------------------------time taken for build chat context for categorization----------------------------------", end_time - start_time)
        
        print("---------start categorize and rank query--------", user_query)
        start_time = time.time()
        categorization_result = await self.query_categorization_service.categorize_and_rank_query(
            query=user_query,
            recent_messages_context=chat_context
        )
        end_time = time.time()
        print("----------------------------------time taken for categorize and rank query----------------------------------", end_time - start_time)
        query_category = categorization_result.get("query_category", "unknown")
        rank = categorization_result.get("rank", 0)
        categorization_input_tokens = categorization_result.get("input_tokens", 0)
        categorization_output_tokens = categorization_result.get("output_tokens", 0)
        output_file_format = categorization_result.get("output_file_format")
        ai_message = categorization_result.get("ai_message", "")
        print("----------------categorization_result-------------", categorization_result)
        if rank <= 5:
            print("---------start handle very low rank query--------")
            async for chunk in self._handle_very_low_rank_query(
                ai_message=ai_message,
                user_query=user_query,
                user_id=user_id,
                conversation_uuid=conversation_uuid,
                conversation_original_uuid=conversation_original_uuid,
                user_message_uuid=user_message_uuid,
                query_category=query_category,
                rank=rank,
                categorization_input_tokens=categorization_input_tokens,
                categorization_output_tokens=categorization_output_tokens,
                output_file_format=output_file_format,
                background_tasks=background_tasks
            ):
                yield chunk
            return
        
        print("---------start build context prompt--------")
        start_time = time.time()
        context_prompt = await self._build_context_prompt(
            user_query=user_query,
            recent_messages=recent_messages,
            conversation_contexts=conversation_contexts,
            project_contexts=project_contexts,
            file_contents=file_contents
        )
        end_time = time.time()
        print("----------------------------------time taken for build context prompt----------------------------------", end_time - start_time)
        
        file_system_prompt = None
        engaging_message = None
        output_file_format_hint = categorization_result.get("output_file_format")
        if output_file_format_hint:
            file_system_prompt = build_file_export_system_prompt(output_file_format_hint)
        
        print("---------start generate content stream--------")
        start_time = time.time()
        result = await self.ai_routing_service.generate_content_stream(
            user_query=context_prompt,
            ai_model_uuid=None,
            system_prompt=file_system_prompt,
            categorization_result=categorization_result
        )
        end_time = time.time()
        print("----------------------------------time taken for generate content stream----------------------------------", end_time - start_time)
        print("----------------result-------------", result)
        if result.get("success") == False or result.get("error"):
            error_data = {
                "type": "error",
                "error": result.get("error_message") or result.get("error") or "Unknown error occurred"
            }
            yield f"data: {json.dumps(error_data)}\n\n"
            return
        
        result_type = result.get("type")
        query_category = result.get("query_category", categorization_result.get("query_category", "unknown"))
        rank = result.get("rank", categorization_result.get("rank", 0))
        categorization_input_tokens = result.get("input_tokens", categorization_result.get("input_tokens", 0))
        categorization_output_tokens = result.get("output_tokens", categorization_result.get("output_tokens", 0))
        output_file_format = result.get("output_file_format", categorization_result.get("output_file_format"))
        
        openai_info = self.query_categorization_service.get_default_openai_model()
        default_provider = openai_info.get("provider_name", "OpenAI")
        default_model = openai_info.get("model_name", "GPT-3.5 Turbo")
        
        parsed_file_content_auto = None
        streaming_parser_auto = None
        
        if output_file_format:
            streaming_parser_auto = self._create_streaming_parser()
        
        full_content_auto = ""
        
        if result_type == "error_unethical":
            print("---------start handle unethical query--------")
            async for chunk in self._handle_unethical_query(
                result, user_id, conversation_uuid, user_message_uuid, user_message_data,
                default_provider, default_model, query_category,
                categorization_input_tokens, categorization_output_tokens,
                file_contents, skip_file_embedding, output_file_format, None, project_uuid
            ):
                if streaming_parser_auto and chunk.startswith("data: "):
                    try:
                        chunk_data = json.loads(chunk[6:].strip())
                        if chunk_data.get("type") == "content" and "chunk" in chunk_data:
                            original_chunk = chunk_data["chunk"]
                            # Accumulate chunk for final parsing (handles split tags)
                            streaming_parser_auto["add_chunk"](original_chunk)
                            # Process chunk for streaming (filters tags)
                            content_to_yield = streaming_parser_auto["process_chunk_for_streaming"](original_chunk)
                            if content_to_yield:
                                full_content_auto += content_to_yield
                                chunk_data["chunk"] = content_to_yield
                                yield f"data: {json.dumps(chunk_data)}\n\n"
                            continue
                    except (json.JSONDecodeError, KeyError):
                        pass
                yield chunk
            
            # Flush remaining streaming buffer after stream completes
            if streaming_parser_auto:
                remaining_content = streaming_parser_auto["flush_streaming_buffer"]()
                if remaining_content:
                    full_content_auto += remaining_content
                    chunk_data = {"type": "content", "chunk": remaining_content}
                    yield f"data: {json.dumps(chunk_data)}\n\n"
                # Parse full accumulated content (handles split tags)
                parsed_file_content_auto = streaming_parser_auto["get_parsed_content"]()
                if parsed_file_content_auto.get("has_file_tags"):
                    # Reconstruct message content without tags
                    full_content_auto = parsed_file_content_auto.get("before_file_start", "") + \
                                      parsed_file_content_auto.get("file_content", "") + \
                                      parsed_file_content_auto.get("after_file_end", "")
            return
        
        if result_type == "low_rank_direct_answer":
            print("---------start handle low rank direct answer query--------")
            async for chunk in self._handle_low_rank_query(
                result, user_id, conversation_uuid, conversation_original_uuid,
                user_message_uuid, user_message_data, default_provider, default_model, query_category, rank,
                categorization_input_tokens, categorization_output_tokens,
                file_contents, skip_file_embedding, output_file_format, engaging_message, project_uuid, background_tasks
            ):
                if streaming_parser_auto and chunk.startswith("data: "):
                    try:
                        chunk_data = json.loads(chunk[6:].strip())
                        if chunk_data.get("type") == "content" and "chunk" in chunk_data:
                            original_chunk = chunk_data["chunk"]
                            # Accumulate chunk for final parsing (handles split tags)
                            streaming_parser_auto["add_chunk"](original_chunk)
                            # Process chunk for streaming (filters tags)
                            content_to_yield = streaming_parser_auto["process_chunk_for_streaming"](original_chunk)
                            if content_to_yield:
                                full_content_auto += content_to_yield
                                chunk_data["chunk"] = content_to_yield
                                yield f"data: {json.dumps(chunk_data)}\n\n"
                            continue
                    except (json.JSONDecodeError, KeyError):
                        pass
                yield chunk
            
            # Flush remaining streaming buffer after stream completes
            if streaming_parser_auto:
                remaining_content = streaming_parser_auto["flush_streaming_buffer"]()
                if remaining_content:
                    full_content_auto += remaining_content
                    chunk_data = {"type": "content", "chunk": remaining_content}
                    yield f"data: {json.dumps(chunk_data)}\n\n"
                # Parse full accumulated content (handles split tags)
                parsed_file_content_auto = streaming_parser_auto["get_parsed_content"]()
                if parsed_file_content_auto.get("has_file_tags"):
                    # Reconstruct message content without tags
                    full_content_auto = parsed_file_content_auto.get("before_file_start", "") + \
                                      parsed_file_content_auto.get("file_content", "") + \
                                      parsed_file_content_auto.get("after_file_end", "")
            return
        
        if result_type == "model_list":
            print("---------start handle high rank query--------")
            async for chunk in self._handle_high_rank_query(
                result, user_id, conversation_uuid, conversation_original_uuid,
                user_message_uuid, user_message_data, query_category, rank,
                categorization_input_tokens, categorization_output_tokens,
                file_contents, skip_file_embedding, output_file_format, file_system_prompt, engaging_message, project_uuid, background_tasks
            ):
                if streaming_parser_auto and chunk.startswith("data: "):
                    try:
                        chunk_data = json.loads(chunk[6:].strip())
                        if chunk_data.get("type") == "content" and "chunk" in chunk_data:
                            original_chunk = chunk_data["chunk"]
                            # Accumulate chunk for final parsing (handles split tags)
                            streaming_parser_auto["add_chunk"](original_chunk)
                            # Process chunk for streaming (filters tags)
                            content_to_yield = streaming_parser_auto["process_chunk_for_streaming"](original_chunk)
                            if content_to_yield:
                                full_content_auto += content_to_yield
                                chunk_data["chunk"] = content_to_yield
                                yield f"data: {json.dumps(chunk_data)}\n\n"
                            continue
                    except (json.JSONDecodeError, KeyError):
                        pass
                yield chunk
            
            # Flush remaining streaming buffer after stream completes
            if streaming_parser_auto:
                remaining_content = streaming_parser_auto["flush_streaming_buffer"]()
                if remaining_content:
                    full_content_auto += remaining_content
                    chunk_data = {"type": "content", "chunk": remaining_content}
                    yield f"data: {json.dumps(chunk_data)}\n\n"
                # Parse full accumulated content (handles split tags)
                parsed_file_content_auto = streaming_parser_auto["get_parsed_content"]()
                if parsed_file_content_auto.get("has_file_tags"):
                    # Reconstruct message content without tags
                    full_content_auto = parsed_file_content_auto.get("before_file_start", "") + \
                                      parsed_file_content_auto.get("file_content", "") + \
                                      parsed_file_content_auto.get("after_file_end", "")
            return
        
        if result_type == "fallback":
            print("---------start handle fallback query--------")
            async for chunk in self._handle_fallback_query(
                result, user_id, conversation_uuid, conversation_original_uuid,
                user_message_uuid, user_message_data, default_provider, default_model, query_category, rank,
                categorization_input_tokens, categorization_output_tokens,
                file_contents, skip_file_embedding, output_file_format, engaging_message, project_uuid, background_tasks
            ):
                if streaming_parser_auto and chunk.startswith("data: "):
                    try:
                        chunk_data = json.loads(chunk[6:].strip())
                        if chunk_data.get("type") == "content" and "chunk" in chunk_data:
                            original_chunk = chunk_data["chunk"]
                            # Accumulate chunk for final parsing (handles split tags)
                            streaming_parser_auto["add_chunk"](original_chunk)
                            # Process chunk for streaming (filters tags)
                            content_to_yield = streaming_parser_auto["process_chunk_for_streaming"](original_chunk)
                            if content_to_yield:
                                full_content_auto += content_to_yield
                                chunk_data["chunk"] = content_to_yield
                                yield f"data: {json.dumps(chunk_data)}\n\n"
                            continue
                    except (json.JSONDecodeError, KeyError):
                        pass
                yield chunk
            
            # Flush remaining streaming buffer after stream completes
            if streaming_parser_auto:
                remaining_content = streaming_parser_auto["flush_streaming_buffer"]()
                if remaining_content:
                    full_content_auto += remaining_content
                    chunk_data = {"type": "content", "chunk": remaining_content}
                    yield f"data: {json.dumps(chunk_data)}\n\n"
                # Parse full accumulated content (handles split tags)
                parsed_file_content_auto = streaming_parser_auto["get_parsed_content"]()
                if parsed_file_content_auto.get("has_file_tags"):
                    # Reconstruct message content without tags
                    full_content_auto = parsed_file_content_auto.get("before_file_start", "") + \
                                      parsed_file_content_auto.get("file_content", "") + \
                                      parsed_file_content_auto.get("after_file_end", "")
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
            file_contents, skip_file_embedding, output_file_format, engaging_message, project_uuid, background_tasks
        ):
            if streaming_parser_auto and chunk.startswith("data: "):
                try:
                    chunk_data = json.loads(chunk[6:].strip())
                    if chunk_data.get("type") == "content" and "chunk" in chunk_data:
                        original_chunk = chunk_data["chunk"]
                        # Accumulate chunk for final parsing (handles split tags)
                        streaming_parser_auto["add_chunk"](original_chunk)
                        # Process chunk for streaming (filters tags)
                        content_to_yield = streaming_parser_auto["process_chunk_for_streaming"](original_chunk)
                        if content_to_yield:
                            full_content_auto += content_to_yield
                            chunk_data["chunk"] = content_to_yield
                            yield f"data: {json.dumps(chunk_data)}\n\n"
                        continue
                except (json.JSONDecodeError, KeyError):
                    pass
            yield chunk
        
        # Flush remaining streaming buffer after stream completes
        if streaming_parser_auto:
            remaining_content = streaming_parser_auto["flush_streaming_buffer"]()
            if remaining_content:
                full_content_auto += remaining_content
                chunk_data = {"type": "content", "chunk": remaining_content}
                yield f"data: {json.dumps(chunk_data)}\n\n"
            # Parse full accumulated content (handles split tags)
            parsed_file_content_auto = streaming_parser_auto["get_parsed_content"]()
            if parsed_file_content_auto.get("has_file_tags"):
                # Reconstruct message content without tags
                full_content_auto = parsed_file_content_auto.get("before_file_start", "") + \
                                  parsed_file_content_auto.get("file_content", "") + \
                                  parsed_file_content_auto.get("after_file_end", "")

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
        skip_file_embedding: bool = False,
        output_file_format: str = None,
        system_prompt: str = None,
        project_uuid: str = None
    ) -> AsyncGenerator[str, None]:
        """
        Handle unethical query response.
        
        Args:
            result: Categorization result
            user_id: User ID
            conversation_uuid: Encoded conversation UUID
            user_message_uuid: User message UUID
            user_message_data: User message data
            selected_provider: Provider name (OpenAI)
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
        
        selected_model_uuid = result.get("selected_model_uuid")
        
        self.query_usage_service.create_query_usage_record(
            user_id=user_id,
            input_content="[Query declined due to ethical concerns]",
            output_content=result.get("error", ""),
            selected_model_uuid=selected_model_uuid,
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
        skip_file_embedding: bool = False,
        output_file_format: str = None,
        engaging_message: str = None,
        project_uuid: str = None,
        background_tasks: BackgroundTasks = None
    ) -> AsyncGenerator[str, None]:
        """
        Handle low rank query (≤ 30) with direct OpenAI answer.
        
        Args:
            result: Categorization result
            user_id: User ID
            conversation_uuid: Encoded conversation UUID
            conversation_original_uuid: Original conversation UUID
            user_message_id: User message ID
            selected_provider: Provider name (OpenAI)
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
        
        # Get content from result and parse if needed
        direct_content, parsed_file_content = self._get_content_from_result(result)
        
        # If file tags are found but output_file_format is not set, try to detect from result
        if parsed_file_content and parsed_file_content.get("has_file_tags") and not output_file_format:
            output_file_format = result.get("output_file_format")
        
        # Stream content to user
        async for chunk in self._stream_content_with_parser(direct_content):
            yield chunk
        
        selected_model_uuid = result.get("selected_model_uuid")
        
        # Finalize with save
        async for chunk in self._finalize_stream_with_save(
            full_content=direct_content,
            parsed_file_content=parsed_file_content,
            user_query="[Query answered directly]",
            user_id=user_id,
            conversation_original_uuid=conversation_original_uuid,
            user_message_uuid=user_message_uuid,
            selected_model=selected_model,
            selected_provider=selected_provider,
            query_category=query_category,
            rank=rank,
            model_selection_type=0,
            categorization_input_tokens=categorization_input_tokens,
            categorization_output_tokens=categorization_output_tokens,
            output_file_format=output_file_format or result.get("output_file_format"),
            engaging_message=engaging_message,
            file_contents=file_contents,
            skip_file_embedding=skip_file_embedding,
            conversation_uuid=conversation_uuid,
            background_tasks=background_tasks,
            selected_model_uuid=selected_model_uuid
        ):
            yield chunk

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
        skip_file_embedding: bool = False,
        output_file_format: str = None,
        system_prompt: str = None,
        engaging_message: str = None,
        project_uuid: str = None,
        background_tasks: BackgroundTasks = None
    ) -> AsyncGenerator[str, None]:
        """
        Handle high rank query (> 30) by trying models in ranking order.
        
        Args:
            result: Categorization result with models list
            user_id: User ID
            conversation_uuid: Encoded conversation UUID
            conversation_original_uuid: Original conversation UUID
            user_message_uuid: User message UUID
            user_message_data: User message data
            query_category: Query category
            rank: Complexity rank
            categorization_input_tokens: Input tokens from categorization
            categorization_output_tokens: Output tokens from categorization
            file_contents: List of file contents (optional)
            skip_file_embedding: Whether to skip file embedding (optional)
            output_file_format: Output file format if file generation requested (optional)
            system_prompt: System prompt for file formatting if file export requested (optional)
            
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
        selected_model_uuid = None
        
        for model_info in models:
            try:
                progress_msg = self.status_message_service.create_progress_stream_message(conversation_uuid)
                yield f"data: {json.dumps(progress_msg)}\n\n"
                
                generate_result = await self.ai_routing_service.try_generate_with_model(
                    model_info, user_query, max_tokens, system_prompt=system_prompt
                )
                
                if generate_result.get("success"):
                    selected_provider = generate_result.get("provider_name")
                    selected_model = generate_result.get("model_name")
                    selected_model_uuid = generate_result.get("model_uuid")
                    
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
            openai_info = self.query_categorization_service.get_default_openai_model()
            selected_provider = openai_info.get("provider_name", "OpenAI")
            selected_model = openai_info.get("model_name", "GPT-3.5 Turbo")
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
            parsed_file_content=None,
            user_id=user_id,
            conversation_original_uuid=conversation_original_uuid,
            user_message_uuid=user_message_uuid,
            user_query=user_query,
            selected_model=selected_model,
            selected_provider=selected_provider,
            query_category=query_category,
            model_selection_type=0,
            categorization_input_tokens=categorization_input_tokens,
            categorization_output_tokens=categorization_output_tokens,
            output_file_format=output_file_format,
            engaging_message=engaging_message,
            selected_model_uuid=selected_model_uuid
        )
        
        if save_result.get("success"):
            additional_message = save_result.get("data", {}).get("additional_message")
            if additional_message:
                words = additional_message.split()
                for word in words:
                    if word:
                        chunk_data = {"type": "content", "chunk": word + " "}
                        yield f"data: {json.dumps(chunk_data)}\n\n"
                        await asyncio.sleep(0.02)
        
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
        
        if save_result.get("success") and background_tasks:
            background_tasks.add_task(
                EmbeddingBackgroundService.save_to_vector_db,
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
        skip_file_embedding: bool = False,
        output_file_format: str = None,
        engaging_message: str = None,
        project_uuid: str = None,
        background_tasks: BackgroundTasks = None
    ) -> AsyncGenerator[str, None]:
        """
        Handle fallback scenario when no suitable models found.
        
        Args:
            result: Categorization result
            user_id: User ID
            conversation_uuid: Encoded conversation UUID
            conversation_original_uuid: Original conversation UUID
            user_message_id: User message ID
            selected_provider: Provider name (OpenAI)
            selected_model: Model name
            query_category: Query category
            rank: Complexity rank
            categorization_input_tokens: Input tokens from categorization
            categorization_output_tokens: Output tokens from categorization
            
        Yields:
            SSE formatted stream messages
        """
        # Get content from result and parse if needed
        fallback_content, parsed_file_content = self._get_content_from_result(result)
        
        # If file tags are found but output_file_format is not set, try to detect from result
        if parsed_file_content and parsed_file_content.get("has_file_tags") and not output_file_format:
            output_file_format = result.get("output_file_format")
        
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
        
        # Stream content to user
        async for chunk in self._stream_content_with_parser(fallback_content):
            yield chunk
        
        selected_model_uuid = result.get("selected_model_uuid")
        
        # Finalize with save
        async for chunk in self._finalize_stream_with_save(
            full_content=fallback_content,
            parsed_file_content=parsed_file_content,
            user_query="[Query fallback]",
            user_id=user_id,
            conversation_original_uuid=conversation_original_uuid,
            user_message_uuid=user_message_uuid,
            selected_model=selected_model,
            selected_provider=selected_provider,
            query_category=query_category,
            rank=rank,
            model_selection_type=0,
            categorization_input_tokens=categorization_input_tokens,
            categorization_output_tokens=categorization_output_tokens,
            output_file_format=output_file_format or result.get("output_file_format"),
            engaging_message=engaging_message,
            file_contents=file_contents,
            skip_file_embedding=skip_file_embedding,
            conversation_uuid=conversation_uuid,
            background_tasks=background_tasks,
            selected_model_uuid=selected_model_uuid
        ):
            yield chunk

    async def _handle_very_low_rank_query(
        self,
        ai_message: str,
        user_query: str,
        user_id: int,
        conversation_uuid: str,
        conversation_original_uuid: str,
        user_message_uuid: str,
        query_category: str,
        rank: int,
        categorization_input_tokens: int,
        categorization_output_tokens: int,
        output_file_format: str = None,
        background_tasks: BackgroundTasks = None
    ) -> AsyncGenerator[str, None]:
        """
        Handle very low rank query (rank < 5) by using local_llm_response_content as final response.
        Only sends metadata and completion, no content chunks.
        
        Args:
            ai_message: AI message from categorization result (not used, kept for compatibility)
            user_query: Original user query
            user_id: User ID
            conversation_uuid: Encoded conversation UUID
            conversation_original_uuid: Original conversation UUID
            user_message_uuid: User message UUID
            query_category: Query category
            rank: Complexity rank
            categorization_input_tokens: Input tokens from categorization
            categorization_output_tokens: Output tokens from categorization
            output_file_format: Output file format (if applicable)
            
        Yields:
            SSE formatted stream messages (only metadata and completion)
        """
        openai_info = self.query_categorization_service.get_default_openai_model()
        selected_provider = openai_info.get("provider_name", "OpenAI")
        selected_model = openai_info.get("model_name", "GPT-3.5 Turbo")
        
        final_content = self.local_llm_response_content if self.local_llm_response_content else ai_message
        
        metadata_data = {
            "type": "metadata",
            "query_category": query_category,
            "rank": rank,
            "categorization_input_tokens": categorization_input_tokens,
            "categorization_output_tokens": categorization_output_tokens
        }
        yield f"data: {json.dumps(metadata_data)}\n\n"
        
        selected_model_uuid = None
        
        save_result = await self._save_to_database(
            content=final_content,
            parsed_file_content=None,
            user_id=user_id,
            conversation_original_uuid=conversation_original_uuid,
            user_message_uuid=user_message_uuid,
            user_query=user_query,
            selected_model=selected_model,
            selected_provider=selected_provider,
            query_category=query_category,
            model_selection_type=0,
            categorization_input_tokens=categorization_input_tokens,
            categorization_output_tokens=categorization_output_tokens,
            output_file_format=output_file_format,
            engaging_message=None,
            selected_model_uuid=selected_model_uuid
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
        
        if save_result.get("success") and background_tasks:
            background_tasks.add_task(
                EmbeddingBackgroundService.save_to_vector_db,
                content=final_content,
                user_query=user_query,
                conversation_original_uuid=conversation_original_uuid,
                parent_message_uuid=save_result.get("data", {}).get("parent_message_uuid"),
                ai_message_uuid=save_result.get("data", {}).get("ai_message_uuid"),
                selected_model=selected_model,
                selected_provider=selected_provider,
                query_category=query_category,
                model_selection_type=0,
                file_contents=None,
                skip_file_embedding=True
            )

def get_stream_message(message_data: Dict[str, Any]) -> str:
    """
    Convert message data to JSON string for streaming response.
    
    Args:
        message_data: Message data dictionary (already contains encoded UUID)
        
    Returns:
        JSON string representation of the message
    """
    return make_json_serializable(MessageResponse(**message_data).model_dump())