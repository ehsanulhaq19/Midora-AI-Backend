"""
Conversation Service
Handles business logic for conversation operations
"""

from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.repositories.conversation_repository import ConversationRepository
from app.repositories.message_repository import MessageRepository
from app.models.message import Message
from app.utils.response_handler import create_error_response
from app.constants.error_types import (
    ERROR_CONVERSATION_NOT_FOUND,
    ERROR_CONVERSATION_ACCESS_DENIED,
    ERROR_CONVERSATION_CREATION_FAILED,
    ERROR_CONVERSATION_DELETION_FAILED,
    ERROR_CONVERSATION_ARCHIVE_FAILED,
    ERROR_CONVERSATION_UNARCHIVE_FAILED,
    ERROR_CONVERSATION_ALREADY_ARCHIVED,
    ERROR_CONVERSATION_NOT_ARCHIVED,
    ERROR_EMPTY_CONVERSATION_NAME,
    ERROR_CONVERSATION_NAME_TOO_LONG,
    ERROR_INVALID_PARAMETER,
    ERROR_EMBEDDING_SEARCH_FAILED,
    ERROR_EMPTY_MESSAGE_CONTENT
)

class ConversationService:
    """
    Service for managing conversation operations.
    
    This service handles all business logic related to conversations including
    creation, retrieval, updating, and deletion of conversations.
    """
    
    def __init__(self, db: Session):
        """
        Initialize the conversation service with database session.
        
        Args:
            db: Database session
        """
        self.db = db
        self.conversation_repository = ConversationRepository(db)
        self.message_repository = MessageRepository(db)
        self.valid_order_fields = {"id", "name", "created_at", "updated_at", "created_by"}

    def create_conversation(self, name: str, created_by: int, user_ids: List[int]) -> Dict[str, Any]:
        """
        Create a new conversation with specified users.
        
        Args:
            name: Name of the conversation
            created_by: ID of the user creating the conversation
            user_ids: List of user IDs to add to the conversation
            
        Returns:
            Dict containing conversation data or error response
        """
        try:
            if not name or not name.strip():
                return create_error_response(
                    ERROR_EMPTY_CONVERSATION_NAME,
                    error_id="CONV_CREATE_001"
                )
            
            if len(name.strip()) > 255:
                return create_error_response(
                    ERROR_CONVERSATION_NAME_TOO_LONG,
                    error_id="CONV_CREATE_002"
                )
            
            conversation = self.conversation_repository.create_conversation(name, created_by)
            
            conversation_user_ids = [created_by] + user_ids
            self.conversation_repository.add_conversation_users(conversation.id, conversation_user_ids)
            
            self.db.commit()
            
            return {
                "success": True,
                "data": conversation.to_dict()
            }
            
        except Exception as e:
            self.db.rollback()
            return create_error_response(
                ERROR_CONVERSATION_CREATION_FAILED,
                error_id="CONV_CREATE_003"
            )

    def get_conversations_for_user(self, user_id: int, page: int = 1, per_page: int = 10, order_by: str = "created_at") -> Dict[str, Any]:
        """
        Get conversations for a specific user with pagination and ordering.
        
        Args:
            user_id: ID of the user
            page: Page number for pagination
            per_page: Number of items per page
            order_by: Field to order by (e.g., "id", "-id", "name", "-name", "created_at", "-created_at")
            
        Returns:
            Dict containing conversations data or error response
        """
        try:
            # Validate order_by parameter
            validation_result = self._validate_order_by(order_by)
            if not validation_result["valid"]:
                return validation_result["error"]
            
            result = self.conversation_repository.get_conversations_for_user(user_id, page, per_page, order_by)
            
            return {
                "success": True,
                "data": {
                    "items": [conv.to_dict() for conv in result["conversations"]],
                    "total": result["total"],
                    "page": result["page"],
                    "per_page": result["per_page"],
                    "total_pages": result["total_pages"]
                }
            }
            
        except Exception as e:
            return create_error_response(
                ERROR_CONVERSATION_CREATION_FAILED,
                error_id="CONV_GET_001"
            )

    def get_archived_conversations_for_user(self, user_id: int, page: int = 1, per_page: int = 10, order_by: str = "created_at") -> Dict[str, Any]:
        """
        Get archived conversations for a specific user with pagination and ordering.
        
        Args:
            user_id: ID of the user
            page: Page number for pagination
            per_page: Number of items per page
            order_by: Field to order by (e.g., "id", "-id", "name", "-name", "created_at", "-created_at")
            
        Returns:
            Dict containing archived conversations data or error response
        """
        try:
            validation_result = self._validate_order_by(order_by)
            if not validation_result["valid"]:
                return validation_result["error"]
            
            result = self.conversation_repository.get_archived_conversations_for_user(user_id, page, per_page, order_by)
            
            return {
                "success": True,
                "data": {
                    "items": [conv.to_dict() for conv in result["conversations"]],
                    "total": result["total"],
                    "page": result["page"],
                    "per_page": result["per_page"],
                    "total_pages": result["total_pages"]
                }
            }
            
        except Exception as e:
            return create_error_response(
                ERROR_CONVERSATION_CREATION_FAILED,
                error_id="CONV_GET_ARCHIVED_001"
            )

    def get_conversation_by_uuid(self, conversation_uuid: str, user_id: int) -> Dict[str, Any]:
        """
        Get conversation by UUID if user has access.
        
        Args:
            conversation_uuid: UUID of the conversation (decoded)
            user_id: ID of the user requesting access
            
        Returns:
            Dict containing conversation data or error response
        """
        try:
            conversation = self.conversation_repository.get_conversation_by_uuid(conversation_uuid)
            
            if not conversation:
                return create_error_response(
                    ERROR_CONVERSATION_NOT_FOUND,
                    error_id="CONV_GET_002"
                )
            
            if not self.conversation_repository.check_user_access_to_conversation(conversation.id, user_id):
                return create_error_response(
                    ERROR_CONVERSATION_ACCESS_DENIED,
                    error_id="CONV_GET_003"
                )
            
            return {
                "success": True,
                "data": conversation.to_dict()
            }
            
        except Exception as e:
            return create_error_response(
                ERROR_CONVERSATION_CREATION_FAILED,
                error_id="CONV_GET_005"
            )

    async def delete_conversation(self, conversation_uuid: str, user_id: int) -> Dict[str, Any]:
        """
        Soft delete conversation if user is the creator.
        Also removes all vector embeddings from vector database and conversation_embedding table.
        
        Args:
            conversation_uuid: UUID of the conversation (decoded)
            user_id: ID of the user requesting deletion
            
        Returns:
            Dict containing success status or error response
        """
        try:
            conversation = self.conversation_repository.get_conversation_by_uuid(conversation_uuid, include_archived=True)
            
            if not conversation:
                return create_error_response(
                    ERROR_CONVERSATION_NOT_FOUND,
                    error_id="CONV_DELETE_001"
                )
            
            if conversation.deleted_at is not None:
                return create_error_response(
                    ERROR_CONVERSATION_NOT_FOUND,
                    custom_message="Conversation is already deleted",
                    error_id="CONV_DELETE_005"
                )
            
            if not self.conversation_repository.check_user_is_creator(conversation.id, user_id):
                return create_error_response(
                    ERROR_CONVERSATION_ACCESS_DENIED,
                    error_id="CONV_DELETE_002"
                )
            
            if self.conversation_repository.delete_conversation(conversation.id):
                self.db.commit()
                
                # Delete vector embeddings
                from app.services.conversation_embedding_service import ConversationEmbeddingService
                embedding_service = ConversationEmbeddingService(self.db)
                
                try:
                    await embedding_service.delete_conversation_embeddings(conversation.id)
                except Exception as e:
                    # Log error but don't fail the deletion
                    import logging
                    logger = logging.getLogger(__name__)
                    logger.error(f"Failed to delete vector embeddings for conversation {conversation.id}: {str(e)}")
                
                return {
                    "success": True,
                    "message": "Conversation deleted successfully"
                }
            else:
                return create_error_response(
                    ERROR_CONVERSATION_DELETION_FAILED,
                    error_id="CONV_DELETE_004"
                )
            
        except Exception as e:
            self.db.rollback()
            return create_error_response(
                ERROR_CONVERSATION_DELETION_FAILED,
                error_id="CONV_DELETE_004"
            )
    
    def archive_conversation(self, conversation_uuid: str, user_id: int) -> Dict[str, Any]:
        """
        Archive conversation if user is the creator.
        
        Args:
            conversation_uuid: UUID of the conversation (decoded)
            user_id: ID of the user requesting archive
            
        Returns:
            Dict containing success status or error response
        """
        try:
            conversation = self.conversation_repository.get_conversation_by_uuid(conversation_uuid)
            
            if not conversation:
                return create_error_response(
                    ERROR_CONVERSATION_NOT_FOUND,
                    error_id="CONV_ARCHIVE_001"
                )
            
            if conversation.deleted_at is not None:
                return create_error_response(
                    ERROR_CONVERSATION_NOT_FOUND,
                    custom_message="Cannot archive a deleted conversation",
                    error_id="CONV_ARCHIVE_002"
                )
            
            if conversation.is_archived:
                return create_error_response(
                    ERROR_CONVERSATION_ALREADY_ARCHIVED,
                    error_id="CONV_ARCHIVE_003"
                )
            
            if not self.conversation_repository.check_user_is_creator(conversation.id, user_id):
                return create_error_response(
                    ERROR_CONVERSATION_ACCESS_DENIED,
                    error_id="CONV_ARCHIVE_004"
                )
            
            if self.conversation_repository.archive_conversation(conversation.id):
                self.db.commit()
                return {
                    "success": True,
                    "data": conversation.to_dict(),
                    "message": "Conversation archived successfully"
                }
            else:
                return create_error_response(
                    ERROR_CONVERSATION_ARCHIVE_FAILED,
                    error_id="CONV_ARCHIVE_005"
                )
            
        except Exception as e:
            self.db.rollback()
            return create_error_response(
                ERROR_CONVERSATION_ARCHIVE_FAILED,
                error_id="CONV_ARCHIVE_006"
            )
    
    def unarchive_conversation(self, conversation_uuid: str, user_id: int) -> Dict[str, Any]:
        """
        Unarchive conversation if user is the creator.
        
        Args:
            conversation_uuid: UUID of the conversation (decoded)
            user_id: ID of the user requesting unarchive
            
        Returns:
            Dict containing success status or error response
        """
        try:
            conversation = self.conversation_repository.get_conversation_by_uuid(
                conversation_uuid, 
                include_archived=True
            )
            
            if not conversation:
                return create_error_response(
                    ERROR_CONVERSATION_NOT_FOUND,
                    error_id="CONV_UNARCHIVE_001"
                )
            
            if conversation.deleted_at is not None:
                return create_error_response(
                    ERROR_CONVERSATION_NOT_FOUND,
                    custom_message="Cannot unarchive a deleted conversation",
                    error_id="CONV_UNARCHIVE_002"
                )
            
            if not conversation.is_archived:
                return create_error_response(
                    ERROR_CONVERSATION_NOT_ARCHIVED,
                    error_id="CONV_UNARCHIVE_003"
                )
            
            if not self.conversation_repository.check_user_is_creator(conversation.id, user_id):
                return create_error_response(
                    ERROR_CONVERSATION_ACCESS_DENIED,
                    error_id="CONV_UNARCHIVE_004"
                )
            
            if self.conversation_repository.unarchive_conversation(conversation.id):
                self.db.commit()
                return {
                    "success": True,
                    "data": conversation.to_dict(),
                    "message": "Conversation unarchived successfully"
                }
            else:
                return create_error_response(
                    ERROR_CONVERSATION_UNARCHIVE_FAILED,
                    error_id="CONV_UNARCHIVE_005"
                )
            
        except Exception as e:
            self.db.rollback()
            return create_error_response(
                ERROR_CONVERSATION_UNARCHIVE_FAILED,
                error_id="CONV_UNARCHIVE_006"
            )

    def _validate_order_by(self, order_by: str) -> Dict[str, Any]:
        """
        Validate the order_by parameter.
        
        Args:
            order_by: Field to order by (e.g., "id", "-id", "name", "-name", "created_at", "-created_at")
            
        Returns:
            Dict containing validation result and error if invalid
        """
        if not order_by or not isinstance(order_by, str):
            return {
                "valid": False,
                "error": create_error_response(
                    ERROR_INVALID_PARAMETER,
                    custom_message="Order by parameter must be a non-empty string",
                    error_id="CONV_ORDER_001"
                )
            }
        
        # Remove the minus sign if present to get the field name
        field_name = order_by[1:] if order_by.startswith("-") else order_by
        
        if field_name not in self.valid_order_fields:
            return {
                "valid": False,
                "error": create_error_response(
                    ERROR_INVALID_PARAMETER,
                    custom_message=f"Invalid order field '{field_name}'. Valid fields are: {', '.join(self.valid_order_fields)}",
                    error_id="CONV_ORDER_002"
                )
            }
        
        return {"valid": True} 
    
    def get_conversation_by_message_uuid(self, message_uuid: str) -> Dict[str, Any]:
        """
        Get conversation by message UUID.
        
        Args:
            message_uuid: UUID of the message
            
        Returns:
            Dict containing conversation data or error response
        """
        return self.conversation_repository.get_conversation_by_message_uuid(message_uuid)
    
    async def search_conversations_by_message(
        self, 
        user_id: int, 
        search_query: str, 
        page: int = 1, 
        per_page: int = 10,
        include_archived: bool = False
    ) -> Dict[str, Any]:
        """
        Search conversations by message content using text-based search.
        
        Searches across all conversations the user has access to (excluding project conversations),
        finds messages containing the search query, and returns conversations with related messages.
        
        Args:
            user_id: ID of the user performing the search
            search_query: Search query text to find in messages
            page: Page number for pagination
            per_page: Number of items per page
            include_archived: Whether to search in archived conversations (True) or normal conversations (False)
            
        Returns:
            Dict containing conversations with related messages or error response
        """
        try:
            if not search_query or not search_query.strip():
                return create_error_response(
                    ERROR_EMPTY_MESSAGE_CONTENT,
                    custom_message="Search query cannot be empty",
                    error_id="CONV_SEARCH_001"
                )
            
            if include_archived:
                all_conversations_result = self.conversation_repository.get_archived_conversations_for_user(
                    user_id=user_id,
                    page=1,
                    per_page=100,
                    order_by="created_at"
                )
            else:
                all_conversations_result = self.conversation_repository.get_conversations_for_user(
                    user_id=user_id,
                    page=1,
                    per_page=100,
                    order_by="created_at"
                )
            
            conversations = all_conversations_result.get("conversations", [])
            
            if not conversations:
                return {
                    "success": True,
                    "data": {
                        "items": [],
                        "total": 0,
                        "page": page,
                        "per_page": per_page,
                        "total_pages": 0
                    }
                }
            
            # Prepare search query for case-insensitive search
            search_term = f"%{search_query.strip()}%"
            
            # Get conversation IDs
            conversation_ids = [conv.id for conv in conversations]
            
            # Search for messages containing the search query in these conversations
            matching_messages = (
                self.db.query(Message)
                .filter(
                    Message.conversation_id.in_(conversation_ids),
                    func.lower(Message.content).like(func.lower(search_term))
                )
                .order_by(Message.created_at.desc())
                .limit(100)
                .all()
            )
            
            # Group messages by conversation
            conversation_groups = {}
            for message in matching_messages:
                conversation_id = message.conversation_id
                
                # Find the conversation object
                conversation = next((c for c in conversations if c.id == conversation_id), None)
                if not conversation:
                    continue
                
                conv_uuid = conversation.uuid
                
                if conv_uuid not in conversation_groups:
                    conversation_groups[conv_uuid] = {
                        "conversation": conversation,
                        "messages": []
                    }
                
                # Calculate relevance score based on how many times the query appears
                content_lower = message.content.lower()
                query_lower = search_query.strip().lower()
                query_count = content_lower.count(query_lower)
                # Simple relevance: more occurrences = higher relevance, normalized to 0-1
                relevance_score = min(1.0, 0.3 + (query_count * 0.1))
                
                message_dict = message.to_dict()
                message_dict["relevance_score"] = relevance_score
                conversation_groups[conv_uuid]["messages"].append(message_dict)
            
            # Sort messages within each conversation by relevance and recency
            for conv_uuid in conversation_groups:
                conversation_groups[conv_uuid]["messages"].sort(
                    key=lambda x: (x.get("relevance_score", 0), x.get("created_at", "")),
                    reverse=True
                )
                # Limit to top 20 messages per conversation
                conversation_groups[conv_uuid]["messages"] = conversation_groups[conv_uuid]["messages"][:20]
            
            # Format conversations with related messages
            formatted_conversations = []
            for conv_uuid, group_data in conversation_groups.items():
                conversation = group_data["conversation"]
                if conversation:
                    conv_dict = conversation.to_dict()
                    conv_dict["related_messages"] = group_data["messages"]
                    formatted_conversations.append(conv_dict)
            
            # Sort conversations by number of matching messages and most recent message
            formatted_conversations.sort(
                key=lambda x: (
                    len(x.get("related_messages", [])),
                    max(
                        (msg.get("created_at", "") for msg in x.get("related_messages", [])),
                        default=""
                    )
                ),
                reverse=True
            )
            
            # Apply pagination
            total = len(formatted_conversations)
            offset = (page - 1) * per_page
            paginated_conversations = formatted_conversations[offset:offset + per_page]
            total_pages = (total + per_page - 1) // per_page
            
            return {
                "success": True,
                "data": {
                    "items": paginated_conversations,
                    "total": total,
                    "page": page,
                    "per_page": per_page,
                    "total_pages": total_pages
                }
            }
            
        except Exception as e:
            return create_error_response(
                ERROR_EMBEDDING_SEARCH_FAILED,
                custom_message=f"Failed to search conversations: {str(e)}",
                error_id="CONV_SEARCH_003"
            )