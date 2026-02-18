"""
Conversation Embedding Repository
Handles database operations for conversation embeddings
"""

import logging
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from app.models.conversation_embedding import ConversationEmbedding
from app.services.uuid_service import UUIDService

logger = logging.getLogger(__name__)


class ConversationEmbeddingRepository:
    """
    Repository class for conversation embedding database operations.
    """
    
    def __init__(self, db: Session):
        """
        Initialize ConversationEmbeddingRepository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.uuid_service = UUIDService()
    
    def create_embedding(self, content: str, content_type: str, message_id: int, 
                        conversation_id: int, embedding_vector: List[float], 
                        embedding_model: str, embedding_metadata: Optional[str] = None) -> Optional[ConversationEmbedding]:
        """
        Create a new conversation embedding record.
        
        Args:
            content: Content text that was embedded
            content_type: Type of content ('user_message' or 'ai_response')
            message_id: ID of the associated message
            conversation_id: ID of the associated conversation
            embedding_vector: Vector representation of the content
            embedding_model: Model used to generate the embedding
            embedding_metadata: Optional metadata as JSON string
            
        Returns:
            ConversationEmbedding instance if successful, None otherwise
        """
        try:
            embedding = ConversationEmbedding(
                content=content,
                content_type=content_type,
                message_id=message_id,
                conversation_id=conversation_id,
                embedding_vector=embedding_vector,
                embedding_model=embedding_model,
                embedding_metadata=embedding_metadata
            )
            
            self.db.add(embedding)
            self.db.commit()
            self.db.refresh(embedding)
            
            logger.info(f"Created conversation embedding for message {message_id}")
            return embedding
        except Exception as e:
            logger.error(f"Failed to create conversation embedding: {str(e)}")
            self.db.rollback()
            return None
    
    def get_embedding_by_id(self, embedding_id: int) -> Optional[ConversationEmbedding]:
        """
        Get conversation embedding by ID.
        
        Args:
            embedding_id: ID of the embedding
            
        Returns:
            ConversationEmbedding instance if found, None otherwise
        """
        try:
            return self.db.query(ConversationEmbedding).filter(
                ConversationEmbedding.id == embedding_id
            ).first()
        except Exception as e:
            logger.error(f"Failed to get embedding by ID {embedding_id}: {str(e)}")
            return None
    
    def get_embedding_by_uuid(self, encoded_uuid: str) -> Optional[ConversationEmbedding]:
        """
        Get conversation embedding by encoded UUID.
        
        Args:
            encoded_uuid: Encoded UUID of the embedding
            
        Returns:
            ConversationEmbedding instance if found, None otherwise
        """
        try:
            decoded_uuid = self.uuid_service.decode_uuid(encoded_uuid)
            return self.db.query(ConversationEmbedding).filter(
                ConversationEmbedding.uuid == decoded_uuid
            ).first()
        except Exception as e:
            logger.error(f"Failed to get embedding by UUID {encoded_uuid}: {str(e)}")
            return None
    
    def get_embeddings_by_message_id(self, message_id: int) -> List[ConversationEmbedding]:
        """
        Get all embeddings for a specific message.
        
        Args:
            message_id: ID of the message
            
        Returns:
            List of ConversationEmbedding instances
        """
        try:
            return self.db.query(ConversationEmbedding).filter(
                ConversationEmbedding.message_id == message_id
            ).all()
        except Exception as e:
            logger.error(f"Failed to get embeddings by message ID {message_id}: {str(e)}")
            return []
    
    def get_embeddings_by_conversation_id(self, conversation_id: int) -> List[ConversationEmbedding]:
        """
        Get all embeddings for a specific conversation.
        
        Args:
            conversation_id: ID of the conversation
            
        Returns:
            List of ConversationEmbedding instances
        """
        try:
            return self.db.query(ConversationEmbedding).filter(
                ConversationEmbedding.conversation_id == conversation_id
            ).all()
        except Exception as e:
            logger.error(f"Failed to get embeddings by conversation ID {conversation_id}: {str(e)}")
            return []
    
    def get_embeddings_by_conversation_uuid(self, encoded_conversation_uuid: str) -> List[ConversationEmbedding]:
        """
        Get all embeddings for a specific conversation by UUID.
        
        Args:
            encoded_conversation_uuid: Encoded UUID of the conversation
            
        Returns:
            List of ConversationEmbedding instances
        """
        try:
            decoded_uuid = self.uuid_service.decode_uuid(encoded_conversation_uuid)
            return self.db.query(ConversationEmbedding).join(
                ConversationEmbedding.conversation
            ).filter(
                ConversationEmbedding.conversation.has(uuid=decoded_uuid)
            ).all()
        except Exception as e:
            logger.error(f"Failed to get embeddings by conversation UUID {encoded_conversation_uuid}: {str(e)}")
            return []
    
    def get_embeddings_by_content_type(self, conversation_id: int, content_type: str) -> List[ConversationEmbedding]:
        """
        Get embeddings by content type for a specific conversation.
        
        Args:
            conversation_id: ID of the conversation
            content_type: Type of content ('user_message' or 'ai_response')
            
        Returns:
            List of ConversationEmbedding instances
        """
        try:
            return self.db.query(ConversationEmbedding).filter(
                and_(
                    ConversationEmbedding.conversation_id == conversation_id,
                    ConversationEmbedding.content_type == content_type
                )
            ).all()
        except Exception as e:
            logger.error(f"Failed to get embeddings by content type {content_type}: {str(e)}")
            return []
    
    def update_embedding(self, embedding_id: int, **kwargs) -> Optional[ConversationEmbedding]:
        """
        Update an existing conversation embedding.
        
        Args:
            embedding_id: ID of the embedding to update
            **kwargs: Fields to update
            
        Returns:
            Updated ConversationEmbedding instance if successful, None otherwise
        """
        try:
            embedding = self.get_embedding_by_id(embedding_id)
            if not embedding:
                return None
            
            for key, value in kwargs.items():
                if hasattr(embedding, key):
                    setattr(embedding, key, value)
            
            self.db.commit()
            self.db.refresh(embedding)
            
            logger.info(f"Updated conversation embedding {embedding_id}")
            return embedding
        except Exception as e:
            logger.error(f"Failed to update embedding {embedding_id}: {str(e)}")
            self.db.rollback()
            return None
    
    def delete_embedding(self, embedding_id: int) -> bool:
        """
        Delete a conversation embedding by ID.
        
        Args:
            embedding_id: ID of the embedding to delete
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            embedding = self.get_embedding_by_id(embedding_id)
            if not embedding:
                return False
            
            self.db.delete(embedding)
            self.db.commit()
            
            logger.info(f"Deleted conversation embedding {embedding_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete embedding {embedding_id}: {str(e)}")
            self.db.rollback()
            return False
    
    def delete_embeddings_by_message_id(self, message_id: int) -> bool:
        """
        Delete all embeddings for a specific message.
        
        Args:
            message_id: ID of the message
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            embeddings = self.get_embeddings_by_message_id(message_id)
            for embedding in embeddings:
                self.db.delete(embedding)
            
            self.db.commit()
            logger.info(f"Deleted {len(embeddings)} embeddings for message {message_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete embeddings for message {message_id}: {str(e)}")
            self.db.rollback()
            return False
    
    def delete_embeddings_by_conversation_id(self, conversation_id: int) -> bool:
        """
        Delete all embeddings for a specific conversation.
        
        Args:
            conversation_id: ID of the conversation
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            embeddings = self.get_embeddings_by_conversation_id(conversation_id)
            for embedding in embeddings:
                self.db.delete(embedding)
            
            self.db.commit()
            logger.info(f"Deleted {len(embeddings)} embeddings for conversation {conversation_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete embeddings for conversation {conversation_id}: {str(e)}")
            self.db.rollback()
            return False
    
    def get_embeddings_count_by_conversation(self, conversation_id: int) -> int:
        """
        Get count of embeddings for a specific conversation.
        
        Args:
            conversation_id: ID of the conversation
            
        Returns:
            int: Number of embeddings
        """
        try:
            return self.db.query(ConversationEmbedding).filter(
                ConversationEmbedding.conversation_id == conversation_id
            ).count()
        except Exception as e:
            logger.error(f"Failed to get embeddings count for conversation {conversation_id}: {str(e)}")
            return 0
    
    def search_embeddings_by_content(self, conversation_id: int, content_query: str, 
                                   limit: int = 10) -> List[ConversationEmbedding]:
        """
        Search embeddings by content text (case-insensitive partial match).
        
        Args:
            conversation_id: ID of the conversation
            content_query: Text to search for in content
            limit: Maximum number of results to return
            
        Returns:
            List of ConversationEmbedding instances
        """
        try:
            return self.db.query(ConversationEmbedding).filter(
                and_(
                    ConversationEmbedding.conversation_id == conversation_id,
                    ConversationEmbedding.content.ilike(f"%{content_query}%")
                )
            ).limit(limit).all()
        except Exception as e:
            logger.error(f"Failed to search embeddings by content: {str(e)}")
            return []
