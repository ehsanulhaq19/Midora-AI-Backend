from sqlalchemy import Column, String, Integer, ForeignKey, Text, ARRAY, Float
from sqlalchemy.orm import relationship
from app.models.base import BaseModel

class ConversationEmbedding(BaseModel):
    """
    Conversation Embedding model representing message embeddings for vector search.
    
    Inherits from BaseModel to get id, uuid, created_at, and updated_at fields.
    Contains embedding-specific fields like content, vector, and metadata.
    """
    __tablename__ = "conversation_embeddings"

    content = Column(Text, nullable=False)
    content_type = Column(String(50), nullable=False)  # 'user_message', 'ai_response'
    message_id = Column(Integer, ForeignKey("messages.id"), nullable=False)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False)
    embedding_vector = Column(ARRAY(Float), nullable=False)
    embedding_model = Column(String(100), nullable=False)
    embedding_metadata = Column(Text, nullable=True)  # JSON string for additional metadata
    
    # Relationships
    message = relationship("Message", foreign_keys=[message_id])
    conversation = relationship("Conversation", foreign_keys=[conversation_id])

    def __repr__(self):
        """
        String representation of the ConversationEmbedding instance.
        
        Returns:
            str: String representation with class name, id, and conversation_id
        """
        return f"<ConversationEmbedding(id={self.id}, conversation_id={self.conversation_id}, content_type={self.content_type})>"

    def to_dict(self):
        """
        Convert ConversationEmbedding instance to dictionary representation.
        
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
            "message_id": self.message_id,
            "conversation_id": self.conversation_id,
            "embedding_model": self.embedding_model,
            "embedding_metadata": self.embedding_metadata,
            "created_at": base_dict["created_at"],
            "updated_at": base_dict["updated_at"]
        }
        return embedding_dict
