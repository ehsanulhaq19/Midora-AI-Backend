"""
WebSocket Message Event Model
Represents message events to be sent through WebSocket tunnels
Stores message details for asynchronous delivery to users via WebSocket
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
    Model representing a queued message event for WebSocket delivery.
    
    This model stores message event details independently without foreign key
    relationships. Each event contains all necessary data for delivery to users
    via their individual WebSocket channels (/ws/user/<user_uuid>).
    
    Fields:
        event_type: Type of event (message_generate or message_regenerate)
        user_id: ID of user who should receive this event
        message_data: JSON data of the message being sent (contains message uuid, content, etc.)
        response_message: Optional response message metadata
        status: Current status (pending, sent, failed)
        scheduled_at: When the event is scheduled to be sent
        sent_at: When the event was actually sent (null if not sent)
        error_message: Error details if status is failed
    """
    __tablename__ = "websocket_message_events"

    event_type = Column(Enum(MessageEventType), nullable=False, default=MessageEventType.MESSAGE_GENERATE)
    user_id = Column(Integer, nullable=False, index=True)
    message_data = Column(JSON, nullable=False)
    response_message = Column(JSON, nullable=True)
    status = Column(String(50), default="pending", nullable=False, index=True)
    scheduled_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    sent_at = Column(DateTime, nullable=True)
    error_message = Column(String(500), nullable=True)

    def __repr__(self):
        return f"<WebSocketMessageEvent(id={self.id}, event_type={self.event_type}, user_id={self.user_id}, status={self.status})>"





