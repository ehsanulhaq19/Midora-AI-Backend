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
        message_uuid: str,
        conversation_uuid: str,
        user_id: int,
        message_data: Dict[str, Any],
        conversation_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Queue a message event for WebSocket delivery
        
        Args:
            event_type: Type of event (message_generate, message_regenerate)
            message_uuid: UUID of the message
            conversation_uuid: UUID of the conversation
            user_id: ID of the user
            message_data: Message data to include
            conversation_data: Conversation data to include
            
        Returns:
            Dict with success status
        """
        try:
            # Convert string event type to enum
            event_type_enum = MessageEventType(event_type)

            result = self.repository.create_event(
                event_type=event_type_enum,
                message_uuid=message_uuid,
                conversation_uuid=conversation_uuid,
                user_id=user_id,
                message_data=message_data,
                conversation_data=conversation_data
            )

            if result.get("success"):
                logger.info(
                    f"Queued {event_type} event for user {user_id}, "
                    f"conversation {conversation_uuid}"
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
        Send all pending queued events to a user via WebSocket
        
        Args:
            user_id: ID of the user
            
        Returns:
            Dict with success status and number of sent events
        """
        try:
            # Get pending events
            events_result = self.repository.get_pending_events_by_user(user_id, limit=100)

            if not events_result.get("success"):
                return events_result

            events = events_result.get("data", [])
            sent_count = 0

            for event in events:
                try:
                    # Encode UUIDs for sending to frontend
                    event_data = {
                        "type": event["event_type"],
                        "message": {
                            "uuid": uuid_service.encode_uuid(event["message_data"]["uuid"]),
                            **{k: v for k, v in event["message_data"].items() if k != "uuid"}
                        },
                        "conversation": {
                            "uuid": uuid_service.encode_uuid(event["conversation_data"]["uuid"]),
                            **{k: v for k, v in event["conversation_data"].items() if k != "uuid"}
                        }
                    }

                    # Send to user via WebSocket
                    sent = await connection_manager.send_to_user(event_data, str(user_id))

                    if sent:
                        # Mark event as sent
                        self.repository.mark_event_sent(event["id"])
                        sent_count += 1
                    else:
                        logger.warning(f"User {user_id} is not connected to WebSocket")
                        # Don't mark as failed, user might connect later
                        break

                except Exception as e:
                    logger.error(f"Error sending event {event['id']}: {str(e)}")
                    # Mark event as failed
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
        Prepare message data for WebSocket transmission
        
        Args:
            message: Message object from database
            
        Returns:
            Dict with formatted message data
        """
        try:
            return {
                "uuid": message.get("uuid"),
                "content": message.get("content"),
                "created_at": message.get("created_at"),
                "updated_at": message.get("updated_at"),
                "model_name": message.get("model_name"),
                "sender": message.get("sender"),
                "linked_files": message.get("linked_files"),
                "message_type": message.get("message_type")
            }
        except Exception as e:
            logger.error(f"Error preparing message data: {str(e)}")
            return {}

    @staticmethod
    def prepare_conversation_data(conversation: Dict[str, Any]) -> Dict[str, Any]:
        """
        Prepare conversation data for WebSocket transmission
        
        Args:
            conversation: Conversation object from database
            
        Returns:
            Dict with formatted conversation data
        """
        try:
            return {
                "uuid": conversation.get("uuid"),
                "name": conversation.get("name"),
                "created_at": conversation.get("created_at"),
                "updated_at": conversation.get("updated_at"),
                "message_count": conversation.get("message_count")
            }
        except Exception as e:
            logger.error(f"Error preparing conversation data: {str(e)}")
            return {}

