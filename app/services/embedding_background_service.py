"""
Embedding Background Service
Handles background tasks for embedding operations to avoid blocking main thread
"""

import logging
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from app.core.database import SessionLocal
from app.services.conversation_embedding_service import ConversationEmbeddingService

logger = logging.getLogger(__name__)


class EmbeddingBackgroundService:
    """
    Service for handling embedding operations in background tasks.
    """

    @staticmethod
    async def create_user_message_embedding(
        message_uuid: str,
        conversation_uuid: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Create user message embedding in background.
        
        Args:
            message_uuid: UUID of the user message
            conversation_uuid: UUID of the conversation
            content: Content text to embed
            metadata: Optional metadata dictionary
        """
        db: Session = None
        try:
            db = SessionLocal()
            embedding_service = ConversationEmbeddingService(db)
            
            await embedding_service.create_message_embedding(
                message_uuid=message_uuid,
                conversation_uuid=conversation_uuid,
                content=content,
                content_type="user_message",
                metadata=metadata
            )
            
            logger.info(f"Background task: Created user message embedding for message {message_uuid}")
        except Exception as e:
            logger.error(f"Background task: Failed to create user message embedding: {str(e)}")
        finally:
            if db:
                db.close()

    @staticmethod
    async def create_ai_message_embedding(
        message_uuid: str,
        conversation_uuid: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Create AI message embedding in background.
        
        Args:
            message_uuid: UUID of the AI message
            conversation_uuid: UUID of the conversation
            content: Content text to embed
            metadata: Optional metadata dictionary
        """
        db: Session = None
        try:
            db = SessionLocal()
            embedding_service = ConversationEmbeddingService(db)
            
            await embedding_service.create_message_embedding(
                message_uuid=message_uuid,
                conversation_uuid=conversation_uuid,
                content=content,
                content_type="ai_response",
                metadata=metadata
            )
            
            logger.info(f"Background task: Created AI message embedding for message {message_uuid}")
        except Exception as e:
            logger.error(f"Background task: Failed to create AI message embedding: {str(e)}")
        finally:
            if db:
                db.close()

    @staticmethod
    async def create_file_embeddings(
        parent_message_uuid: str,
        conversation_uuid: str,
        file_contents: List[Dict[str, Any]],
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Create embeddings for file attachments in background.
        
        Args:
            parent_message_uuid: UUID of the parent message
            conversation_uuid: UUID of the conversation
            file_contents: List of file content dictionaries
            metadata: Optional metadata dictionary
        """
        db: Session = None
        try:
            db = SessionLocal()
            embedding_service = ConversationEmbeddingService(db)
            
            for file_content in file_contents:
                if file_content.get("success") or "content" in file_content:
                    filename = file_content.get("filename", "unknown")
                    content = file_content.get("content", "")
                    content_type = file_content.get("content_type", "unknown")
                    
                    if content and content.strip():
                        file_metadata = {
                            "filename": filename,
                            "file_content_type": content_type,
                            **(metadata or {})
                        }
                        
                        await embedding_service.create_message_embedding(
                            message_uuid=parent_message_uuid,
                            conversation_uuid=conversation_uuid,
                            content=content,
                            content_type="file_attachment",
                            metadata=file_metadata
                        )
            
            logger.info(f"Background task: Created file embeddings for message {parent_message_uuid}")
        except Exception as e:
            logger.error(f"Background task: Failed to create file embeddings: {str(e)}")
        finally:
            if db:
                db.close()

    @staticmethod
    async def save_to_vector_db(
        content: str,
        user_query: str,
        conversation_original_uuid: str,
        parent_message_uuid: Optional[str],
        ai_message_uuid: Optional[str],
        selected_model: str,
        selected_provider: str,
        query_category: str,
        model_selection_type: int,
        file_contents: Optional[List[Dict[str, Any]]] = None,
        skip_file_embedding: bool = False
    ) -> None:
        """
        Save embeddings to vector database in background.
        This method replicates the _save_to_vector_db logic for background execution.
        
        Args:
            content: AI response content
            user_query: Original user query
            conversation_original_uuid: Original conversation UUID
            parent_message_uuid: UUID of parent message
            ai_message_uuid: UUID of AI message
            selected_model: Selected AI model
            selected_provider: Selected AI provider
            query_category: Query category
            model_selection_type: Model selection type (0=auto, 1=manual)
            file_contents: List of file contents (optional)
            skip_file_embedding: Whether to skip file embeddings
        """
        db: Session = None
        try:
            db = SessionLocal()
            embedding_service = ConversationEmbeddingService(db)
            
            user_embedding = None
            ai_embedding = None
            
            if parent_message_uuid is not None and conversation_original_uuid is not None:
                user_embedding = await embedding_service.create_message_embedding(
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
                    logger.warning(f"Background task: Failed to create user message embedding for message {parent_message_uuid}")
            
            if ai_message_uuid is not None and conversation_original_uuid is not None:
                ai_embedding = await embedding_service.create_message_embedding(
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
                    logger.warning(f"Background task: Failed to create AI response embedding for message {ai_message_uuid}")
            
            file_embeddings_created = 0
            if file_contents and not skip_file_embedding and parent_message_uuid is not None and conversation_original_uuid is not None:
                for file_content in file_contents:
                    if file_content.get("success") or "content" in file_content:
                        filename = file_content.get("filename", "unknown")
                        file_content_text = file_content.get("content", "")
                        content_type = file_content.get("content_type", "unknown")
                        
                        if file_content_text and file_content_text.strip():
                            try:
                                file_embedding = await embedding_service.create_message_embedding(
                                    message_uuid=parent_message_uuid,
                                    conversation_uuid=conversation_original_uuid,
                                    content=file_content_text,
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
                                    logger.warning(f"Background task: Failed to create file embedding for {filename}")
                            except Exception as e:
                                logger.error(f"Background task: Failed to create file embedding for {filename}: {str(e)}")
            
            logger.info(
                f"Background task: Saved to vector DB - "
                f"user_embedding: {user_embedding is not None}, "
                f"ai_embedding: {ai_embedding is not None}, "
                f"file_embeddings: {file_embeddings_created}"
            )
        except Exception as e:
            logger.error(f"Background task: Failed to save to vector database: {str(e)}")
        finally:
            if db:
                db.close()

