from typing import Dict, Any
from sqlalchemy.orm import Session
from app.models.file import File
from app.constants.error_types import ERROR_DATABASE_QUERY_FAILED
from app.utils.response_handler import create_error_response

class FileRepository:
    """
    Repository for file database operations.
    
    This repository handles file creation in the database.
    """
    
    def __init__(self, db: Session):
        """
        Initialize file repository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
    
    def create_file(self, file_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a new file record in the database.
        
        Args:
            file_data: Dictionary containing file information
            
        Returns:
            Dict containing the created file data or error response
        """
        try:
            file_record = File(**file_data)
            self.db.add(file_record)
            self.db.commit()
            self.db.refresh(file_record)
            
            return {
                "success": True,
                "data": file_record.to_dict()
            }
        except Exception as e:
            self.db.rollback()
            return create_error_response(
                ERROR_DATABASE_QUERY_FAILED,
                f"Failed to create file record: {str(e)}"
            )
    
    def get_file_by_uuid(self, uuid: str) -> Dict[str, Any]:
        """
        Get a file record by UUID.
        
        Args:
            uuid: File UUID
            
        Returns:
            Dict containing the file data or error response
        """
        try:
            file_record = self.db.query(File).filter(File.uuid == uuid).first()
            
            if file_record:
                return {
                    "success": True,
                    "data": file_record.to_dict()
                }
            else:
                return {
                    "success": False,
                    "error_message": "File not found"
                }
        except Exception as e:
            return create_error_response(
                ERROR_DATABASE_QUERY_FAILED,
                f"Failed to get file by UUID: {str(e)}"
            )
    
    def get_file_by_id(self, file_id: int) -> Dict[str, Any]:
        """
        Get a file record by ID.
        
        Args:
            file_id: File ID
            
        Returns:
            Dict containing the file data or error response
        """
        try:
            file_record = self.db.query(File).filter(File.id == file_id).first()
            
            if file_record:
                return {
                    "success": True,
                    "data": file_record.to_dict()
                }
            else:
                return {
                    "success": False,
                    "error_message": "File not found"
                }
        except Exception as e:
            return create_error_response(
                ERROR_DATABASE_QUERY_FAILED,
                f"Failed to get file by ID: {str(e)}"
            )
    
    def get_file_by_encoded_uuid(self, encoded_uuid: str) -> Dict[str, Any]:
        """
        Get a file record by encoded UUID.
        
        Args:
            encoded_uuid: Encoded file UUID
            
        Returns:
            Dict containing the file data or error response
        """
        try:
            from app.services.uuid_service import UUIDService
            uuid_service = UUIDService()
            decoded_uuid = uuid_service.decode_uuid(encoded_uuid)
            return self.get_file_by_uuid(decoded_uuid)
        except Exception as e:
            return create_error_response(
                ERROR_DATABASE_QUERY_FAILED,
                f"Failed to get file by encoded UUID: {str(e)}"
            )
    
