"""
Message Service
Handles business logic for message operations
"""

from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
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
from app.schemas.message import MessageData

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

    def create_message(self, content: str, sender_id: int, conversation_uuid: str) -> Dict[str, Any]:
        """
        Create a new message in a conversation.
        
        Args:
            content: Content of the message
            sender_id: ID of the user sending the message
            conversation_uuid: UUID of the conversation (decoded)
            
        Returns:
            Dict containing message data or error response
        """
        try:
            if not content or not content.strip():
                return create_error_response(
                    ERROR_EMPTY_MESSAGE_CONTENT,
                    error_id="MSG_CREATE_001"
                )
            
            if len(content.strip()) > 10000:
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
            
            message = self.message_repository.create_message(content, sender_id, conversation.id)
            
            participant_ids = self.conversation_repository.get_conversation_participants(conversation.id)
            self.message_repository.add_message_users(message.id, participant_ids)
            
            self.db.commit()
            
            
            sender = message.sender
            return {
                "success": True,
                "data": MessageData(
                    **message.to_dict()
                ).model_dump()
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
                message_items.append(MessageData(**msg.to_dict()).model_dump())
                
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

    def update_message(self, message_uuid: str, content: str, user_id: int) -> Dict[str, Any]:
        """
        Update a message if user is the sender.
        
        Args:
            message_uuid: UUID of the message (decoded)
            content: New content for the message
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
            
            if len(content.strip()) > 10000:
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
                return {
                    "success": True,
                    "data": message.to_dict()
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