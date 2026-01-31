"""
Project Conversation Service
Handles business logic for project-conversation relationship operations
"""

import logging
from typing import Dict, Any
from sqlalchemy.orm import Session
from app.repositories.project_conversation_repository import ProjectConversationRepository
from app.repositories.project_repository import ProjectRepository
from app.repositories.conversation_repository import ConversationRepository
from app.utils.response_handler import create_error_response
from app.constants.error_types import (
    ERROR_PROJECT_NOT_FOUND,
    ERROR_PROJECT_ACCESS_DENIED,
    ERROR_CONVERSATION_NOT_FOUND,
    ERROR_CONVERSATION_ACCESS_DENIED,
    ERROR_PROJECT_CONVERSATION_NOT_FOUND,
    ERROR_PROJECT_CONVERSATION_CREATION_FAILED,
    ERROR_PROJECT_CONVERSATION_DELETE_FAILED,
    ERROR_INVALID_PARAMETER
)

logger = logging.getLogger(__name__)

class ProjectConversationService:
    """
    Service for managing project-conversation relationship operations.
    
    This service handles all business logic related to linking and unlinking
    conversations with projects, including validation and authorization checks.
    """
    
    def __init__(self, db: Session):
        """
        Initialize the project conversation service with database session.
        
        Args:
            db: Database session
        """
        self.db = db
        self.project_conversation_repository = ProjectConversationRepository(db)
        self.project_repository = ProjectRepository(db)
        self.conversation_repository = ConversationRepository(db)

    def link_conversation_to_project(self, project_uuid: str, conversation_uuid: str, user_id: int) -> Dict[str, Any]:
        """
        Link a conversation to a project with authorization checks.
        
        Validates that:
        1. Project exists and belongs to the user
        2. Conversation exists and belongs to the user
        3. Conversation is not already linked to the same project
        4. Removes existing project linkage if conversation is linked to another project
        
        Args:
            project_uuid: UUID of the project (decoded)
            conversation_uuid: UUID of the conversation (decoded)
            user_id: ID of the user requesting to link
            
        Returns:
            Dict containing success status or error response
        """
        try:
            project = self.project_repository.get_project_by_uuid(project_uuid)
            
            if not project:
                return create_error_response(
                    ERROR_PROJECT_NOT_FOUND,
                    error_id="PROJ_CONV_LINK_001"
                )
            
            if not self.project_repository.check_user_is_creator(project.id, user_id):
                return create_error_response(
                    ERROR_PROJECT_ACCESS_DENIED,
                    error_id="PROJ_CONV_LINK_002"
                )
            
            conversation = self.conversation_repository.get_conversation_by_uuid(conversation_uuid)
            
            if not conversation:
                return create_error_response(
                    ERROR_CONVERSATION_NOT_FOUND,
                    error_id="PROJ_CONV_LINK_003"
                )
            
            if not self._check_user_owns_conversation(conversation.id, user_id):
                return create_error_response(
                    ERROR_CONVERSATION_ACCESS_DENIED,
                    error_id="PROJ_CONV_LINK_004"
                )
            
            existing_link = self.project_conversation_repository.get_project_conversation(
                project.id, conversation.id
            )
            
            if existing_link:
                return {
                    "success": True,
                    "message": "Conversation already linked to project",
                    "data": existing_link.to_dict()
                }
            
            existing_project_links = self.project_conversation_repository.get_project_conversations_by_conversation_id(
                conversation.id
            )
            
            if existing_project_links:
                for link in existing_project_links:
                    if not self.project_conversation_repository.soft_delete_project_conversation(
                        link.project_id, conversation.id
                    ):
                        logger.warning(f"Failed to unlink conversation {conversation.id} from project {link.project_id}")
            
            project_conversation = self.project_conversation_repository.create_project_conversation(
                project.id, conversation.id
            )
            
            self.db.commit()
            
            return {
                "success": True,
                "message": "Conversation linked to project successfully",
                "data": project_conversation.to_dict()
            }
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to link conversation to project: {str(e)}")
            return create_error_response(
                ERROR_PROJECT_CONVERSATION_CREATION_FAILED,
                custom_message="Failed to link conversation to project",
                error_id="PROJ_CONV_LINK_005"
            )

    def unlink_conversation_from_project(self, project_uuid: str, conversation_uuid: str, user_id: int) -> Dict[str, Any]:
        """
        Unlink a conversation from a project with authorization checks.
        
        Args:
            project_uuid: UUID of the project (decoded)
            conversation_uuid: UUID of the conversation (decoded)
            user_id: ID of the user requesting to unlink
            
        Returns:
            Dict containing success status or error response
        """
        try:
            project = self.project_repository.get_project_by_uuid(project_uuid)
            
            if not project:
                return create_error_response(
                    ERROR_PROJECT_NOT_FOUND,
                    error_id="PROJ_CONV_UNLINK_001"
                )
            
            if not self.project_repository.check_user_is_creator(project.id, user_id):
                return create_error_response(
                    ERROR_PROJECT_ACCESS_DENIED,
                    error_id="PROJ_CONV_UNLINK_002"
                )
            
            conversation = self.conversation_repository.get_conversation_by_uuid(conversation_uuid)
            
            if not conversation:
                return create_error_response(
                    ERROR_CONVERSATION_NOT_FOUND,
                    error_id="PROJ_CONV_UNLINK_003"
                )
            
            if not self._check_user_owns_conversation(conversation.id, user_id):
                return create_error_response(
                    ERROR_CONVERSATION_ACCESS_DENIED,
                    error_id="PROJ_CONV_UNLINK_004"
                )
            
            existing_link = self.project_conversation_repository.get_project_conversation(
                project.id, conversation.id
            )
            
            if not existing_link:
                return create_error_response(
                    ERROR_PROJECT_CONVERSATION_NOT_FOUND,
                    custom_message="Conversation is not linked to this project",
                    error_id="PROJ_CONV_UNLINK_005"
                )
            
            if self.project_conversation_repository.soft_delete_project_conversation(
                project.id, conversation.id
            ):
                self.db.commit()
                return {
                    "success": True,
                    "message": "Conversation unlinked from project successfully"
                }
            else:
                return create_error_response(
                    ERROR_PROJECT_CONVERSATION_DELETE_FAILED,
                    error_id="PROJ_CONV_UNLINK_006"
                )
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to unlink conversation from project: {str(e)}")
            return create_error_response(
                ERROR_PROJECT_CONVERSATION_DELETE_FAILED,
                custom_message="Failed to unlink conversation from project",
                error_id="PROJ_CONV_UNLINK_007"
            )

    def _check_user_owns_conversation(self, conversation_id: int, user_id: int) -> bool:
        """
        Check if user owns/created a conversation.
        
        Args:
            conversation_id: ID of the conversation
            user_id: ID of the user
            
        Returns:
            bool: True if user owns the conversation, False otherwise
        """
        conversation = self.conversation_repository.get_conversation_by_id(conversation_id)
        return conversation and conversation.created_by == user_id

