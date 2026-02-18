"""
Project Service
Handles business logic for project operations
"""

import logging
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from app.repositories.project_repository import ProjectRepository
from app.repositories.project_file_repository import ProjectFileRepository
from app.repositories.project_conversation_repository import ProjectConversationRepository
from app.repositories.file_repository import FileRepository
from app.services.project_embedding_service import ProjectEmbeddingService
from app.services.file_service import FileService
from app.utils.response_handler import create_error_response
from app.constants.error_types import (
    ERROR_PROJECT_NOT_FOUND,
    ERROR_PROJECT_ACCESS_DENIED,
    ERROR_PROJECT_CREATION_FAILED,
    ERROR_PROJECT_DELETION_FAILED,
    ERROR_PROJECT_UPDATE_FAILED,
    ERROR_EMPTY_PROJECT_NAME,
    ERROR_PROJECT_NAME_TOO_LONG,
    ERROR_PROJECT_FILE_NOT_FOUND,
    ERROR_PROJECT_FILE_CREATION_FAILED,
    ERROR_PROJECT_FILE_DELETE_FAILED,
    ERROR_FILE_NOT_FOUND,
    ERROR_FILE_READ_FAILED,
    ERROR_INVALID_PARAMETER,
    ERROR_PROJECT_CONVERSATION_NOT_FOUND
)

logger = logging.getLogger(__name__)

