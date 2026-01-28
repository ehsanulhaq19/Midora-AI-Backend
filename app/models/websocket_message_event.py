"""
WebSocket Message Event Model
Represents message events to be sent through WebSocket tunnels
"""

from sqlalchemy import Column, String, Integer, DateTime, JSON, Enum
from datetime import datetime
import enum
from app.models.base import BaseModel


class MessageEventType(str, enum.Enum):
    """
    Enumeration of message event types sent through WebSocket
    """
    MESSAGE_GENERATE = "message_generate"
    MESSAGE_REGENERATE = "message_regenerate"


class WebSocketMessageEvent(BaseModel):
    """
    Model representing a message event to be sent through WebSocket
    Stores message information along with event metadata for asynchronous delivery
    """
    __tablename__ = "websocket_message_events"

    event_type = Column(Enum(MessageEventType), nullable=False, default=MessageEventType.MESSAGE_GENERATE)
    message_uuid = Column(String(255), nullable=False, index=True)
    conversation_uuid = Column(String(255), nullable=False, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    message_data = Column(JSON, nullable=False)
    conversation_data = Column(JSON, nullable=False)
    status = Column(String(50), default="pending", nullable=False)
    scheduled_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    sent_at = Column(DateTime, nullable=True)
    error_message = Column(String(500), nullable=True)

    def __repr__(self):
        return f"<WebSocketMessageEvent(id={self.id}, event_type={self.event_type}, conversation_uuid={self.conversation_uuid})>"





