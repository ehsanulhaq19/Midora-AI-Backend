"""
Search Context Repository
Handles database operations for search context and embedding retrieval
"""

import logging
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from app.models.conversation_embedding import ConversationEmbedding
from app.models.project_embedding import ProjectEmbedding
from app.models.message import Message
from app.models.conversation import Conversation
from app.models.project import Project
from app.models.file import File

logger = logging.getLogger(__name__)


class SearchContextRepository:
    """
    Repository class for search context operations.
    Handles all database queries related to search context and embeddings.
    """
    
    def __init__(self, db: Session):
        """
        Initialize SearchContextRepository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
    
    def get_conversation_embeddings_by_query(self, conversation_id: int,
                                           content_types: Optional[List[str]] = None) -> List[ConversationEmbedding]:
        """
        Get conversation embeddings with optional content type filtering.
        
        Args:
            conversation_id: ID of the conversation
            content_types: Optional list of content types to filter by
            
        Returns:
            List of ConversationEmbedding instances
        """
        try:
            query = self.db.query(ConversationEmbedding).filter(
                ConversationEmbedding.conversation_id == conversation_id
            )
            
            if content_types:
                query = query.filter(ConversationEmbedding.content_type.in_(content_types))
            
            embeddings = query.order_by(ConversationEmbedding.created_at.desc()).all()
            return embeddings
        except Exception as e:
            logger.error(f"Failed to get conversation embeddings: {str(e)}")
            return []
    
    def get_project_embeddings_by_query(self, project_id: int,
                                       file_types: Optional[List[str]] = None) -> List[ProjectEmbedding]:
        """
        Get project embeddings with optional file type filtering.
        
        Args:
            project_id: ID of the project
            file_types: Optional list of file types to filter by
            
        Returns:
            List of ProjectEmbedding instances
        """
        try:
            query = self.db.query(ProjectEmbedding).filter(
                ProjectEmbedding.project_id == project_id
            )
            
            if file_types:
                # Join with File model to filter by file type
                query = query.join(File).filter(File.file_type.in_(file_types))
            
            embeddings = query.order_by(ProjectEmbedding.created_at.desc()).all()
            return embeddings
        except Exception as e:
            logger.error(f"Failed to get project embeddings: {str(e)}")
            return []
    
    def get_embedding_context(self, embedding_id: int) -> Optional[Dict[str, Any]]:
        """
        Get complete context information for an embedding.
        
        Args:
            embedding_id: ID of the embedding
            
        Returns:
            Dictionary with embedding context or None if not found
        """
        try:
            embedding = self.db.query(ConversationEmbedding).filter(
                ConversationEmbedding.id == embedding_id
            ).first()
            
            if not embedding:
                return None
            
            # Get related message and conversation information
            message = self.db.query(Message).filter(
                Message.id == embedding.message_id
            ).first()
            
            conversation = self.db.query(Conversation).filter(
                Conversation.id == embedding.conversation_id
            ).first()
            
            context = {
                "embedding_id": embedding.id,
                "embedding_uuid": embedding.uuid,
                "content": embedding.content,
                "content_type": embedding.content_type,
                "embedding_model": embedding.embedding_model,
                "created_at": embedding.created_at.isoformat() if embedding.created_at else None,
                "updated_at": embedding.updated_at.isoformat() if embedding.updated_at else None,
                "message": {
                    "id": message.id,
                    "uuid": message.uuid,
                    "content": message.content,
                    "sender_id": message.sender_id,
                    "created_at": message.created_at.isoformat() if message.created_at else None
                } if message else None,
                "conversation": {
                    "id": conversation.id,
                    "uuid": conversation.uuid,
                    "title": conversation.title,
                    "created_at": conversation.created_at.isoformat() if conversation.created_at else None
                } if conversation else None
            }
            
            return context
        except Exception as e:
            logger.error(f"Failed to get embedding context: {str(e)}")
            return None
    
    def get_similar_embeddings_in_range(self, conversation_id: int,
                                       start_date: Optional[str] = None,
                                       end_date: Optional[str] = None) -> List[ConversationEmbedding]:
        """
        Get embeddings in a conversation within a date range.
        
        Args:
            conversation_id: ID of the conversation
            start_date: Optional start date (ISO format)
            end_date: Optional end date (ISO format)
            
        Returns:
            List of ConversationEmbedding instances
        """
        try:
            query = self.db.query(ConversationEmbedding).filter(
                ConversationEmbedding.conversation_id == conversation_id
            )
            
            if start_date:
                from datetime import datetime
                start_datetime = datetime.fromisoformat(start_date)
                query = query.filter(ConversationEmbedding.created_at >= start_datetime)
            
            if end_date:
                from datetime import datetime
                end_datetime = datetime.fromisoformat(end_date)
                query = query.filter(ConversationEmbedding.created_at <= end_datetime)
            
            embeddings = query.order_by(ConversationEmbedding.created_at.asc()).all()
            return embeddings
        except Exception as e:
            logger.error(f"Failed to get embeddings in date range: {str(e)}")
            return []
    
    def search_embeddings_by_keyword(self, conversation_id: int,
                                    keyword: str,
                                    content_types: Optional[List[str]] = None) -> List[ConversationEmbedding]:
        """
        Search embeddings by keyword matching in content.
        
        Args:
            conversation_id: ID of the conversation
            keyword: Keyword to search for
            content_types: Optional list of content types to filter by
            
        Returns:
            List of matching ConversationEmbedding instances
        """
        try:
            query = self.db.query(ConversationEmbedding).filter(
                and_(
                    ConversationEmbedding.conversation_id == conversation_id,
                    ConversationEmbedding.content.ilike(f"%{keyword}%")
                )
            )
            
            if content_types:
                query = query.filter(ConversationEmbedding.content_type.in_(content_types))
            
            embeddings = query.order_by(ConversationEmbedding.created_at.desc()).all()
            return embeddings
        except Exception as e:
            logger.error(f"Failed to search embeddings by keyword: {str(e)}")
            return []
    
    def search_project_embeddings_by_keyword(self, project_id: int,
                                           keyword: str,
                                           file_types: Optional[List[str]] = None) -> List[ProjectEmbedding]:
        """
        Search project embeddings by keyword matching in content.
        
        Args:
            project_id: ID of the project
            keyword: Keyword to search for
            file_types: Optional list of file types to filter by
            
        Returns:
            List of matching ProjectEmbedding instances
        """
        try:
            query = self.db.query(ProjectEmbedding).filter(
                and_(
                    ProjectEmbedding.project_id == project_id,
                    ProjectEmbedding.content.ilike(f"%{keyword}%")
                )
            )
            
            if file_types:
                query = query.join(File).filter(File.file_type.in_(file_types))
            
            embeddings = query.order_by(ProjectEmbedding.created_at.desc()).all()
            return embeddings
        except Exception as e:
            logger.error(f"Failed to search project embeddings by keyword: {str(e)}")
            return []
    
    def get_embedding_stats_by_content_type(self, conversation_id: int) -> Dict[str, int]:
        """
        Get statistics of embeddings grouped by content type.
        
        Args:
            conversation_id: ID of the conversation
            
        Returns:
            Dictionary with content type counts
        """
        try:
            embeddings = self.db.query(ConversationEmbedding).filter(
                ConversationEmbedding.conversation_id == conversation_id
            ).all()
            
            stats = {}
            for embedding in embeddings:
                content_type = embedding.content_type or "unknown"
                stats[content_type] = stats.get(content_type, 0) + 1
            
            return stats
        except Exception as e:
            logger.error(f"Failed to get embedding statistics: {str(e)}")
            return {}
    
    def get_embeddings_by_message_ids(self, message_ids: List[int]) -> List[ConversationEmbedding]:
        """
        Get embeddings for a list of message IDs.
        
        Args:
            message_ids: List of message IDs
            
        Returns:
            List of ConversationEmbedding instances
        """
        try:
            if not message_ids:
                return []
            
            embeddings = self.db.query(ConversationEmbedding).filter(
                ConversationEmbedding.message_id.in_(message_ids)
            ).all()
            
            return embeddings
        except Exception as e:
            logger.error(f"Failed to get embeddings by message IDs: {str(e)}")
            return []
    
    def get_embeddings_by_file_ids(self, file_ids: List[int]) -> List[ProjectEmbedding]:
        """
        Get embeddings for a list of file IDs.
        
        Args:
            file_ids: List of file IDs
            
        Returns:
            List of ProjectEmbedding instances
        """
        try:
            if not file_ids:
                return []
            
            embeddings = self.db.query(ProjectEmbedding).filter(
                ProjectEmbedding.file_id.in_(file_ids)
            ).all()
            
            return embeddings
        except Exception as e:
            logger.error(f"Failed to get embeddings by file IDs: {str(e)}")
            return []
    
    def count_embeddings_by_content_type(self, conversation_id: int,
                                        content_type: str) -> int:
        """
        Count embeddings by content type for a conversation.
        
        Args:
            conversation_id: ID of the conversation
            content_type: Content type to count
            
        Returns:
            Count of embeddings
        """
        try:
            count = self.db.query(ConversationEmbedding).filter(
                and_(
                    ConversationEmbedding.conversation_id == conversation_id,
                    ConversationEmbedding.content_type == content_type
                )
            ).count()
            
            return count
        except Exception as e:
            logger.error(f"Failed to count embeddings: {str(e)}")
            return 0
    
    def get_most_recent_embeddings(self, conversation_id: int,
                                  limit: int = 10) -> List[ConversationEmbedding]:
        """
        Get the most recent embeddings for a conversation.
        
        Args:
            conversation_id: ID of the conversation
            limit: Maximum number of embeddings to return
            
        Returns:
            List of most recent ConversationEmbedding instances
        """
        try:
            embeddings = self.db.query(ConversationEmbedding).filter(
                ConversationEmbedding.conversation_id == conversation_id
            ).order_by(ConversationEmbedding.created_at.desc()).limit(limit).all()
            
            return embeddings
        except Exception as e:
            logger.error(f"Failed to get most recent embeddings: {str(e)}")
            return []