class ProjectService:
    """
    Service for managing project operations.
    
    This service handles all business logic related to projects including
    creation, retrieval, updating, and deletion of projects.
    """
    
    def __init__(self, db: Session):
        """
        Initialize the project service with database session.
        
        Args:
            db: Database session
        """
        self.db = db
        self.project_repository = ProjectRepository(db)
        self.project_file_repository = ProjectFileRepository(db)
        self.project_conversation_repository = ProjectConversationRepository(db)
        self.file_repository = FileRepository(db)
        self.project_embedding_service = ProjectEmbeddingService(db)
        self.file_service = FileService(db)
        self.valid_order_fields = {"id", "name", "created_at", "updated_at", "created_by"}

    def create_project(self, name: str, created_by: int) -> Dict[str, Any]:
        """
        Create a new project.
        
        Args:
            name: Name of the project
            created_by: ID of the user creating the project
            
        Returns:
            Dict containing project data or error response
        """
        try:
            if not name or not name.strip():
                return create_error_response(
                    ERROR_EMPTY_PROJECT_NAME,
                    error_id="PROJ_CREATE_001"
                )
            
            if len(name.strip()) > 255:
                return create_error_response(
                    ERROR_PROJECT_NAME_TOO_LONG,
                    error_id="PROJ_CREATE_002"
                )
            
            project = self.project_repository.create_project(name, created_by)
            
            self.db.commit()
            
            return {
                "success": True,
                "data": project.to_dict()
            }
            
        except Exception as e:
            self.db.rollback()
            return create_error_response(
                ERROR_PROJECT_CREATION_FAILED,
                error_id="PROJ_CREATE_003"
            )

    def get_projects_for_user(self, user_id: int, page: int = 1, per_page: int = 10, order_by: str = "-created_at") -> Dict[str, Any]:
        """
        Get projects for a specific user with pagination and ordering.
        
        Args:
            user_id: ID of the user
            page: Page number for pagination
            per_page: Number of items per page
            order_by: Field to order by (default: "-created_at" for descending)
            
        Returns:
            Dict containing projects data or error response
        """
        try:
            # Validate order_by parameter
            validation_result = self._validate_order_by(order_by)
            if not validation_result["valid"]:
                return validation_result["error"]
            
            result = self.project_repository.get_projects_for_user(user_id, page, per_page, order_by)
            
            return {
                "success": True,
                "data": {
                    "items": [proj.to_dict() for proj in result["projects"]],
                    "total": result["total"],
                    "page": result["page"],
                    "per_page": result["per_page"],
                    "total_pages": result["total_pages"]
                }
            }
            
        except Exception as e:
            return create_error_response(
                ERROR_PROJECT_CREATION_FAILED,
                error_id="PROJ_GET_001"
            )

    def get_project_by_uuid(self, project_uuid: str, user_id: int) -> Dict[str, Any]:
        """
        Get project by UUID if user is the creator.
        
        Args:
            project_uuid: UUID of the project (decoded)
            user_id: ID of the user requesting access
            
        Returns:
            Dict containing project data or error response
        """
        try:
            project = self.project_repository.get_project_by_uuid(project_uuid)
            
            if not project:
                return create_error_response(
                    ERROR_PROJECT_NOT_FOUND,
                    error_id="PROJ_GET_002"
                )
            
            if not self.project_repository.check_user_is_creator(project.id, user_id):
                return create_error_response(
                    ERROR_PROJECT_ACCESS_DENIED,
                    error_id="PROJ_GET_003"
                )
            
            return {
                "success": True,
                "data": project.to_dict()
            }
            
        except Exception as e:
            return create_error_response(
                ERROR_PROJECT_CREATION_FAILED,
                error_id="PROJ_GET_005"
            )

    def update_project(self, project_uuid: str, new_name: str, user_id: int) -> Dict[str, Any]:
        """
        Update project name if user is the creator.
        
        Args:
            project_uuid: UUID of the project (decoded)
            new_name: New name for the project
            user_id: ID of the user requesting update
            
        Returns:
            Dict containing success status or error response
        """
        try:
            if not new_name or not new_name.strip():
                return create_error_response(
                    ERROR_EMPTY_PROJECT_NAME,
                    error_id="PROJ_UPDATE_001"
                )
            
            if len(new_name.strip()) > 255:
                return create_error_response(
                    ERROR_PROJECT_NAME_TOO_LONG,
                    error_id="PROJ_UPDATE_002"
                )
            
            project = self.project_repository.get_project_by_uuid(project_uuid)
            
            if not project:
                return create_error_response(
                    ERROR_PROJECT_NOT_FOUND,
                    error_id="PROJ_UPDATE_003"
                )
            
            if not self.project_repository.check_user_is_creator(project.id, user_id):
                return create_error_response(
                    ERROR_PROJECT_ACCESS_DENIED,
                    error_id="PROJ_UPDATE_004"
                )
            
            if self.project_repository.update_project_name(project.id, new_name):
                self.db.commit()
                updated_project = self.project_repository.get_project_by_id(project.id)
                return {
                    "success": True,
                    "data": updated_project.to_dict()
                }
            else:
                return create_error_response(
                    ERROR_PROJECT_UPDATE_FAILED,
                    error_id="PROJ_UPDATE_005"
                )
            
        except Exception as e:
            self.db.rollback()
            return create_error_response(
                ERROR_PROJECT_UPDATE_FAILED,
                error_id="PROJ_UPDATE_006"
            )

    def delete_project(self, project_uuid: str, user_id: int) -> Dict[str, Any]:
        """
        Soft delete project if user is the creator.
        
        Args:
            project_uuid: UUID of the project (decoded)
            user_id: ID of the user requesting deletion
            
        Returns:
            Dict containing success status or error response
        """
        try:
            project = self.project_repository.get_project_by_uuid(project_uuid)
            
            if not project:
                return create_error_response(
                    ERROR_PROJECT_NOT_FOUND,
                    error_id="PROJ_DELETE_001"
                )
            
            if not self.project_repository.check_user_is_creator(project.id, user_id):
                return create_error_response(
                    ERROR_PROJECT_ACCESS_DENIED,
                    error_id="PROJ_DELETE_002"
                )
            
            if self.project_repository.soft_delete_project(project.id):
                self.db.commit()
                return {
                    "success": True,
                    "message": "Project deleted successfully"
                }
            else:
                return create_error_response(
                    ERROR_PROJECT_DELETION_FAILED,
                    error_id="PROJ_DELETE_004"
                )
            
        except Exception as e:
            self.db.rollback()
            return create_error_response(
                ERROR_PROJECT_DELETION_FAILED,
                error_id="PROJ_DELETE_005"
            )

    def get_project_conversations(self, project_uuid: str, user_id: int, page: int = 1, per_page: int = 10) -> Dict[str, Any]:
        """
        Get all conversations for a project.
        
        Args:
            project_uuid: UUID of the project (decoded)
            user_id: ID of the user requesting access
            page: Page number for pagination
            per_page: Number of items per page
            
        Returns:
            Dict containing conversations data or error response
        """
        try:
            project = self.project_repository.get_project_by_uuid(project_uuid)
            
            if not project:
                return create_error_response(
                    ERROR_PROJECT_NOT_FOUND,
                    error_id="PROJ_CONV_GET_001"
                )
            
            if not self.project_repository.check_user_is_creator(project.id, user_id):
                return create_error_response(
                    ERROR_PROJECT_ACCESS_DENIED,
                    error_id="PROJ_CONV_GET_002"
                )
            
            result = self.project_conversation_repository.get_project_conversations_by_project_id(
                project.id, page, per_page
            )
            
            conversations_data = []
            for conv in result["conversations"]:
                conversations_data.append({
                    "name": conv.name,
                    "created_at": conv.created_at.isoformat() if conv.created_at else None,
                    "encoded_uuid": conv.to_dict().get("encoded_uuid"),
                    "uuid": conv.to_dict().get("uuid")
                })
            
            return {
                "success": True,
                "data": {
                    "items": conversations_data,
                    "total": result["total"],
                    "page": result["page"],
                    "per_page": result["per_page"],
                    "total_pages": result["total_pages"]
                }
            }
            
        except Exception as e:
            return create_error_response(
                ERROR_PROJECT_CONVERSATION_NOT_FOUND,
                error_id="PROJ_CONV_GET_003"
            )

    async def add_project_file(self, project_uuid: str, file_uuid: str, user_id: int) -> Dict[str, Any]:
        """
        Add a file to a project and create embeddings.
        
        Args:
            project_uuid: UUID of the project (decoded)
            file_uuid: UUID of the file (decoded)
            user_id: ID of the user requesting to add file
            
        Returns:
            Dict containing success status or error response
        """
        try:
            project = self.project_repository.get_project_by_uuid(project_uuid)
            
            if not project:
                return create_error_response(
                    ERROR_PROJECT_NOT_FOUND,
                    error_id="PROJ_FILE_ADD_001"
                )
            
            if not self.project_repository.check_user_is_creator(project.id, user_id):
                return create_error_response(
                    ERROR_PROJECT_ACCESS_DENIED,
                    error_id="PROJ_FILE_ADD_002"
                )
            
            # Get file
            file_result = self.file_repository.get_file_by_uuid(file_uuid)
            if not file_result.get("success"):
                return create_error_response(
                    ERROR_FILE_NOT_FOUND,
                    error_id="PROJ_FILE_ADD_003"
                )
            
            file_data = file_result.get("data")
            file_id = file_data.get("id")
            
            # Check if file already exists in project
            existing_project_file = self.project_file_repository.get_project_file(project.id, file_id)
            if existing_project_file:
                return {
                    "success": True,
                    "message": "File already exists in project",
                    "data": file_data
                }
            
            # Create project file relationship
            project_file = self.project_file_repository.create_project_file(project.id, file_id)
            
            # Read file content and create embeddings
            try:
                from app.services.file_read.file_read_service import FileReadService
                file_read_service = FileReadService(self.db)
                
                # Read file content using FileReadService (handles different storage types and formats)
                file_content_result = await file_read_service.read_file_content(file_uuid)
                
                if file_content_result.get("success") and file_content_result.get("data"):
                    content_data = file_content_result.get("data")
                    file_content = content_data.get("content", "")
                    
                    if file_content:
                        # Create embedding for file content
                        embedding = await self.project_embedding_service.create_file_embedding(
                            file_uuid=file_uuid,
                            project_uuid=project_uuid,
                            content=file_content,
                            content_type="file_content"
                        )
                        
                        if not embedding:
                            logger.warning(f"Failed to create embedding for file {file_uuid} in project {project_uuid}")
                    else:
                        logger.warning(f"No content extracted from file {file_uuid}")
                else:
                    logger.warning(f"Failed to read file content for file {file_uuid}")
            except Exception as e:
                logger.error(f"Failed to read file content or create embedding: {str(e)}")
                # Continue even if embedding creation fails
            
            self.db.commit()
            
            return {
                "success": True,
                "data": file_data
            }
            
        except Exception as e:
            self.db.rollback()
            return create_error_response(
                ERROR_PROJECT_FILE_CREATION_FAILED,
                error_id="PROJ_FILE_ADD_004"
            )

    def get_project_files(self, project_uuid: str, user_id: int, page: int = 1, per_page: int = 20) -> Dict[str, Any]:
        """
        Get all files for a project with pagination.
        
        Args:
            project_uuid: UUID of the project (decoded)
            user_id: ID of the user requesting access
            page: Page number for pagination
            per_page: Number of items per page
            
        Returns:
            Dict containing files data with pagination info or error response
        """
        try:
            project = self.project_repository.get_project_by_uuid(project_uuid)
            
            if not project:
                return create_error_response(
                    ERROR_PROJECT_NOT_FOUND,
                    error_id="PROJ_FILES_GET_001"
                )
            
            if not self.project_repository.check_user_is_creator(project.id, user_id):
                return create_error_response(
                    ERROR_PROJECT_ACCESS_DENIED,
                    error_id="PROJ_FILES_GET_002"
                )
            
            result = self.project_file_repository.get_project_files_by_project_id_paginated(
                project.id, page, per_page
            )
            
            # Get file details for each project file
            files_data = []
            for project_file in result["project_files"]:
                file_result = self.file_repository.get_file_by_id(project_file.file_id)
                if file_result.get("success"):
                    file_data = file_result.get("data")
                    files_data.append(file_data)
            
            return {
                "success": True,
                "data": {
                    "items": files_data,
                    "total": result["total"],
                    "page": result["page"],
                    "per_page": result["per_page"],
                    "total_pages": result["total_pages"]
                }
            }
            
        except Exception as e:
            logger.error(f"Failed to get project files: {str(e)}")
            return create_error_response(
                ERROR_FILE_READ_FAILED,
                error_id="PROJ_FILES_GET_003"
            )

    async def remove_project_file(self, project_uuid: str, file_uuid: str, user_id: int) -> Dict[str, Any]:
        """
        Remove a file from a project and delete embeddings.
        
        Args:
            project_uuid: UUID of the project (decoded)
            file_uuid: UUID of the file (decoded)
            user_id: ID of the user requesting to remove file
            
        Returns:
            Dict containing success status or error response
        """
        try:
            project = self.project_repository.get_project_by_uuid(project_uuid)
            
            if not project:
                return create_error_response(
                    ERROR_PROJECT_NOT_FOUND,
                    error_id="PROJ_FILE_REMOVE_001"
                )
            
            if not self.project_repository.check_user_is_creator(project.id, user_id):
                return create_error_response(
                    ERROR_PROJECT_ACCESS_DENIED,
                    error_id="PROJ_FILE_REMOVE_002"
                )
            
            # Get file
            file_result = self.file_repository.get_file_by_uuid(file_uuid)
            if not file_result.get("success"):
                return create_error_response(
                    ERROR_FILE_NOT_FOUND,
                    error_id="PROJ_FILE_REMOVE_003"
                )
            
            file_data = file_result.get("data")
            file_id = file_data.get("id")
            
            # Check if file exists in project
            project_file = self.project_file_repository.get_project_file(project.id, file_id)
            if not project_file:
                return create_error_response(
                    ERROR_PROJECT_FILE_NOT_FOUND,
                    error_id="PROJ_FILE_REMOVE_004"
                )
            
            # Delete embeddings first
            embedding_deleted = await self.project_embedding_service.delete_file_embeddings(
                project_id=project.id,
                file_id=file_id
            )
            
            if not embedding_deleted:
                logger.warning(f"Failed to delete embeddings for file {file_id} in project {project.id}")
            
            # Soft delete project file relationship
            if self.project_file_repository.soft_delete_project_file(project.id, file_id):
                self.db.commit()
                return {
                    "success": True,
                    "message": "File removed from project successfully"
                }
            else:
                return create_error_response(
                    ERROR_PROJECT_FILE_DELETE_FAILED,
                    error_id="PROJ_FILE_REMOVE_005"
                )
            
        except Exception as e:
            self.db.rollback()
            return create_error_response(
                ERROR_PROJECT_FILE_DELETE_FAILED,
                error_id="PROJ_FILE_REMOVE_006"
            )

    def link_conversation_to_project(self, project_uuid: str, conversation_id: int, user_id: int) -> Dict[str, Any]:
        """
        Link a conversation to a project if not already linked.
        
        Args:
            project_uuid: UUID of the project (decoded)
            conversation_id: ID of the conversation
            user_id: ID of the user requesting to link conversation
            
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
            
            existing_link = self.project_conversation_repository.get_project_conversation(
                project.id, conversation_id
            )
            
            if existing_link:
                return {
                    "success": True,
                    "message": "Conversation already linked to project",
                    "data": existing_link.to_dict()
                }
            
            project_conversation = self.project_conversation_repository.create_project_conversation(
                project.id, conversation_id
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
                ERROR_PROJECT_CREATION_FAILED,
                custom_message="Failed to link conversation to project",
                error_id="PROJ_CONV_LINK_003"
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
                    error_id="PROJ_ORDER_001"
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
                    error_id="PROJ_ORDER_002"
                )
            }
        
        return {"valid": True}


# Import logger at the top level
import logging
logger = logging.getLogger(__name__)

