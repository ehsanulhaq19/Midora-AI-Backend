from sqlalchemy import Column, String, Integer, ForeignKey, DateTime, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.models.base import BaseModel

class Conversation(BaseModel):
    """
    Conversation model representing chat conversations.
    
    Inherits from BaseModel to get id, uuid, created_at, and updated_at fields.
    Contains conversation-specific fields like name and creator information.
    """
    __tablename__ = "conversations"

    name = Column(String(255), nullable=False)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    deleted_at = Column(DateTime(timezone=True), nullable=True, default=None)
    is_archived = Column(Boolean, nullable=True, default=False)
    
    # Relationships
    creator = relationship("User", foreign_keys=[created_by])
    conversation_users = relationship("ConversationUser", back_populates="conversation", cascade="all, delete-orphan")
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")

    def __repr__(self):
        """
        String representation of the Conversation instance.
        
        Returns:
            str: String representation with class name, id, and name
        """
        return f"<Conversation(id={self.id}, name={self.name}, created_by={self.created_by})>"

    def to_dict(self):
        """
        Convert Conversation instance to dictionary representation.
        
        Returns both original and encoded UUID for internal use.
        
        Returns:
            dict: Dictionary containing conversation fields with both original and encoded UUID
        """
        base_dict = super().to_dict()
        conversation_dict = {
            "uuid": base_dict["uuid"],
            "encoded_uuid": base_dict["encoded_uuid"],
            "name": self.name,
            "created_by": self.created_by,
            "deleted_at": self.deleted_at.isoformat() if self.deleted_at else None,
            "is_archived": self.is_archived,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return conversation_dict 