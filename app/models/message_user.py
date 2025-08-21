from sqlalchemy import Column, Integer, ForeignKey
from sqlalchemy.orm import relationship
from app.models.base import BaseModel

class MessageUser(BaseModel):
    """
    MessageUser model representing the relationship between messages and users.
    
    Inherits from BaseModel to get id, uuid, created_at, and updated_at fields.
    This table holds the information of which users can see which messages.
    """
    __tablename__ = "message_users"

    message_id = Column(Integer, ForeignKey("messages.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Relationships
    message = relationship("Message", back_populates="message_users")
    user = relationship("User")

    def __repr__(self):
        """
        String representation of the MessageUser instance.
        
        Returns:
            str: String representation with class name, message_id, and user_id
        """
        return f"<MessageUser(id={self.id}, message_id={self.message_id}, user_id={self.user_id})>"

    def to_dict(self):
        """
        Convert MessageUser instance to dictionary representation.
        
        Returns both original and encoded UUID for internal use.
        
        Returns:
            dict: Dictionary containing message user fields with both original and encoded UUID
        """
        base_dict = super().to_dict()
        message_user_dict = {
            "uuid": base_dict["uuid"],
            "encoded_uuid": base_dict["encoded_uuid"],
            "message_id": self.message_id,
            "user_id": self.user_id,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return message_user_dict 