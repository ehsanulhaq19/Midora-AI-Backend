"""
Project Embedding Service
Handles business logic for project embeddings and vector database operations
"""

import json
import logging
from typing import List, Optional, Dict, Any, Tuple
from sqlalchemy.orm import Session
from app.repositories.project_embedding_repository import ProjectEmbeddingRepository
from app.services.vector_database_service import vector_db_service
from app.services.uuid_service import UUIDService
from app.models.project_embedding import ProjectEmbedding
from app.core.config import settings

logger = logging.getLogger(__name__)


class ProjectEmbeddingService:
    """
    Service class for project embedding business logic.
    """
    
    def __init__(self, db: Session):
        """
        Initialize ProjectEmbeddingService with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.repository = ProjectEmbeddingRepository(db)
        self.uuid_service = UUIDService()
    
    async def create_file_embedding(self, file_uuid: str, project_uuid: str, 
                                   content: str, content_type: str, 
                                   metadata: Optional[Dict[str, Any]] = None) -> Optional[ProjectEmbedding]:
        """
        Create embedding for a file and store it in both database and vector database.
        
        Args:
            file_uuid: UUID of the file
            project_uuid: UUID of the project
            content: Content text to embed
            content_type: Type of content ('file_content')
            metadata: Optional metadata dictionary
            
        Returns:
            ProjectEmbedding instance if successful, None otherwise
        """
        try:
            # Get project and file information by UUID
            from app.repositories.project_repository import ProjectRepository
            from app.repositories.file_repository import FileRepository
            
            project_repo = ProjectRepository(self.db)
            file_repo = FileRepository(self.db)
            
            project = project_repo.get_project_by_uuid(project_uuid)
            file_result = file_repo.get_file_by_uuid(file_uuid)
            
            if not file_result.get("success"):
                logger.error(f"Failed to get file for embedding - file_uuid: {file_uuid}")
                return None
            
            file_data = file_result.get("data")
            file_id = file_data.get("id")
            
            if not project:
                logger.error(f"Failed to get project for embedding - project_uuid: {project_uuid}")
                return None
            
            # Generate embedding vector
            embedding_vector = await vector_db_service.generate_embedding(content)
            
            # Prepare metadata
            metadata_json = json.dumps(metadata) if metadata else None
            
            # Create database record
            embedding = self.repository.create_embedding(
                content=content,
                content_type=content_type,
                file_id=file_id,
                project_id=project.id,
                embedding_vector=embedding_vector,
                embedding_model=settings.embedding_model,
                embedding_metadata=metadata_json
            )
            
            print("---------embeding--------------")
            if not embedding:
                print("---------embeding fail--------------")
                logger.error(f"Failed to create database record for file {file_uuid}")
                return None
            
            print("---------embeding success--------------", project)
            # Ensure project collection exists in vector database
            await vector_db_service.ensure_project_collection(project.uuid)
            
            # Store in vector database
            vector_metadata = {
                "embedding_id": embedding.id,
                "file_id": file_id,
                "project_id": project.id,
                "created_at": embedding.created_at.isoformat() if embedding.created_at else None
            }
            if metadata:
                vector_metadata.update(metadata)
            
            print("---------vector_metadata--------------", vector_metadata)
            vector_success = await vector_db_service.store_project_embedding(
                project_uuid=project.uuid,
                file_uuid=file_uuid,
                content=content,
                content_type=content_type,
                metadata=vector_metadata
            )
            
            print("---------vector_success--------------", vector_success)
            if not vector_success:
                logger.warning(f"Failed to store embedding in vector database for file {file_uuid}")
            
            logger.info(f"Created embedding for file {file_uuid} in project {project_uuid}")
            return embedding
            
        except Exception as e:
            logger.error(f"Failed to create file embedding: {str(e)}")
            return None
    
    async def search_project_context(self, project_uuid: str, query: str, 
                                    top_k: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Search for relevant context in a project using vector similarity.
        
        Args:
            project_uuid: UUID of the project to search
            query: Query text to search for
            top_k: Number of results to return (defaults to configured value)
            
        Returns:
            List of relevant context with metadata
        """
        try:
            # Get project information by UUID
            from app.repositories.project_repository import ProjectRepository
            project_repo = ProjectRepository(self.db)
            project = project_repo.get_project_by_uuid(project_uuid)
            
            if not project:
                logger.error(f"Project {project_uuid} not found")
                return []
            
            # Search vector database
            similar_vectors = await vector_db_service.search_project_context(
                project_uuid=project.uuid,
                query=query,
                top_k=top_k
            )
            print("-----------similar_vectors----------", similar_vectors)
            # Enhance results with database information
            enhanced_results = []
            for vector_result in similar_vectors:
                try:
                    # Get embedding from database for additional metadata
                    embedding_id = vector_result.get("metadata", {}).get("embedding_id")
                    if embedding_id:
                        embedding = self.repository.get_embedding_by_id(embedding_id)
                        if embedding:
                            enhanced_result = {
                                "id": vector_result["id"],
                                "distance": vector_result.get("distance", 0.0),
                                "content": vector_result.get("document", ""),
                                "content_type": embedding.content_type,
                                "file_id": embedding.file_id,
                                "project_id": embedding.project_id,
                                "created_at": embedding.created_at.isoformat() if embedding.created_at else None,
                                "metadata": vector_result.get("metadata", {}),
                                "search_type": "vector"
                            }
                            enhanced_results.append(enhanced_result)
                except Exception as e:
                    logger.warning(f"Failed to enhance vector result: {str(e)}")
                    # Add basic result if enhancement fails
                    enhanced_results.append({
                        "id": vector_result["id"],
                        "distance": vector_result.get("distance", 0.0),
                        "content": vector_result.get("document", ""),
                        "metadata": vector_result.get("metadata", {}),
                        "search_type": "vector"
                    })
            
            # Sort by relevance (lower distance = more relevant)
            enhanced_results.sort(key=lambda x: x.get("distance", 1.0))
            
            logger.info(f"Found {len(enhanced_results)} relevant contexts for query in project {project_uuid}")
            return enhanced_results
            
        except Exception as e:
            logger.error(f"Failed to search project context: {str(e)}")
            return []
    
    def get_project_embeddings(self, project_id: int) -> List[ProjectEmbedding]:
        """
        Get all embeddings for a project.
        
        Args:
            project_id: ID of the project
            
        Returns:
            List of ProjectEmbedding instances
        """
        try:
            return self.repository.get_embeddings_by_project_id(project_id)
        except Exception as e:
            logger.error(f"Failed to get project embeddings: {str(e)}")
            return []
    
    def get_file_embeddings(self, file_id: int) -> List[ProjectEmbedding]:
        """
        Get all embeddings for a specific file.
        
        Args:
            file_id: ID of the file
            
        Returns:
            List of ProjectEmbedding instances
        """
        try:
            return self.repository.get_embeddings_by_file_id(file_id)
        except Exception as e:
            logger.error(f"Failed to get file embeddings: {str(e)}")
            return []
    
    async def delete_file_embeddings(self, project_id: int, file_id: int) -> bool:
        """
        Delete all embeddings for a specific file in a project from both database and vector database.
        
        Args:
            project_id: ID of the project
            file_id: ID of the file
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            # Get project and file information
            from app.repositories.project_repository import ProjectRepository
            from app.repositories.file_repository import FileRepository
            
            project_repo = ProjectRepository(self.db)
            file_repo = FileRepository(self.db)
            
            project = project_repo.get_project_by_id(project_id)
            if not project:
                logger.error(f"Project {project_id} not found")
                return False
            
            # Get file to get UUID
            embeddings = self.repository.get_embeddings_by_project_and_file(project_id, file_id)
            if not embeddings:
                return True  # No embeddings to delete
            
            file_result = file_repo.get_file_by_uuid(embeddings[0].file.uuid if hasattr(embeddings[0], 'file') and embeddings[0].file else None)
            if not file_result.get("success"):
                # Try to get file by ID directly from repository
                file_data = None
                for emb in embeddings:
                    if hasattr(emb, 'file') and emb.file:
                        file_uuid = emb.file.uuid
                        file_result = file_repo.get_file_by_uuid(file_uuid)
                        if file_result.get("success"):
                            file_data = file_result.get("data")
                            break
                
                if not file_data:
                    logger.error(f"File {file_id} not found")
                    return False
            else:
                file_data = file_result.get("data")
            
            file_uuid = file_data.get("uuid")
            
            # Delete from vector database
            vector_success = await vector_db_service.delete_project_embeddings(
                project_uuid=project.uuid,
                file_uuids=[file_uuid]
            )
            
            if not vector_success:
                logger.warning(f"Failed to delete embeddings from vector database for file {file_id} in project {project_id}")
            
            # Delete from database
            db_success = self.repository.delete_embeddings_by_project_and_file(project_id, file_id)
            
            if db_success:
                logger.info(f"Deleted embeddings for file {file_id} in project {project_id}")
            else:
                logger.error(f"Failed to delete embeddings from database for file {file_id} in project {project_id}")
            
            return db_success
            
        except Exception as e:
            logger.error(f"Failed to delete file embeddings: {str(e)}")
            return False
    
    def get_embedding_by_uuid(self, encoded_uuid: str) -> Optional[ProjectEmbedding]:
        """
        Get embedding by encoded UUID.
        
        Args:
            encoded_uuid: Encoded UUID of the embedding
            
        Returns:
            ProjectEmbedding instance if found, None otherwise
        """
        try:
            return self.repository.get_embedding_by_uuid(encoded_uuid)
        except Exception as e:
            logger.error(f"Failed to get embedding by UUID: {str(e)}")
            return None
    
    def get_embeddings_statistics(self, project_id: int) -> Dict[str, Any]:
        """
        Get statistics about embeddings for a project.
        
        Args:
            project_id: ID of the project
            
        Returns:
            Dictionary with embedding statistics
        """
        try:
            all_embeddings = self.repository.get_embeddings_by_project_id(project_id)
            
            return {
                "total_embeddings": len(all_embeddings),
                "project_id": project_id
            }
        except Exception as e:
            logger.error(f"Failed to get embeddings statistics: {str(e)}")
            return {
                "total_embeddings": 0,
                "project_id": project_id
            }

