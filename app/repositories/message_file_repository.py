"""
MessageFile Repository

Repository for managing MessageFile database operations.
"""

from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_
from app.models.message_file import MessageFile
from app.utils.response_handler import create_error_response, create_success_response
from app.constants.error_types import (
    ERROR_MESSAGE_FILE_NOT_FOUND,
    ERROR_MESSAGE_FILE_CREATION_FAILED,
    ERROR_MESSAGE_FILE_DELETE_FAILED
)


class MessageFileRepository:
    """
    Repository for MessageFile database operations.
    
    Handles all database interactions for the MessageFile model.
    """
    
    def __init__(self, db: Session):
        """
        Initialize MessageFile repository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
    
    def create_message_file(self, message_id: int, file_id: int) -> Dict[str, Any]:
        """
        Create a new message file relationship.
        
        Args:
            message_id: ID of the message
            file_id: ID of the file
            
        Returns:
            Dict containing creation result or error response
        """
        try:
            # Check if relationship already exists
            existing = self.db.query(MessageFile).filter(
                and_(
                    MessageFile.message_id == message_id,
                    MessageFile.file_id == file_id
                )
            ).first()
            
            if existing:
                return create_success_response(existing.to_dict())
            
            # Create new message file relationship
            message_file = MessageFile(
                message_id=message_id,
                file_id=file_id
            )
            
            self.db.add(message_file)
            self.db.commit()
            self.db.refresh(message_file)
            
            return create_success_response(message_file.to_dict())
            
        except Exception as e:
            self.db.rollback()
            return create_error_response(
                ERROR_MESSAGE_FILE_CREATION_FAILED,
                f"Failed to create message file relationship: {str(e)}"
            )
    
    def create_multiple_message_files(self, message_id: int, file_ids: List[int]) -> Dict[str, Any]:
        """
        Create multiple message file relationships.
        
        Args:
            message_id: ID of the message
            file_ids: List of file IDs
            
        Returns:
            Dict containing creation results
        """
        try:
            created_relationships = []
            failed_relationships = []
            
            for file_id in file_ids:
                result = self.create_message_file(message_id, file_id)
                if result.get("success"):
                    created_relationships.append(result.get("data"))
                else:
                    failed_relationships.append({
                        "file_id": file_id,
                        "error": result.get("error_message")
                    })
            
            return create_success_response({
                "created_relationships": created_relationships,
                "failed_relationships": failed_relationships,
                "total_requested": len(file_ids),
                "successful_creations": len(created_relationships),
                "failed_creations": len(failed_relationships)
            })
            
        except Exception as e:
            return create_error_response(
                ERROR_MESSAGE_FILE_CREATION_FAILED,
                f"Failed to create multiple message file relationships: {str(e)}"
            )
    
    def get_message_files_by_message_id(self, message_id: int) -> Dict[str, Any]:
        """
        Get all file relationships for a specific message.
        
        Args:
            message_id: ID of the message
            
        Returns:
            Dict containing message file relationships
        """
        try:
            message_files = self.db.query(MessageFile).filter(
                MessageFile.message_id == message_id
            ).all()
            
            return create_success_response([mf.to_dict() for mf in message_files])
            
        except Exception as e:
            return create_error_response(
                ERROR_MESSAGE_FILE_NOT_FOUND,
                f"Failed to get message files: {str(e)}"
            )
    
    def get_message_files_by_file_id(self, file_id: int) -> Dict[str, Any]:
        """
        Get all message relationships for a specific file.
        
        Args:
            file_id: ID of the file
            
        Returns:
            Dict containing message file relationships
        """
        try:
            message_files = self.db.query(MessageFile).filter(
                MessageFile.file_id == file_id
            ).all()
            
            return create_success_response([mf.to_dict() for mf in message_files])
            
        except Exception as e:
            return create_error_response(
                ERROR_MESSAGE_FILE_NOT_FOUND,
                f"Failed to get file messages: {str(e)}"
            )
    
    def get_message_file_by_ids(self, message_id: int, file_id: int) -> Dict[str, Any]:
        """
        Get a specific message file relationship by message and file IDs.
        
        Args:
            message_id: ID of the message
            file_id: ID of the file
            
        Returns:
            Dict containing message file relationship or error response
        """
        try:
            message_file = self.db.query(MessageFile).filter(
                and_(
                    MessageFile.message_id == message_id,
                    MessageFile.file_id == file_id
                )
            ).first()
            
            if not message_file:
                return create_error_response(
                    ERROR_MESSAGE_FILE_NOT_FOUND,
                    "Message file relationship not found"
                )
            
            return create_success_response(message_file.to_dict())
            
        except Exception as e:
            return create_error_response(
                ERROR_MESSAGE_FILE_NOT_FOUND,
                f"Failed to get message file relationship: {str(e)}"
            )
    
    def delete_message_file(self, message_id: int, file_id: int) -> Dict[str, Any]:
        """
        Delete a message file relationship.
        
        Args:
            message_id: ID of the message
            file_id: ID of the file
            
        Returns:
            Dict containing deletion result
        """
        try:
            message_file = self.db.query(MessageFile).filter(
                and_(
                    MessageFile.message_id == message_id,
                    MessageFile.file_id == file_id
                )
            ).first()
            
            if not message_file:
                return create_error_response(
                    ERROR_MESSAGE_FILE_NOT_FOUND,
                    "Message file relationship not found"
                )
            
            self.db.delete(message_file)
            self.db.commit()
            
            return create_success_response({"deleted": True})
            
        except Exception as e:
            self.db.rollback()
            return create_error_response(
                ERROR_MESSAGE_FILE_DELETE_FAILED,
                f"Failed to delete message file relationship: {str(e)}"
            )
    
    def delete_message_files_by_message_id(self, message_id: int) -> Dict[str, Any]:
        """
        Delete all file relationships for a specific message.
        
        Args:
            message_id: ID of the message
            
        Returns:
            Dict containing deletion result
        """
        try:
            message_files = self.db.query(MessageFile).filter(
                MessageFile.message_id == message_id
            ).all()
            
            deleted_count = 0
            for message_file in message_files:
                self.db.delete(message_file)
                deleted_count += 1
            
            self.db.commit()
            
            return create_success_response({
                "deleted": True,
                "deleted_count": deleted_count
            })
            
        except Exception as e:
            self.db.rollback()
            return create_error_response(
                ERROR_MESSAGE_FILE_DELETE_FAILED,
                f"Failed to delete message files: {str(e)}"
            )
    
    def get_files_for_message(self, message_id: int) -> Dict[str, Any]:
        """
        Get all files associated with a message with file details.
        
        Args:
            message_id: ID of the message
            
        Returns:
            Dict containing files associated with the message
        """
        try:
            from app.models.file import File
            
            files = self.db.query(File).join(MessageFile).filter(
                MessageFile.message_id == message_id
            ).all()
            
            return create_success_response([file.to_dict() for file in files])
            
        except Exception as e:
            return create_error_response(
                ERROR_MESSAGE_FILE_NOT_FOUND,
                f"Failed to get files for message: {str(e)}"
            )
    
    def get_messages_for_file(self, file_id: int) -> Dict[str, Any]:
        """
        Get all messages associated with a file with message details.
        
        Args:
            file_id: ID of the file
            
        Returns:
            Dict containing messages associated with the file
        """
        try:
            from app.models.message import Message
            
            messages = self.db.query(Message).join(MessageFile).filter(
                MessageFile.file_id == file_id
            ).all()
            
            return create_success_response([message.to_dict() for message in messages])
            
        except Exception as e:
            return create_error_response(
                ERROR_MESSAGE_FILE_NOT_FOUND,
                f"Failed to get messages for file: {str(e)}"
            )
