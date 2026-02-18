from sqlalchemy import Column, Integer, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class ProjectFile(BaseModel):
    """
    ProjectFile model representing the relationship between projects and files.
    
    This model creates a many-to-many relationship between projects and files,
    allowing projects to have multiple files and files to be
    associated with multiple projects.
    
    Inherits from BaseModel to get id, uuid, created_at, and updated_at fields.
    """
    __tablename__ = "project_files"

    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    file_id = Column(Integer, ForeignKey("files.id"), nullable=False)
    deleted_at = Column(DateTime(timezone=True), nullable=True, default=None)

    project = relationship("Project", back_populates="project_files")
    file = relationship("File", foreign_keys=[file_id])

    def __repr__(self):
        """
        String representation of the ProjectFile instance.
        
        Returns:
            str: String representation with class name, id, project_id, and file_id
        """
        return f"<ProjectFile(id={self.id}, project_id={self.project_id}, file_id={self.file_id})>"

    def to_dict(self):
        """
        Convert ProjectFile instance to dictionary representation.
        
        Returns both original and encoded UUID for internal use.
        
        Returns:
            dict: Dictionary containing project file fields with both original and encoded UUID
        """
        base_dict = super().to_dict()
        
        project_file_dict = {
            "uuid": base_dict["uuid"],
            "encoded_uuid": base_dict["encoded_uuid"],
            "project_id": self.project_id,
            "file_id": self.file_id,
            "deleted_at": self.deleted_at.isoformat() if self.deleted_at else None,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return project_file_dict

