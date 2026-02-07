"""
Message Service
Handles business logic for message operations
"""

import logging
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from app.models.query_usage import MODEL_SELECTION_AUTO
from app.repositories.message_repository import MessageRepository
from app.repositories.conversation_repository import ConversationRepository
from app.utils.response_handler import create_error_response
from app.constants.error_types import (
    ERROR_MESSAGE_NOT_FOUND,
    ERROR_MESSAGE_ACCESS_DENIED,
    ERROR_MESSAGE_CREATION_FAILED,
    ERROR_MESSAGE_DELETION_FAILED,
    ERROR_MESSAGE_UPDATE_FAILED,
    ERROR_EMPTY_MESSAGE_CONTENT,
    ERROR_MESSAGE_CONTENT_TOO_LONG,
    ERROR_CONVERSATION_NOT_FOUND,
    ERROR_CONVERSATION_ACCESS_DENIED
)
from app.schemas.message import MessageData, GroupedMessageItem, MessageResponse
from app.constants.model_constants import MIDORA_AI_MODEL_NAME

logger = logging.getLogger(__name__)

class MessageService:
    """
    Service for managing message operations.
    
    This service handles all business logic related to messages including
    creation, retrieval, updating, and deletion of messages.
    """
    
    def __init__(self, db: Session):
        """
        Initialize the message service with database session.
        
        Args:
            db: Database session
        """
        self.db = db
        self.message_repository = MessageRepository(db)
        self.conversation_repository = ConversationRepository(db)

    def _get_model_name_from_message(self, message, is_response=False) -> Optional[str]:
        """
        Extract model name from message's QueryUsage relationship.
        
        Args:
            message: Message object with loaded QueryUsage relationships
            
        Returns:
            Optional[str]: Model name if found, None otherwise
        """
        if hasattr(message, 'output_query_usages') and message.output_query_usages:
            # Get the first QueryUsage record (there should typically be only one)
            query_usage = message.output_query_usages[0]
            return MIDORA_AI_MODEL_NAME if is_response and query_usage.model_selection_type == MODEL_SELECTION_AUTO else query_usage.selected_model
        return None

    def create_message(self, content: str, sender_id: int, conversation_uuid: str, parent_message_id: int = None) -> Dict[str, Any]:
        """
        Create a new message in a conversation.
        
        Supports automatic content splitting for messages exceeding 20000 characters:
        - Content up to 20000 characters is stored in the 'content' field
        - Remaining content (up to 20000 more) is stored in the 'content_2' field
        - Maximum total message content: 40000 characters
        
        Args:
            content: Content of the message (max 40000 characters)
            sender_id: ID of the user sending the message
            conversation_uuid: UUID of the conversation (decoded)
            parent_message_id: ID of the parent message (optional)
            
        Returns:
            Dict containing message data or error response
        """
        try:
            if not content or not content.strip():
                return create_error_response(
                    ERROR_EMPTY_MESSAGE_CONTENT,
                    error_id="MSG_CREATE_001"
                )
            
            if len(content.strip()) > 40000:
                return create_error_response(
                    ERROR_MESSAGE_CONTENT_TOO_LONG,
                    error_id="MSG_CREATE_002"
                )
            
            conversation = self.conversation_repository.get_conversation_by_uuid(conversation_uuid)
            
            if not conversation:
                return create_error_response(
                    ERROR_CONVERSATION_NOT_FOUND,
                    error_id="MSG_CREATE_003"
                )
            
            if not self.conversation_repository.check_user_access_to_conversation(conversation.id, sender_id):
                return create_error_response(
                    ERROR_CONVERSATION_ACCESS_DENIED,
                    error_id="MSG_CREATE_004"
                )
            
            message = self.message_repository.create_message(content, sender_id, conversation.id, parent_message_id)
            
            participant_ids = self.conversation_repository.get_conversation_participants(conversation.id)
            self.message_repository.add_message_users(message.id, participant_ids)
            
            self.db.commit()
            
            sender = message.sender
            message_dict = message.to_dict()
            message_dict["model_name"] = self._get_model_name_from_message(message)
            
            response_data = MessageData(
                **message_dict
            ).model_dump()
            
            return {
                "success": True,
                "data": response_data
            }
            
        except Exception as e:
            self.db.rollback()
            return create_error_response(
                ERROR_MESSAGE_CREATION_FAILED,
                error_id="MSG_CREATE_006"
            )

    def get_messages_for_conversation(self, conversation_uuid: str, user_id: int, page: int = 1, per_page: int = 20, order_by: str = "-created_at") -> Dict[str, Any]:
        """
        Get messages for a specific conversation with pagination and ordering.
        
        Args:
            conversation_uuid: UUID of the conversation (decoded)
            user_id: ID of the user requesting messages
            page: Page number for pagination
            per_page: Number of items per page
            order_by: Order by field with optional '-' prefix for descending
            
        Returns:
            Dict containing messages data or error response
        """
        try:
            conversation = self.conversation_repository.get_conversation_by_uuid(conversation_uuid)
            
            if not conversation:
                return create_error_response(
                    ERROR_CONVERSATION_NOT_FOUND,
                    error_id="MSG_GET_001"
                )
            
            if not self.conversation_repository.check_user_access_to_conversation(conversation.id, user_id):
                return create_error_response(
                    ERROR_CONVERSATION_ACCESS_DENIED,
                    error_id="MSG_GET_002"
                )
            
            result = self.message_repository.get_messages_for_conversation(conversation.id, user_id, page, per_page, order_by)
            
            message_items = []
            for msg in result["messages"]:
                message_dict = msg.to_dict()
                message_dict["model_name"] = self._get_model_name_from_message(msg)
                message_items.append(MessageData(**message_dict).model_dump())
                
            return {
                "success": True,
                "data": {
                    "items": message_items,
                    "total": result["total"],
                    "page": result["page"],
                    "per_page": result["per_page"],
                    "total_pages": result["total_pages"]
                }
            }
            
        except Exception as e:
            return create_error_response(
                ERROR_MESSAGE_CREATION_FAILED,
                error_id="MSG_GET_004"
            )

    def get_grouped_messages_for_conversation(self, conversation_uuid: str, user_id: int, page: int = 1, per_page: int = 20, order_by: str = "-created_at") -> Dict[str, Any]:
        """
        Get grouped messages for a specific conversation with pagination and ordering.
        Messages are grouped by parent_message_id, treating each group as a single pagination item.
        
        Args:
            conversation_uuid: UUID of the conversation (decoded)
            user_id: ID of the user requesting messages
            page: Page number for pagination
            per_page: Number of items per page
            order_by: Order by field with optional '-' prefix for descending
            
        Returns:
            Dict containing grouped messages data or error response
        """
        try:
            conversation = self.conversation_repository.get_conversation_by_uuid(conversation_uuid)
            
            if not conversation:
                return create_error_response(
                    ERROR_CONVERSATION_NOT_FOUND,
                    error_id="MSG_GET_GROUPED_001"
                )
            
            if not self.conversation_repository.check_user_access_to_conversation(conversation.id, user_id):
                return create_error_response(
                    ERROR_CONVERSATION_ACCESS_DENIED,
                    error_id="MSG_GET_GROUPED_002"
                )
            
            result = self.message_repository.get_grouped_messages_for_conversation(conversation.id, user_id, page, per_page, order_by)
            
            grouped_items = []
            for group in result["grouped_items"]:
                # Convert messages in the group to MessageResponse format
                message_items = []
                for msg in group["messages"]:
                    message_dict = msg.to_dict()
                    message_dict["model_name"] = self._get_model_name_from_message(msg, is_response=True)
                    message_items.append(MessageResponse(**message_dict).model_dump())
                
                # Get parent message UUID if it exists
                parent_message_uuid = None
                if group["parent_message_id"]:
                    parent_message = self.message_repository.get_message_by_id(group["parent_message_id"])
                    if parent_message:
                        parent_message_dict = parent_message.to_dict()
                        parent_message_uuid = parent_message_dict["encoded_uuid"]
                
                grouped_item = GroupedMessageItem(
                    type=group["type"],
                    messages=message_items,
                    parent_message_uuid=parent_message_uuid
                )
                grouped_items.append(grouped_item.model_dump())
                
            return {
                "success": True,
                "data": {
                    "items": grouped_items,
                    "total": result["total"],
                    "page": result["page"],
                    "per_page": result["per_page"],
                    "total_pages": result["total_pages"]
                }
            }
            
        except Exception as e:
            return create_error_response(
                ERROR_MESSAGE_CREATION_FAILED,
                error_id="MSG_GET_GROUPED_004"
            )

    def get_grouped_messages_for_conversation_public(self, conversation_uuid: str, page: int = 1, per_page: int = 20, order_by: str = "-created_at") -> Dict[str, Any]:
        """
        Public variant of grouped messages retrieval that does not require user access check.
        Useful for read-only public previews when caller is validated by domain middleware.
        """
        try:
            conversation = self.conversation_repository.get_conversation_by_uuid(conversation_uuid)
            
            if not conversation:
                return create_error_response(
                    ERROR_CONVERSATION_NOT_FOUND,
                    error_id="MSG_GET_GROUPED_PUBLIC_001"
                )

            # Use repository to prepare grouped items (repository implementation does not depend on user_id)
            result = self.message_repository.get_grouped_messages_for_conversation(conversation.id, 0, page, per_page, order_by)

            # Map repository grouped structure to response schema format
            grouped_items = []
            for group in result.get("grouped_items", []):
                message_items = []
                for msg in group.get("messages", []):
                    message_dict = msg.to_dict()
                    message_dict["model_name"] = self._get_model_name_from_message(msg, is_response=True)
                    message_items.append(MessageResponse(**message_dict).model_dump())

                parent_message_uuid = None
                if group.get("parent_message_id"):
                    parent_message = self.message_repository.get_message_by_id(group["parent_message_id"])
                    if parent_message:
                        parent_message_uuid = parent_message.to_dict().get("encoded_uuid")

                grouped_items.append(GroupedMessageItem(
                    type=group.get("type"),
                    messages=message_items,
                    parent_message_uuid=parent_message_uuid
                ).model_dump())

            return {
                "success": True,
                "data": {
                    "items": grouped_items,
                    "total": result.get("total", 0),
                    "page": result.get("page", page),
                    "per_page": result.get("per_page", per_page),
                    "total_pages": result.get("total_pages", 0)
                }
            }
        except Exception as e:
            print(f"Error getting grouped messages for conversation public: {e}")
            return create_error_response(
                ERROR_MESSAGE_CREATION_FAILED,
                error_id="MSG_GET_GROUPED_PUBLIC_002"
            )

    def update_message(self, message_uuid: str, content: str, user_id: int) -> Dict[str, Any]:
        """
        Update a message if user is the sender.
        
        Supports automatic content splitting for messages exceeding 20000 characters:
        - Content up to 20000 characters is stored in the 'content' field
        - Remaining content (up to 20000 more) is stored in the 'content_2' field
        - Maximum total message content: 40000 characters
        
        Args:
            message_uuid: UUID of the message (decoded)
            content: New content for the message (max 40000 characters)
            user_id: ID of the user requesting update
            
        Returns:
            Dict containing updated message data or error response
        """
        try:
            if not content or not content.strip():
                return create_error_response(
                    ERROR_EMPTY_MESSAGE_CONTENT,
                    error_id="MSG_UPDATE_001"
                )
            
            if len(content.strip()) > 40000:
                return create_error_response(
                    ERROR_MESSAGE_CONTENT_TOO_LONG,
                    error_id="MSG_UPDATE_002"
                )
            
            message = self.message_repository.get_message_by_uuid(message_uuid)
            
            if not message:
                return create_error_response(
                    ERROR_MESSAGE_NOT_FOUND,
                    error_id="MSG_UPDATE_003"
                )
            
            if not self.message_repository.check_user_is_sender(message.id, user_id):
                return create_error_response(
                    ERROR_MESSAGE_ACCESS_DENIED,
                    error_id="MSG_UPDATE_004"
                )
            
            if self.message_repository.update_message_content(message.id, content):
                self.db.commit()
                message_dict = message.to_dict()
                message_dict["model_name"] = self._get_model_name_from_message(message)
                return {
                    "success": True,
                    "data": message_dict
                }
            else:
                return create_error_response(
                    ERROR_MESSAGE_UPDATE_FAILED,
                    error_id="MSG_UPDATE_006"
                )
            
        except Exception as e:
            self.db.rollback()
            return create_error_response(
                ERROR_MESSAGE_UPDATE_FAILED,
                error_id="MSG_UPDATE_006"
            )

    def delete_message(self, message_uuid: str, user_id: int) -> Dict[str, Any]:
        """
        Delete a message if user is the sender.
        
        Args:
            message_uuid: UUID of the message (decoded)
            user_id: ID of the user requesting deletion
            
        Returns:
            Dict containing success status or error response
        """
        try:
            message = self.message_repository.get_message_by_uuid(message_uuid)
            
            if not message:
                return create_error_response(
                    ERROR_MESSAGE_NOT_FOUND,
                    error_id="MSG_DELETE_001"
                )
            
            if not self.message_repository.check_user_is_sender(message.id, user_id):
                return create_error_response(
                    ERROR_MESSAGE_ACCESS_DENIED,
                    error_id="MSG_DELETE_002"
                )
            
            if self.message_repository.delete_message(message.id):
                self.db.commit()
                return {
                    "success": True,
                    "message": "Message deleted successfully"
                }
            else:
                return create_error_response(
                    ERROR_MESSAGE_DELETION_FAILED,
                    error_id="MSG_DELETE_004"
                )
            
        except Exception as e:
            self.db.rollback()
            return create_error_response(
                ERROR_MESSAGE_DELETION_FAILED,
                error_id="MSG_DELETE_004"
            )

    def get_message_for_regeneration(self, message_uuid: str, user_id: int) -> Dict[str, Any]:
        """
        Get a message and its parent message for regeneration purposes.
        
        Args:
            message_uuid: UUID of the message (decoded)
            user_id: ID of the user requesting the message
            
        Returns:
            Dict containing parent message data or error response
        """
        try:
            message = self.message_repository.get_message_by_uuid(message_uuid)
            
            if not message:
                return create_error_response(
                    ERROR_MESSAGE_NOT_FOUND,
                    error_id="MSG_REGENERATE_001"
                )
            
            if not self.conversation_repository.check_user_access_to_conversation(message.conversation_id, user_id):
                return create_error_response(
                    ERROR_MESSAGE_ACCESS_DENIED,
                    error_id="MSG_REGENERATE_002"
                )
            
            parent_message = None
            if message.parent_message_id:
                parent_message = self.message_repository.get_message_by_id(message.parent_message_id)
                if not parent_message:
                    return create_error_response(
                        ERROR_MESSAGE_NOT_FOUND,
                        error_id="MSG_REGENERATE_003"
                    )
            else:
                return create_error_response(
                    ERROR_MESSAGE_NOT_FOUND,
                    error_id="MSG_REGENERATE_004",
                    custom_message="Message has no parent message for regeneration"
                )
            
            parent_message_dict = parent_message.to_dict()
            parent_message_dict["model_name"] = self._get_model_name_from_message(parent_message)
            
            current_message_dict = message.to_dict()
            current_message_dict["model_name"] = self._get_model_name_from_message(message)
            
            return {
                "success": True,
                "data": {
                    "parent_message": MessageData(**parent_message_dict).model_dump(),
                    "current_message": MessageData(**current_message_dict).model_dump()
                }
            }
            
        except Exception as e:
            return create_error_response(
                ERROR_MESSAGE_NOT_FOUND,
                error_id="MSG_REGENERATE_005"
            )

    def get_message_by_uuid(self, message_uuid: str) -> Dict[str, Any]:
        """
        Get message ID by UUID.
        
        Args:
            message_uuid: UUID of the message (decoded)
            
        Returns:
            Dict containing message ID or error response
        """
        try:
            message = self.message_repository.get_message_by_uuid(message_uuid)
            
            if not message:
                return create_error_response(
                    ERROR_MESSAGE_NOT_FOUND,
                    error_id="MSG_GET_ID_001"
                )
            
            return {
                "success": True,
                "data": MessageData(**message.to_dict()).model_dump()
            }
            
        except Exception as e:
            return create_error_response(
                ERROR_MESSAGE_NOT_FOUND,
                error_id="MSG_GET_ID_002"
            )

    def get_messages_by_conversation_uuid(self, conversation_uuid: str, limit: int = 10) -> Dict[str, Any]:
        """
        Get recent messages for a conversation by UUID with limit.
        
        Args:
            conversation_uuid: UUID of the conversation
            limit: Maximum number of messages to return
            
        Returns:
            Dict[str, Any]: Response containing success status and message data
        """
        try:
            # Get messages from repository
            messages = self.message_repository.get_messages_by_conversation_uuid(conversation_uuid, limit)
            
            # Convert messages to response format
            message_data = []
            for message in messages:
                # Combine content and content_2
                full_content = message.content
                if message.content_2:
                    full_content += message.content_2
                    
                message_data.append({
                    "id": message.id,
                    "uuid": message.uuid,
                    "content": full_content,
                    "sender_id": message.sender_id,
                    "conversation_id": message.conversation_id,
                    "parent_message_id": message.parent_message_id,
                    "created_at": message.created_at.isoformat() if message.created_at else None,
                    "updated_at": message.updated_at.isoformat() if message.updated_at else None
                })
            
            return {
                "success": True,
                "data": message_data
            }
            
        except Exception as e:
            return create_error_response(
                ERROR_MESSAGE_NOT_FOUND,
                error_id="MSG_GET_CONV_UUID_001"
            )
    