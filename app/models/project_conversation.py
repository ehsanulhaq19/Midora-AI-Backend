from sqlalchemy import Column, Integer, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class ProjectConversation(BaseModel):
    """
    ProjectConversation model representing the relationship between projects and conversations.
    
    This model creates a many-to-many relationship between projects and conversations,
    allowing projects to have multiple conversations and conversations to be
    associated with multiple projects.
    
    Inherits from BaseModel to get id, uuid, created_at, and updated_at fields.
    """
    __tablename__ = "project_conversations"

    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False)
    deleted_at = Column(DateTime(timezone=True), nullable=True, default=None)

    project = relationship("Project", back_populates="project_conversations")
    conversation = relationship("Conversation", foreign_keys=[conversation_id])

    def __repr__(self):
        """
        String representation of the ProjectConversation instance.
        
        Returns:
            str: String representation with class name, id, project_id, and conversation_id
        """
        return f"<ProjectConversation(id={self.id}, project_id={self.project_id}, conversation_id={self.conversation_id})>"

    def to_dict(self):
        """
        Convert ProjectConversation instance to dictionary representation.
        
        Returns both original and encoded UUID for internal use.
        
        Returns:
            dict: Dictionary containing project conversation fields with both original and encoded UUID
        """
        base_dict = super().to_dict()
        
        project_conversation_dict = {
            "uuid": base_dict["uuid"],
            "encoded_uuid": base_dict["encoded_uuid"],
            "project_id": self.project_id,
            "conversation_id": self.conversation_id,
            "deleted_at": self.deleted_at.isoformat() if self.deleted_at else None,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return project_conversation_dict

