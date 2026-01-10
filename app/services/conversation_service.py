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
        self.valid_order_fields = {"id", "name", "created_at", "updated_at", "created_by", "last_message_at"}
        # Lazy import project related repositories when needed to avoid circular imports
        from app.repositories.project_repository import ProjectRepository
        from app.repositories.project_conversation_repository import ProjectConversationRepository
        from app.services.uuid_service import uuid_service as _uuid_service
        self._project_repository_class = ProjectRepository
        self._project_conversation_repository_class = ProjectConversationRepository
        self._uuid_service = _uuid_service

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

    def join_conversation(self, conversation_uuid: str, user_id: int) -> Dict[str, Any]:
        """
        Add a user to a conversation if they're not already a participant.
        
        Args:
            conversation_uuid: Decoded UUID of the conversation
            user_id: ID of the user to add
        
        Returns:
            Dict with success status and conversation data or error response
        """
        try:
            conversation = self.conversation_repository.get_conversation_by_uuid(conversation_uuid)
            if not conversation:
                return create_error_response(
                    ERROR_CONVERSATION_NOT_FOUND,
                    error_id="CONV_JOIN_001"
                )

            # If user already has access, return success with conversation
            if self.conversation_repository.check_user_access_to_conversation(conversation.id, user_id):
                return {"success": True, "data": conversation.to_dict()}

            # Add user to conversation users
            self.conversation_repository.add_conversation_users(conversation.id, [user_id])
            self.db.commit()

            return {"success": True, "data": conversation.to_dict()}
        except Exception as e:
            self.db.rollback()
            return create_error_response(
                ERROR_CONVERSATION_CREATION_FAILED,
                custom_message=f"Failed to add user to conversation: {str(e)}",
                error_id="CONV_JOIN_002"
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
    
    def link_conversations(self, conversation_uuid: str, linked_conversation_uuid: str, user_id: int) -> Dict[str, Any]:
        """
        Create a link between two conversations. Caller must be participant of the primary conversation.
        
        Args:
            conversation_uuid: Decoded UUID of the primary conversation
            linked_conversation_uuid: Decoded UUID of the conversation to link
            user_id: ID of the user requesting the link
        """
        try:
            conv = self.conversation_repository.get_conversation_by_uuid(conversation_uuid)
            if not conv:
                return create_error_response(
                    ERROR_CONVERSATION_NOT_FOUND,
                    error_id="CONV_LINK_001"
                )

            if not self.conversation_repository.check_user_access_to_conversation(conv.id, user_id):
                return create_error_response(
                    ERROR_CONVERSATION_ACCESS_DENIED,
                    error_id="CONV_LINK_002"
                )

            linked_conv = self.conversation_repository.get_conversation_by_uuid(linked_conversation_uuid)
            if not linked_conv:
                return create_error_response(
                    ERROR_CONVERSATION_NOT_FOUND,
                    custom_message="Linked conversation not found",
                    error_id="CONV_LINK_003"
                )

            from app.repositories.linked_conversation_repository import LinkedConversationRepository
            linked_repo = LinkedConversationRepository(self.db)
            result = linked_repo.create_link(conv.id, linked_conv.id)
            if not result.get("success"):
                return create_error_response(
                    ERROR_CONVERSATION_CREATION_FAILED,
                    custom_message=result.get("error_message", "Failed to link conversations"),
                    error_id="CONV_LINK_004"
                )

            self.db.commit()
            return {
                "success": True,
                "data": result.get("data")
            }
        except Exception as e:
            self.db.rollback()
            return create_error_response(
                ERROR_CONVERSATION_CREATION_FAILED,
                custom_message=f"Failed to link conversations: {str(e)}",
                error_id="CONV_LINK_005"
            )

    def unlink_conversation(self, conversation_uuid: str, linked_conversation_uuid: str, user_id: int) -> Dict[str, Any]:
        """
        Soft delete a link between two conversations. Caller must be participant of the primary conversation.
        """
        try:
            conv = self.conversation_repository.get_conversation_by_uuid(conversation_uuid, include_deleted=False, include_archived=True)
            if not conv:
                return create_error_response(
                    ERROR_CONVERSATION_NOT_FOUND,
                    error_id="CONV_UNLINK_001"
                )

            if not self.conversation_repository.check_user_access_to_conversation(conv.id, user_id):
                return create_error_response(
                    ERROR_CONVERSATION_ACCESS_DENIED,
                    error_id="CONV_UNLINK_002"
                )

            linked_conv = self.conversation_repository.get_conversation_by_uuid(linked_conversation_uuid)
            if not linked_conv:
                return create_error_response(
                    ERROR_CONVERSATION_NOT_FOUND,
                    custom_message="Linked conversation not found",
                    error_id="CONV_UNLINK_003"
                )

            from app.repositories.linked_conversation_repository import LinkedConversationRepository
            linked_repo = LinkedConversationRepository(self.db)
            result = linked_repo.soft_delete_link(conv.id, linked_conv.id)
            if not result.get("success"):
                return create_error_response(
                    ERROR_CONVERSATION_DELETION_FAILED,
                    custom_message=result.get("error_message", "Failed to unlink conversations"),
                    error_id="CONV_UNLINK_004"
                )

            self.db.commit()
            return {"success": True, "data": result.get("data")}
        except Exception as e:
            self.db.rollback()
            return create_error_response(
                ERROR_CONVERSATION_DELETION_FAILED,
                custom_message=f"Failed to unlink conversations: {str(e)}",
                error_id="CONV_UNLINK_005"
            )

    def get_linked_conversation_uuids(self, conversation_uuid: str) -> List[str]:
        """
        Return encoded UUIDs of conversations linked to the provided conversation (decoded UUID input).
        """
        try:
            conv = self.conversation_repository.get_conversation_by_uuid(conversation_uuid)
            if not conv:
                return []
            from app.repositories.linked_conversation_repository import LinkedConversationRepository
            linked_repo = LinkedConversationRepository(self.db)
            return [uuid for uuid in linked_repo.get_linked_conversation_uuids(conv.id)]
        except Exception:
            return []

    def get_linked_conversations(self, conversation_uuid: str, user_id: int) -> Dict[str, Any]:
        """
        Return minimal linked conversation details for the provided conversation (caller must be participant).
        """
        try:
            conversation = self.conversation_repository.get_conversation_by_uuid(conversation_uuid)
            if not conversation:
                return {
                    "success": False,
                    "error_type": ERROR_CONVERSATION_NOT_FOUND,
                    "error_message": "Conversation not found"
                }

            if not self.conversation_repository.check_user_access_to_conversation(conversation.id, user_id):
                return {
                    "success": False,
                    "error_type": ERROR_CONVERSATION_ACCESS_DENIED,
                    "error_message": "You do not have access to this conversation"
                }

            from app.repositories.linked_conversation_repository import LinkedConversationRepository
            linked_repo = LinkedConversationRepository(self.db)
            linked_uuids = linked_repo.get_linked_conversation_uuids(conversation.id) or []

            items = []
            for lu in linked_uuids:
                conv = self.conversation_repository.get_conversation_by_uuid(lu)
                if not conv:
                    continue
                items.append({
                    "uuid": self._uuid_service.encode_uuid(conv.uuid),
                    "name": conv.name,
                    "created_at": conv.created_at.isoformat() if getattr(conv, "created_at", None) else None
                })

            return {"success": True, "data": {"items": items}}
        except Exception as e:
            return {
                "success": False,
                "error_type": ERROR_CONVERSATION_CREATION_FAILED,
                "error_message": str(e)
            }
    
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

            # Include project-linked conversations that the user can access (e.g., projects created by the user)
            try:
                project_repo = self._project_repository_class(self.db)
                project_conv_repo = self._project_conversation_repository_class(self.db)
                projects_result = project_repo.get_projects_for_user(user_id=user_id, page=1, per_page=100)
                user_projects = projects_result.get("projects", []) if projects_result else []
            except Exception:
                user_projects = []

            project_conv_map = {}  # conversation_id -> project object
            project_conversations_list = []

            try:
                for project in user_projects:
                    proj_conv_result = project_conv_repo.get_project_conversations_by_project_id(project.id, page=1, per_page=100, is_archived=include_archived)
                    proj_convs = proj_conv_result.get("conversations", []) if proj_conv_result else []
                    for proj_conv in proj_convs:
                        # avoid duplicates
                        if not any(c.id == proj_conv.id for c in conversations) and not any(c.id == proj_conv.id for c in project_conversations_list):
                            project_conversations_list.append(proj_conv)
                            project_conv_map[proj_conv.id] = project
            except Exception:
                # If project conversations retrieval fails, continue with regular conversations
                project_conversations_list = []
                project_conv_map = {}

            # Merge regular conversations with project-linked conversations for searching
            if project_conversations_list:
                conversations = conversations + project_conversations_list
            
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
                    # If this conversation is linked to a project, attach minimal project info
                    if conversation.id in project_conv_map:
                        project = project_conv_map.get(conversation.id)
                        try:
                            conv_dict["project"] = {
                                "uuid": self._uuid_service.encode_uuid(project.uuid),
                                "name": project.name,
                                "created_at": project.created_at.isoformat() if getattr(project, "created_at", None) else None
                            }
                        except Exception:
                            conv_dict["project"] = {
                                "uuid": None,
                                "name": project.name if project else None
                            }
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

    async def search_conversations_by_message_deep(
        self,
        user_id: int,
        search_query: str,
        page: int = 1,
        per_page: int = 10,
        include_archived: bool = False,
        top_k_per_conversation: int = 5
    ) -> Dict[str, Any]:
        """
        Search conversations by message content using vector embeddings (deep search).
        For each conversation accessible to the user (including project-linked), uses
        conversation embeddings search to find relevant context and returns conversations
        with related embedding results.
        """
        try:
            if not search_query or not search_query.strip():
                return create_error_response(
                    ERROR_EMPTY_MESSAGE_CONTENT,
                    custom_message="Search query cannot be empty",
                    error_id="CONV_DEEP_SEARCH_001"
                )

            # Get conversations (regular + project-linked) similar to text search method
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

            # Include project-linked conversations
            try:
                project_repo = self._project_repository_class(self.db)
                project_conv_repo = self._project_conversation_repository_class(self.db)
                projects_result = project_repo.get_projects_for_user(user_id=user_id, page=1, per_page=100)
                user_projects = projects_result.get("projects", []) if projects_result else []
            except Exception:
                user_projects = []

            project_conv_map = {}
            project_conversations_list = []
            try:
                for project in user_projects:
                    proj_conv_result = project_conv_repo.get_project_conversations_by_project_id(project.id, page=1, per_page=100, is_archived=include_archived)
                    proj_convs = proj_conv_result.get("conversations", []) if proj_conv_result else []
                    for proj_conv in proj_convs:
                        if not any(c.id == proj_conv.id for c in conversations) and not any(c.id == proj_conv.id for c in project_conversations_list):
                            project_conversations_list.append(proj_conv)
                            project_conv_map[proj_conv.id] = project
            except Exception:
                project_conversations_list = []
                project_conv_map = {}

            if project_conversations_list:
                conversations = conversations + project_conversations_list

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

            # Prepare embedding search across conversations
            from app.services.conversation_embedding_service import ConversationEmbeddingService
            embedding_service = ConversationEmbeddingService(self.db)

            conversation_groups = {}
            for conv in conversations:
                conv_uuid = conv.uuid
                try:
                    print("--------------------------------")
                    print(conv_uuid)
                    print(conv.name)
                    print("--------------------------------")
                    results = await embedding_service.search_conversation_context(
                        conversation_uuid=conv_uuid,
                        query=search_query.strip(),
                        top_k=top_k_per_conversation
                    )
                except Exception:
                    results = []

                if not results:
                    continue

                # normalize and build message-like dicts, but only keep high relevance items
                HIGH_RELEVANCE_THRESHOLD = 0.7
                messages = []
                for res in results:
                    content = res.get("content", "") or res.get("document", "")
                    relevance = None
                    if isinstance(res.get("metadata", {}), dict):
                        relevance = res["metadata"].get("relevance_score")
                    if relevance is None:
                        # derive from distance if available
                        distance = res.get("distance")
                        try:
                            relevance = 1.0 - float(distance) if distance is not None else 0.0
                            if relevance < 0:
                                relevance = 0.0
                        except Exception:
                            relevance = 0.0

                    try:
                        relevance_val = float(relevance) if relevance is not None else 0.0
                    except Exception:
                        relevance_val = 0.0

                    # Only include messages that meet high relevance threshold
                    if relevance_val >= HIGH_RELEVANCE_THRESHOLD:
                        msg = {
                            "content": content,
                            "uuid": res.get("message_uuid") or res.get("metadata", {}).get("message_uuid") or None,
                            "relevance_score": relevance_val,
                            "search_type": res.get("search_type", "vector"),
                            "metadata": res.get("metadata", {})
                        }
                        messages.append(msg)

                # Include conversation only if it has at least one high-relevance message
                if messages:
                    conversation_groups[conv_uuid] = {
                        "conversation": conv,
                        "messages": messages
                    }

            # Format conversations with related messages
            formatted_conversations = []
            for conv_uuid, group_data in conversation_groups.items():
                conversation = group_data["conversation"]
                conv_dict = conversation.to_dict()
                if conversation.id in project_conv_map:
                    project = project_conv_map.get(conversation.id)
                    try:
                        conv_dict["project"] = {
                            "uuid": self._uuid_service.encode_uuid(project.uuid),
                            "name": project.name,
                            "created_at": project.created_at.isoformat() if getattr(project, "created_at", None) else None
                        }
                    except Exception:
                        conv_dict["project"] = {"uuid": None, "name": project.name if project else None}
                conv_dict["related_messages"] = sorted(
                    group_data["messages"],
                    key=lambda x: (x.get("relevance_score") or 0.0),
                    reverse=True
                )[:20]
                formatted_conversations.append(conv_dict)

            # Sort conversations by number of matching messages and top relevance
            formatted_conversations.sort(
                key=lambda x: (
                    len(x.get("related_messages", [])),
                    max((m.get("relevance_score", 0) for m in x.get("related_messages", [])), default=0)
                ),
                reverse=True
            )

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
                custom_message=f"Failed to perform deep search: {str(e)}",
                error_id="CONV_DEEP_SEARCH_002"
            )