from sqlalchemy import Column, Integer, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.models.base import BaseModel
from datetime import datetime, timezone

class LinkedConversation(BaseModel):
    """
    LinkedConversation model represents a soft-link between two conversations.
    
    Fields:
        - conversation_id: primary conversation id
        - linked_conversation_id: id of the conversation linked to the primary
        - deleted_at: timestamp when the link was soft-deleted
    """
    __tablename__ = "linked_conversations"

    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False)
    linked_conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False)
    deleted_at = Column(DateTime(timezone=True), nullable=True, default=None)

    # Relationships (optional convenience)
    conversation = relationship("Conversation", foreign_keys=[conversation_id])
    linked_conversation = relationship("Conversation", foreign_keys=[linked_conversation_id])

    def to_dict(self):
        """
        Convert LinkedConversation instance to dictionary for responses.
        """
        base = super().to_dict()
        return {
            "uuid": base.get("uuid"),
            "encoded_uuid": base.get("encoded_uuid"),
            "conversation_id": self.conversation_id,
            "linked_conversation_id": self.linked_conversation_id,
            "deleted_at": self.deleted_at.isoformat() if self.deleted_at else None,
            "created_at": base.get("created_at"),
            "updated_at": base.get("updated_at")
        }


