from sqlalchemy import Column, String, Integer, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.models.base import BaseModel

class Message(BaseModel):
    """
    Message model representing chat messages.
    
    Inherits from BaseModel to get id, uuid, created_at, and updated_at fields.
    Contains message-specific fields like content and sender information.
    """
    __tablename__ = "messages"

    content = Column(Text, nullable=False)
    sender_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False)
    parent_message_id = Column(Integer, ForeignKey("messages.id"), nullable=True)
    
    # Relationships
    sender = relationship("User", foreign_keys=[sender_id])
    conversation = relationship("Conversation", back_populates="messages")
    message_users = relationship("MessageUser", back_populates="message", cascade="all, delete-orphan")
    input_query_usages = relationship("QueryUsage", foreign_keys="QueryUsage.input_message_id", back_populates="input_message")
    output_query_usages = relationship("QueryUsage", foreign_keys="QueryUsage.output_message_id", back_populates="output_message")
    
    # Parent-child message relationships
    parent_message = relationship("Message", remote_side="Message.id", backref="child_messages")

    def __repr__(self):
        """
        String representation of the Message instance.
        
        Returns:
            str: String representation with class name, id, and sender_id
        """
        return f"<Message(id={self.id}, sender_id={self.sender_id}, conversation_id={self.conversation_id})>"

    def to_dict(self):
        """
        Convert Message instance to dictionary representation.
        
        Returns both original and encoded UUID for internal use.
        
        Returns:
            dict: Dictionary containing message fields with both original and encoded UUID
        """
        base_dict = super().to_dict()
        message_dict = {
            "uuid": base_dict["uuid"],
            "encoded_uuid": base_dict["encoded_uuid"],
            "id": base_dict["id"],
            "content": self.content,
            "sender_id": self.sender_id,
            "sender": self.sender.to_dict(),
            "conversation_id": self.conversation_id,
            "parent_message_id": self.parent_message_id,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return message_dict 