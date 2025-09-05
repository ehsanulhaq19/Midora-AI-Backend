"""
Conversation Service
Handles business logic for conversation operations
"""

from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from app.repositories.conversation_repository import ConversationRepository
from app.utils.response_handler import create_legacy_error_response as create_error_response
from app.constants.error_types import (
    ERROR_CONVERSATION_NOT_FOUND,
    ERROR_CONVERSATION_ACCESS_DENIED,
    ERROR_CONVERSATION_CREATION_FAILED,
    ERROR_CONVERSATION_DELETION_FAILED,
    ERROR_EMPTY_CONVERSATION_NAME,
    ERROR_CONVERSATION_NAME_TOO_LONG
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

    def get_conversations_for_user(self, user_id: int, page: int = 1, per_page: int = 10) -> Dict[str, Any]:
        """
        Get conversations for a specific user with pagination.
        
        Args:
            user_id: ID of the user
            page: Page number for pagination
            per_page: Number of items per page
            
        Returns:
            Dict containing conversations data or error response
        """
        try:
            result = self.conversation_repository.get_conversations_for_user(user_id, page, per_page)
            
            return {
                "success": True,
                "data": {
                    "conversations": [conv.to_dict() for conv in result["conversations"]],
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

    def delete_conversation(self, conversation_uuid: str, user_id: int) -> Dict[str, Any]:
        """
        Delete conversation if user is the creator.
        
        Args:
            conversation_uuid: UUID of the conversation (decoded)
            user_id: ID of the user requesting deletion
            
        Returns:
            Dict containing success status or error response
        """
        try:
            conversation = self.conversation_repository.get_conversation_by_uuid(conversation_uuid)
            
            if not conversation:
                return create_error_response(
                    ERROR_CONVERSATION_NOT_FOUND,
                    error_id="CONV_DELETE_001"
                )
            
            if not self.conversation_repository.check_user_is_creator(conversation.id, user_id):
                return create_error_response(
                    ERROR_CONVERSATION_ACCESS_DENIED,
                    error_id="CONV_DELETE_002"
                )
            
            if self.conversation_repository.delete_conversation(conversation.id):
                self.db.commit()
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