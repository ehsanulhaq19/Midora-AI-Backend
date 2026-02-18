"""
Conversation Service
Handles business logic for conversation operations
"""

from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from app.repositories.conversation_repository import ConversationRepository
from app.utils.response_handler import create_error_response
from app.constants.error_types import (
    ERROR_CONVERSATION_NOT_FOUND,
    ERROR_CONVERSATION_ACCESS_DENIED,
    ERROR_CONVERSATION_CREATION_FAILED,
    ERROR_CONVERSATION_DELETION_FAILED,
    ERROR_EMPTY_CONVERSATION_NAME,
    ERROR_CONVERSATION_NAME_TOO_LONG,
    ERROR_INVALID_PARAMETER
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