"""
Conversation Embedding Service
Handles business logic for conversation embeddings and vector database operations
"""

import json
import logging
from typing import List, Optional, Dict, Any, Tuple
from sqlalchemy.orm import Session
from app.repositories.conversation_embedding_repository import ConversationEmbeddingRepository
from app.services.vector_database_service import vector_db_service
from app.services.uuid_service import UUIDService
from app.models.conversation_embedding import ConversationEmbedding
from app.core.config import settings

logger = logging.getLogger(__name__)


class ConversationEmbeddingService:
    """
    Service class for conversation embedding business logic.
    """
    
    def __init__(self, db: Session):
        """
        Initialize ConversationEmbeddingService with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.repository = ConversationEmbeddingRepository(db)
        self.uuid_service = UUIDService()
    
    async def create_message_embedding(self, message_uuid: str, conversation_uuid: str, 
                                     content: str, content_type: str, 
                                     metadata: Optional[Dict[str, Any]] = None) -> Optional[ConversationEmbedding]:
        """
        Create embedding for a message and store it in both database and vector database.
        
        Args:
            message_uuid: UUID of the message
            conversation_uuid: UUID of the conversation
            content: Content text to embed
            content_type: Type of content ('user_message' or 'ai_response')
            metadata: Optional metadata dictionary
            
        Returns:
            ConversationEmbedding instance if successful, None otherwise
        """
        try:
            # Get conversation and message information by UUID
            from app.repositories.conversation_repository import ConversationRepository
            from app.repositories.message_repository import MessageRepository
            
            conversation_repo = ConversationRepository(self.db)
            message_repo = MessageRepository(self.db)
            
            conversation = conversation_repo.get_conversation_by_uuid(conversation_uuid)
            message = message_repo.get_message_by_uuid(message_uuid)
            
            if not conversation or not message:
                logger.error(f"Failed to get conversation or message for embedding - conversation_uuid: {conversation_uuid}, message_uuid: {message_uuid}")
                return None
            
            # Generate embedding vector
            embedding_vector = await vector_db_service.generate_embedding(content)
            
            # Prepare metadata
            metadata_json = json.dumps(metadata) if metadata else None
            
            # Create database record
            embedding = self.repository.create_embedding(
                content=content,
                content_type=content_type,
                message_id=message.id,
                conversation_id=conversation.id,
                embedding_vector=embedding_vector,
                embedding_model=settings.embedding_model,
                embedding_metadata=metadata_json
            )
            
            if not embedding:
                logger.error(f"Failed to create database record for message {message_uuid}")
                return None
            
            # Ensure conversation collection exists in vector database
            await vector_db_service.ensure_conversation_collection(conversation.uuid)
            
            # Store in vector database
            vector_metadata = {
                "embedding_id": embedding.id,
                "message_id": message.id,
                "conversation_id": conversation.id,
                "created_at": embedding.created_at.isoformat() if embedding.created_at else None
            }
            if metadata:
                vector_metadata.update(metadata)
            
            vector_success = await vector_db_service.store_conversation_embedding(
                conversation_uuid=conversation.uuid,
                message_uuid=message.uuid,
                content=content,
                content_type=content_type,
                metadata=vector_metadata
            )
            
            if not vector_success:
                logger.warning(f"Failed to store embedding in vector database for message {message_uuid}")
            
            logger.info(f"Created embedding for message {message_uuid} in conversation {conversation_uuid}")
            return embedding
            
        except Exception as e:
            logger.error(f"Failed to create message embedding: {str(e)}")
            return None
    
    async def search_conversation_context(self, conversation_uuid: str, query: str, 
                                        top_k: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Search for relevant context in a conversation using vector similarity and keyword matching.
        
        Args:
            conversation_uuid: UUID of the conversation to search
            query: Query text to search for
            top_k: Number of results to return (defaults to configured value)
            
        Returns:
            List of relevant context with metadata
        """
        try:
            # Get conversation information by UUID
            from app.repositories.conversation_repository import ConversationRepository
            conversation_repo = ConversationRepository(self.db)
            conversation = conversation_repo.get_conversation_by_uuid(conversation_uuid)
            
            if not conversation:
                logger.error(f"Conversation {conversation_uuid} not found")
                return []
            
            # Search vector database
            similar_vectors = await vector_db_service.search_conversation_context(
                conversation_uuid=conversation.uuid,
                query=query,
                top_k=top_k
            )
            
            # Also perform keyword-based search for better coverage
            keyword_results = await self._keyword_search_context(conversation.id, query, top_k)
            
            # Combine and deduplicate results
            all_results = similar_vectors + keyword_results
            unique_results = self._deduplicate_results(all_results)
            
            # Enhance results with database information
            enhanced_results = []
            for vector_result in unique_results:
                try:
                    # Get embedding from database for additional metadata
                    embedding_id = vector_result.get("metadata", {}).get("embedding_id")
                    if embedding_id:
                        embedding = self.repository.get_embedding_by_id(embedding_id)
                        if embedding:
                            enhanced_result = {
                                "id": vector_result["id"],
                                "distance": vector_result.get("distance", 0.0),
                                "content": vector_result.get("document", ""),
                                "content_type": embedding.content_type,
                                "message_id": embedding.message_id,
                                "conversation_id": embedding.conversation_id,
                                "created_at": embedding.created_at.isoformat() if embedding.created_at else None,
                                "metadata": vector_result.get("metadata", {}),
                                "search_type": vector_result.get("search_type", "vector")
                            }
                            enhanced_results.append(enhanced_result)
                except Exception as e:
                    logger.warning(f"Failed to enhance vector result: {str(e)}")
                    # Add basic result if enhancement fails
                    enhanced_results.append({
                        "id": vector_result["id"],
                        "distance": vector_result.get("distance", 0.0),
                        "content": vector_result.get("document", ""),
                        "metadata": vector_result.get("metadata", {}),
                        "search_type": vector_result.get("search_type", "vector")
                    })
            
            # Sort by relevance (lower distance = more relevant)
            enhanced_results.sort(key=lambda x: x.get("distance", 1.0))
            
            logger.info(f"Found {len(enhanced_results)} relevant contexts for query in conversation {conversation_uuid}")
            return enhanced_results
            
        except Exception as e:
            logger.error(f"Failed to search conversation context: {str(e)}")
            return []
    
    async def _keyword_search_context(self, conversation_id: int, query: str, top_k: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Perform keyword-based search for additional context coverage.
        
        Args:
            conversation_id: ID of the conversation to search
            query: Query text to search for
            top_k: Number of results to return
            
        Returns:
            List of keyword-based search results
        """
        try:
            # Extract keywords from query
            import re
            keywords = re.findall(r'\b\w+\b', query.lower())
            
            if not keywords:
                return []
            
            # Search embeddings by content keywords
            embeddings = self.repository.get_embeddings_by_conversation_id(conversation_id)
            keyword_results = []
            
            for embedding in embeddings:
                content_lower = embedding.content.lower()
                # Check if any keyword appears in the content
                keyword_matches = sum(1 for keyword in keywords if keyword in content_lower)
                
                if keyword_matches > 0:
                    # Calculate relevance score based on keyword matches
                    relevance_score = keyword_matches / len(keywords)
                    
                    keyword_results.append({
                        "id": f"keyword_{embedding.id}",
                        "distance": 1.0 - relevance_score,  # Lower distance = more relevant
                        "document": embedding.content,
                        "metadata": {
                            "embedding_id": embedding.id,
                            "message_id": embedding.message_id,
                            "conversation_id": embedding.conversation_id,
                            "keyword_matches": keyword_matches,
                            "relevance_score": relevance_score
                        },
                        "search_type": "keyword"
                    })
            
            # Sort by relevance and limit results
            keyword_results.sort(key=lambda x: x.get("distance", 1.0))
            return keyword_results[:top_k or 5]
            
        except Exception as e:
            logger.error(f"Failed to perform keyword search: {str(e)}")
            return []
    
    def _deduplicate_results(self, results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Remove duplicate results based on embedding_id.
        
        Args:
            results: List of search results
            
        Returns:
            Deduplicated list of results
        """
        seen_ids = set()
        unique_results = []
        
        for result in results:
            embedding_id = result.get("metadata", {}).get("embedding_id")
            if embedding_id and embedding_id not in seen_ids:
                seen_ids.add(embedding_id)
                unique_results.append(result)
            elif not embedding_id:
                # Include results without embedding_id (shouldn't happen but be safe)
                unique_results.append(result)
        
        return unique_results
    
    def get_conversation_embeddings(self, conversation_id: int, 
                                  content_type: Optional[str] = None) -> List[ConversationEmbedding]:
        """
        Get all embeddings for a conversation, optionally filtered by content type.
        
        Args:
            conversation_id: ID of the conversation
            content_type: Optional content type filter ('user_message' or 'ai_response')
            
        Returns:
            List of ConversationEmbedding instances
        """
        try:
            if content_type:
                return self.repository.get_embeddings_by_content_type(conversation_id, content_type)
            else:
                return self.repository.get_embeddings_by_conversation_id(conversation_id)
        except Exception as e:
            logger.error(f"Failed to get conversation embeddings: {str(e)}")
            return []
    
    def get_message_embeddings(self, message_id: int) -> List[ConversationEmbedding]:
        """
        Get all embeddings for a specific message.
        
        Args:
            message_id: ID of the message
            
        Returns:
            List of ConversationEmbedding instances
        """
        try:
            return self.repository.get_embeddings_by_message_id(message_id)
        except Exception as e:
            logger.error(f"Failed to get message embeddings: {str(e)}")
            return []
    
    async def delete_message_embeddings(self, message_id: int) -> bool:
        """
        Delete all embeddings for a specific message from both database and vector database.
        
        Args:
            message_id: ID of the message
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            # Get embeddings to find conversation and message UUIDs
            embeddings = self.repository.get_embeddings_by_message_id(message_id)
            if not embeddings:
                return True  # No embeddings to delete
            
            # Get conversation and message information
            from app.repositories.conversation_repository import ConversationRepository
            from app.repositories.message_repository import MessageRepository
            
            conversation_repo = ConversationRepository(self.db)
            message_repo = MessageRepository(self.db)
            
            message = message_repo.get_message_by_id(message_id)
            if not message:
                logger.error(f"Message {message_id} not found")
                return False
            
            conversation = conversation_repo.get_conversation_by_id(message.conversation_id)
            if not conversation:
                logger.error(f"Conversation {message.conversation_id} not found")
                return False
            
            # Delete from vector database
            vector_success = await vector_db_service.delete_conversation_embeddings(
                conversation_uuid=conversation.uuid,
                message_uuids=[message.uuid]
            )
            
            if not vector_success:
                logger.warning(f"Failed to delete embeddings from vector database for message {message_id}")
            
            # Delete from database
            db_success = self.repository.delete_embeddings_by_message_id(message_id)
            
            if db_success:
                logger.info(f"Deleted embeddings for message {message_id}")
            else:
                logger.error(f"Failed to delete embeddings from database for message {message_id}")
            
            return db_success
            
        except Exception as e:
            logger.error(f"Failed to delete message embeddings: {str(e)}")
            return False
    
    async def delete_conversation_embeddings(self, conversation_id: int) -> bool:
        """
        Delete all embeddings for a conversation from both database and vector database.
        
        Args:
            conversation_id: ID of the conversation
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            # Get conversation information
            from app.repositories.conversation_repository import ConversationRepository
            conversation_repo = ConversationRepository(self.db)
            conversation = conversation_repo.get_conversation_by_id(conversation_id)
            
            if not conversation:
                logger.error(f"Conversation {conversation_id} not found")
                return False
            
            # Get all message UUIDs for this conversation
            from app.repositories.message_repository import MessageRepository
            message_repo = MessageRepository(self.db)
            messages = message_repo.get_messages_by_conversation_id(conversation_id)
            message_uuids = [msg.uuid for msg in messages]
            
            # Delete from vector database
            if message_uuids:
                vector_success = await vector_db_service.delete_conversation_embeddings(
                    conversation_uuid=conversation.uuid,
                    message_uuids=message_uuids
                )
                
                if not vector_success:
                    logger.warning(f"Failed to delete embeddings from vector database for conversation {conversation_id}")
            
            # Delete from database
            db_success = self.repository.delete_embeddings_by_conversation_id(conversation_id)
            
            if db_success:
                logger.info(f"Deleted embeddings for conversation {conversation_id}")
            else:
                logger.error(f"Failed to delete embeddings from database for conversation {conversation_id}")
            
            return db_success
            
        except Exception as e:
            logger.error(f"Failed to delete conversation embeddings: {str(e)}")
            return False
    
    def get_embedding_by_uuid(self, encoded_uuid: str) -> Optional[ConversationEmbedding]:
        """
        Get embedding by encoded UUID.
        
        Args:
            encoded_uuid: Encoded UUID of the embedding
            
        Returns:
            ConversationEmbedding instance if found, None otherwise
        """
        try:
            return self.repository.get_embedding_by_uuid(encoded_uuid)
        except Exception as e:
            logger.error(f"Failed to get embedding by UUID: {str(e)}")
            return None
    
    def get_embeddings_statistics(self, conversation_id: int) -> Dict[str, Any]:
        """
        Get statistics about embeddings for a conversation.
        
        Args:
            conversation_id: ID of the conversation
            
        Returns:
            Dictionary with embedding statistics
        """
        try:
            all_embeddings = self.repository.get_embeddings_by_conversation_id(conversation_id)
            user_embeddings = self.repository.get_embeddings_by_content_type(conversation_id, "user_message")
            ai_embeddings = self.repository.get_embeddings_by_content_type(conversation_id, "ai_response")
            
            return {
                "total_embeddings": len(all_embeddings),
                "user_message_embeddings": len(user_embeddings),
                "ai_response_embeddings": len(ai_embeddings),
                "conversation_id": conversation_id
            }
        except Exception as e:
            logger.error(f"Failed to get embeddings statistics: {str(e)}")
            return {
                "total_embeddings": 0,
                "user_message_embeddings": 0,
                "ai_response_embeddings": 0,
                "conversation_id": conversation_id
            }
    
    async def rebuild_conversation_embeddings(self, conversation_id: int) -> bool:
        """
        Rebuild all embeddings for a conversation (useful when embedding model changes).
        
        Args:
            conversation_id: ID of the conversation
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            # Get all messages for the conversation
            from app.repositories.message_repository import MessageRepository
            message_repo = MessageRepository(self.db)
            messages = message_repo.get_messages_by_conversation_id(conversation_id)
            
            if not messages:
                logger.info(f"No messages found for conversation {conversation_id}")
                return True
            
            # Delete existing embeddings
            await self.delete_conversation_embeddings(conversation_id)
            
            # Get conversation UUID for embedding creation
            from app.repositories.conversation_repository import ConversationRepository
            conversation_repo = ConversationRepository(self.db)
            conversation = conversation_repo.get_conversation_by_id(conversation_id)
            
            if not conversation:
                logger.error(f"Conversation {conversation_id} not found for rebuild")
                return False
            
            # Recreate embeddings for all messages
            success_count = 0
            for message in messages:
                # Determine content type based on sender
                content_type = "ai_response" if message.sender_id == 1 else "user_message"  # Assuming bot user ID is 1
                print("-----33-----")
                embedding = await self.create_message_embedding(
                    message_uuid=message.uuid,
                    conversation_uuid=conversation.uuid,
                    content=message.content,
                    content_type=content_type
                )
                print("-----33-----")
                if embedding:
                    success_count += 1
            
            logger.info(f"Rebuilt {success_count}/{len(messages)} embeddings for conversation {conversation_id}")
            return success_count == len(messages)
            
        except Exception as e:
            logger.error(f"Failed to rebuild conversation embeddings: {str(e)}")
            return False
