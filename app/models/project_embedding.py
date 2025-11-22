from sqlalchemy import Column, String, Integer, ForeignKey, Text, ARRAY, Float
from sqlalchemy.orm import relationship
from app.models.base import BaseModel

class ProjectEmbedding(BaseModel):
    """
    Project Embedding model representing file embeddings for vector search within projects.
    
    Inherits from BaseModel to get id, uuid, created_at, and updated_at fields.
    Contains embedding-specific fields like content, vector, and metadata.
    """
    __tablename__ = "project_embeddings"

    content = Column(Text, nullable=False)
    content_type = Column(String(50), nullable=False)  # 'file_content'
    file_id = Column(Integer, ForeignKey("files.id"), nullable=False)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    embedding_vector = Column(ARRAY(Float), nullable=False)
    embedding_model = Column(String(100), nullable=False)
    embedding_metadata = Column(Text, nullable=True)  # JSON string for additional metadata
    
    # Relationships
    file = relationship("File", foreign_keys=[file_id])
    project = relationship("Project", foreign_keys=[project_id])

    def __repr__(self):
        """
        String representation of the ProjectEmbedding instance.
        
        Returns:
            str: String representation with class name, id, and project_id
        """
        return f"<ProjectEmbedding(id={self.id}, project_id={self.project_id}, content_type={self.content_type})>"

    def to_dict(self):
        """
        Convert ProjectEmbedding instance to dictionary representation.
        
        Returns both original and encoded UUID for internal use.
        
        Returns:
            dict: Dictionary containing embedding fields with both original and encoded UUID
        """
        base_dict = super().to_dict()
        embedding_dict = {
            "uuid": base_dict["uuid"],
            "encoded_uuid": base_dict["encoded_uuid"],
            "id": base_dict["id"],
            "content": self.content,
            "content_type": self.content_type,
            "file_id": self.file_id,
            "project_id": self.project_id,
            "embedding_model": self.embedding_model,
            "embedding_metadata": self.embedding_metadata,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return embedding_dict

