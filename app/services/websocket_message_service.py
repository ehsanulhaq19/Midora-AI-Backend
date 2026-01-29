"""
WebSocket Message Service
Handles business logic for WebSocket message events
"""

import logging
import asyncio
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from app.repositories.websocket_message_event_repository import WebSocketMessageEventRepository
from app.models.websocket_message_event import MessageEventType
from app.core.websocket_manager import connection_manager
from app.services.uuid_service import UUIDService

logger = logging.getLogger(__name__)
uuid_service = UUIDService()


class WebSocketMessageService:
    """
    Service for managing WebSocket message events
    """

    def __init__(self, db: Session):
        """
        Initialize the service
        
        Args:
            db: Database session
        """
        self.db = db
        self.repository = WebSocketMessageEventRepository(db)

    def queue_message_event(
        self,
        event_type: str,
        user_id: int,
        message_data: Dict[str, Any],
        response_message: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Queue a message event for WebSocket delivery to a user.
        
        Creates a pending event that will be delivered to the user's WebSocket channel
        (/ws/user/<user_uuid>) after a 5 second delay to ensure message is saved to database.
        
        Args:
            event_type: Type of event - 'message_generate' or 'message_regenerate'
            user_id: ID of the user who should receive this event
            message_data: Complete message data dict (message uuid, content, created_at, etc.)
            response_message: Optional response message metadata
            
        Returns:
            Dict with success status and event ID
        """
        try:
            event_type_enum = MessageEventType(event_type)
            result = self.repository.create_event(
                event_type=event_type_enum,
                user_id=user_id,
                message_data=message_data,
                response_message=response_message
            )

            if result.get("success"):
                message_uuid = message_data.get("uuid", "unknown")
                logger.info(
                    f"Queued {event_type} event for user {user_id}, "
                    f"message {message_uuid}"
                )

            return result
        except Exception as e:
            logger.error(f"Error queueing message event: {str(e)}")
            return {
                "success": False,
                "error": f"Failed to queue message event: {str(e)}"
            }

    async def send_queued_events_to_user(self, user_id: int) -> Dict[str, Any]:
        """
        Send all pending queued events to a user via WebSocket connection.
        
        Retrieves pending events scheduled for delivery and sends them to the user's
        WebSocket channel. Events are marked as sent or failed based on delivery status.
        
        Args:
            user_id: ID of the user to send queued events to
            
        Returns:
            Dict with success status, total events count, and sent events count
        """
        try:
            events_result = self.repository.get_pending_events_by_user(user_id, limit=100)

            if not events_result.get("success"):
                return events_result

            events = events_result.get("data", [])
            sent_count = 0

            for event in events:
                try:
                    # Prepare event data for sending to frontend
                    # Message data already contains encoded_uuid from backend preparation
                    event_data = {
                        "type": event["event_type"],
                        "message": event["message_data"],
                        "response_message": event.get("response_message")
                    }

                    # Send to user via WebSocket
                    sent = await connection_manager.send_to_user(event_data, str(user_id))

                    if sent:
                        # Mark event as successfully sent
                        self.repository.mark_event_sent(event["id"])
                        sent_count += 1
                    else:
                        logger.warning(f"User {user_id} is not connected to WebSocket, event will be retried")
                        break

                except Exception as e:
                    logger.error(f"Error sending event {event['id']}: {str(e)}")
                    # Mark event as failed with error message
                    self.repository.mark_event_failed(event["id"], str(e))

            return {
                "success": True,
                "data": {
                    "total_events": len(events),
                    "sent_events": sent_count
                }
            }

        except Exception as e:
            logger.error(f"Error sending queued events for user {user_id}: {str(e)}")
            return {
                "success": False,
                "error": f"Failed to send queued events: {str(e)}"
            }

    @staticmethod
    def prepare_message_data(message: Dict[str, Any]) -> Dict[str, Any]:
        """
        Prepare message data for WebSocket transmission and storage in message_data field.
        
        Extracts relevant message fields and ensures encoded_uuid is used for frontend.
        Converts datetime objects to ISO format strings for JSON serialization.
        
        Args:
            message: Message object from database (should contain both uuid and encoded_uuid)
            
        Returns:
            Dict with formatted message data ready for WebSocket (JSON serializable)
        """
        try:
            created_at = message.get("created_at")
            updated_at = message.get("updated_at")
            
            return {
                "uuid": message.get("encoded_uuid") or message.get("uuid"),
                "content": message.get("content"),
                "created_at": created_at.isoformat() if created_at else None,
                "updated_at": updated_at.isoformat() if updated_at else None,
                "model_name": message.get("model_name"),
                "sender": message.get("sender"),
                "linked_files": message.get("linked_files"),
                "message_type": message.get("message_type"),
                "sender_id": message.get("sender_id")
            }
        except Exception as e:
            logger.error(f"Error preparing message data: {str(e)}")
            return {}

    @staticmethod
    def prepare_conversation_data(conversation: Dict[str, Any]) -> Dict[str, Any]:
        """
        Prepare conversation data for WebSocket transmission and storage.
        
        Extracts relevant conversation fields for context about the conversation
        where the message was created/updated.
        
        Args:
            conversation: Conversation object from database
            
        Returns:
            Dict with formatted conversation data
        """
        try:
            return {
                "uuid": conversation.get("encoded_uuid") or conversation.get("uuid"),
                "name": conversation.get("name"),
                "created_at": conversation.get("created_at"),
                "updated_at": conversation.get("updated_at")
            }
        except Exception as e:
            logger.error(f"Error preparing conversation data: {str(e)}")
            return {}

