from sqlalchemy import Column, Integer, ForeignKey
from sqlalchemy.orm import relationship
from app.models.base import BaseModel

class ConversationUser(BaseModel):
    """
    ConversationUser model representing the relationship between conversations and users.
    
    Inherits from BaseModel to get id, uuid, created_at, and updated_at fields.
    This table holds the information of users in each conversation.
    """
    __tablename__ = "conversation_users"

    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Relationships
    conversation = relationship("Conversation", back_populates="conversation_users")
    user = relationship("User")

    def __repr__(self):
        """
        String representation of the ConversationUser instance.
        
        Returns:
            str: String representation with class name, conversation_id, and user_id
        """
        return f"<ConversationUser(id={self.id}, conversation_id={self.conversation_id}, user_id={self.user_id})>"

    def to_dict(self):
        """
        Convert ConversationUser instance to dictionary representation.
        
        Returns both original and encoded UUID for internal use.
        
        Returns:
            dict: Dictionary containing conversation user fields with both original and encoded UUID
        """
        base_dict = super().to_dict()
        conversation_user_dict = {
            "uuid": base_dict["uuid"],
            "encoded_uuid": base_dict["encoded_uuid"],
            "conversation_id": self.conversation_id,
            "user_id": self.user_id,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return conversation_user_dict 