"""
Project Embedding Repository
Handles database operations for project embeddings
"""

import logging
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_
from app.models.project_embedding import ProjectEmbedding
from app.services.uuid_service import UUIDService

logger = logging.getLogger(__name__)


class ProjectEmbeddingRepository:
    """
    Repository class for project embedding database operations.
    """
    
    def __init__(self, db: Session):
        """
        Initialize ProjectEmbeddingRepository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.uuid_service = UUIDService()
    
    def create_embedding(self, content: str, content_type: str, file_id: int, 
                        project_id: int, embedding_vector: List[float], 
                        embedding_model: str, embedding_metadata: Optional[str] = None) -> Optional[ProjectEmbedding]:
        """
        Create a new project embedding record.
        
        Args:
            content: Content text that was embedded
            content_type: Type of content ('file_content')
            file_id: ID of the associated file
            project_id: ID of the associated project
            embedding_vector: Vector representation of the content
            embedding_model: Model used to generate the embedding
            embedding_metadata: Optional metadata as JSON string
            
        Returns:
            ProjectEmbedding instance if successful, None otherwise
        """
        try:
            embedding = ProjectEmbedding(
                content=content,
                content_type=content_type,
                file_id=file_id,
                project_id=project_id,
                embedding_vector=embedding_vector,
                embedding_model=embedding_model,
                embedding_metadata=embedding_metadata
            )
            
            self.db.add(embedding)
            self.db.commit()
            self.db.refresh(embedding)
            
            logger.info(f"Created project embedding for file {file_id} in project {project_id}")
            return embedding
        except Exception as e:
            logger.error(f"Failed to create project embedding: {str(e)}")
            self.db.rollback()
            return None
    
    def get_embedding_by_id(self, embedding_id: int) -> Optional[ProjectEmbedding]:
        """
        Get project embedding by ID.
        
        Args:
            embedding_id: ID of the embedding
            
        Returns:
            ProjectEmbedding instance if found, None otherwise
        """
        try:
            return self.db.query(ProjectEmbedding).filter(
                ProjectEmbedding.id == embedding_id
            ).first()
        except Exception as e:
            logger.error(f"Failed to get embedding by ID {embedding_id}: {str(e)}")
            return None
    
    def get_embedding_by_uuid(self, encoded_uuid: str) -> Optional[ProjectEmbedding]:
        """
        Get project embedding by encoded UUID.
        
        Args:
            encoded_uuid: Encoded UUID of the embedding
            
        Returns:
            ProjectEmbedding instance if found, None otherwise
        """
        try:
            decoded_uuid = self.uuid_service.decode_uuid(encoded_uuid)
            return self.db.query(ProjectEmbedding).filter(
                ProjectEmbedding.uuid == decoded_uuid
            ).first()
        except Exception as e:
            logger.error(f"Failed to get embedding by UUID {encoded_uuid}: {str(e)}")
            return None
    
    def get_embeddings_by_file_id(self, file_id: int) -> List[ProjectEmbedding]:
        """
        Get all embeddings for a specific file.
        
        Args:
            file_id: ID of the file
            
        Returns:
            List of ProjectEmbedding instances
        """
        try:
            return self.db.query(ProjectEmbedding).filter(
                ProjectEmbedding.file_id == file_id
            ).all()
        except Exception as e:
            logger.error(f"Failed to get embeddings by file ID {file_id}: {str(e)}")
            return []
    
    def get_embeddings_by_project_id(self, project_id: int) -> List[ProjectEmbedding]:
        """
        Get all embeddings for a specific project.
        
        Args:
            project_id: ID of the project
            
        Returns:
            List of ProjectEmbedding instances
        """
        try:
            return self.db.query(ProjectEmbedding).filter(
                ProjectEmbedding.project_id == project_id
            ).all()
        except Exception as e:
            logger.error(f"Failed to get embeddings by project ID {project_id}: {str(e)}")
            return []
    
    def get_embeddings_by_project_and_file(self, project_id: int, file_id: int) -> List[ProjectEmbedding]:
        """
        Get all embeddings for a specific project and file combination.
        
        Args:
            project_id: ID of the project
            file_id: ID of the file
            
        Returns:
            List of ProjectEmbedding instances
        """
        try:
            return self.db.query(ProjectEmbedding).filter(
                and_(
                    ProjectEmbedding.project_id == project_id,
                    ProjectEmbedding.file_id == file_id
                )
            ).all()
        except Exception as e:
            logger.error(f"Failed to get embeddings by project {project_id} and file {file_id}: {str(e)}")
            return []
    
    def delete_embeddings_by_file_id(self, file_id: int) -> bool:
        """
        Delete all embeddings for a specific file.
        
        Args:
            file_id: ID of the file
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            embeddings = self.get_embeddings_by_file_id(file_id)
            for embedding in embeddings:
                self.db.delete(embedding)
            
            self.db.commit()
            logger.info(f"Deleted {len(embeddings)} embeddings for file {file_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete embeddings for file {file_id}: {str(e)}")
            self.db.rollback()
            return False
    
    def delete_embeddings_by_project_id(self, project_id: int) -> bool:
        """
        Delete all embeddings for a specific project.
        
        Args:
            project_id: ID of the project
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            embeddings = self.get_embeddings_by_project_id(project_id)
            for embedding in embeddings:
                self.db.delete(embedding)
            
            self.db.commit()
            logger.info(f"Deleted {len(embeddings)} embeddings for project {project_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete embeddings for project {project_id}: {str(e)}")
            self.db.rollback()
            return False
    
    def delete_embeddings_by_project_and_file(self, project_id: int, file_id: int) -> bool:
        """
        Delete all embeddings for a specific project and file combination.
        
        Args:
            project_id: ID of the project
            file_id: ID of the file
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            embeddings = self.get_embeddings_by_project_and_file(project_id, file_id)
            for embedding in embeddings:
                self.db.delete(embedding)
            
            self.db.commit()
            logger.info(f"Deleted {len(embeddings)} embeddings for project {project_id} and file {file_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete embeddings for project {project_id} and file {file_id}: {str(e)}")
            self.db.rollback()
            return False

