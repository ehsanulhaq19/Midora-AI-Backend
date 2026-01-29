"""
WebSocket Message Event Repository
Handles database operations for WebSocket message events
"""

import logging
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.models.websocket_message_event import WebSocketMessageEvent, MessageEventType

logger = logging.getLogger(__name__)


class WebSocketMessageEventRepository:
    """
    Repository for WebSocket message event database operations
    """

    def __init__(self, db: Session):
        """
        Initialize the repository
        
        Args:
            db: Database session
        """
        self.db = db

    def create_event(
        self,
        event_type: MessageEventType,
        user_id: int,
        message_data: Dict[str, Any],
        response_message: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Create a new WebSocket message event scheduled for delivery 5 seconds from now.
        
        The event contains all necessary data for delivering the message to the user's
        WebSocket channel without needing database lookups.
        
        Args:
            event_type: Type of message event (MESSAGE_GENERATE or MESSAGE_REGENERATE)
            user_id: ID of the user who should receive this event
            message_data: Complete message data dict containing message uuid, content, etc.
            response_message: Optional response message metadata
            
        Returns:
            Dict with success status and event data
        """
        try:
            event = WebSocketMessageEvent(
                event_type=event_type,
                user_id=user_id,
                message_data=message_data,
                response_message=response_message,
                status="pending",
                scheduled_at=datetime.utcnow() + timedelta(seconds=5)
            )
            self.db.add(event)
            self.db.commit()
            self.db.refresh(event)

            return {
                "success": True,
                "data": {
                    "id": event.id,
                    "event_type": event.event_type.value,
                    "user_id": event.user_id,
                    "status": event.status
                }
            }
        except Exception as e:
            logger.error(f"Error creating WebSocket message event: {str(e)}")
            self.db.rollback()
            return {
                "success": False,
                "error": f"Failed to create WebSocket message event: {str(e)}"
            }

    def get_pending_events_by_user(
        self,
        user_id: int,
        limit: int = 100
    ) -> Dict[str, Any]:
        """
        Get pending events for a specific user that are ready to be sent.
        
        Retrieves events scheduled for delivery (scheduled_at <= now) with pending status.
        
        Args:
            user_id: User ID to fetch events for
            limit: Maximum number of events to retrieve (default 100)
            
        Returns:
            Dict with success status and list of pending events
        """
        try:
            events = self.db.query(WebSocketMessageEvent).filter(
                WebSocketMessageEvent.user_id == user_id,
                WebSocketMessageEvent.status == "pending",
                WebSocketMessageEvent.scheduled_at <= datetime.utcnow()
            ).order_by(WebSocketMessageEvent.scheduled_at).limit(limit).all()

            return {
                "success": True,
                "data": [
                    {
                        "id": event.id,
                        "event_type": event.event_type.value,
                        "user_id": event.user_id,
                        "message_data": event.message_data,
                        "response_message": event.response_message,
                        "status": event.status
                    }
                    for event in events
                ]
            }
        except Exception as e:
            logger.error(f"Error retrieving pending events for user {user_id}: {str(e)}")
            return {
                "success": False,
                "error": f"Failed to retrieve events: {str(e)}"
            }

    def mark_event_sent(self, event_id: int) -> Dict[str, Any]:
        """
        Mark an event as sent
        
        Args:
            event_id: ID of the event
            
        Returns:
            Dict with success status
        """
        try:
            event = self.db.query(WebSocketMessageEvent).filter(
                WebSocketMessageEvent.id == event_id
            ).first()

            if not event:
                return {
                    "success": False,
                    "error": "Event not found"
                }

            event.status = "sent"
            event.sent_at = datetime.utcnow()
            self.db.commit()

            return {
                "success": True,
                "data": {
                    "id": event.id,
                    "status": event.status,
                    "sent_at": event.sent_at
                }
            }
        except Exception as e:
            logger.error(f"Error marking event as sent: {str(e)}")
            self.db.rollback()
            return {
                "success": False,
                "error": f"Failed to mark event as sent: {str(e)}"
            }

    def mark_event_failed(self, event_id: int, error_message: str) -> Dict[str, Any]:
        """
        Mark an event as failed
        
        Args:
            event_id: ID of the event
            error_message: Error message describing the failure
            
        Returns:
            Dict with success status
        """
        try:
            event = self.db.query(WebSocketMessageEvent).filter(
                WebSocketMessageEvent.id == event_id
            ).first()

            if not event:
                return {
                    "success": False,
                    "error": "Event not found"
                }

            event.status = "failed"
            event.error_message = error_message
            self.db.commit()

            return {
                "success": True,
                "data": {
                    "id": event.id,
                    "status": event.status,
                    "error_message": event.error_message
                }
            }
        except Exception as e:
            logger.error(f"Error marking event as failed: {str(e)}")
            self.db.rollback()
            return {
                "success": False,
                "error": f"Failed to mark event as failed: {str(e)}"
            }

    def cleanup_old_events(self, days: int = 7) -> Dict[str, Any]:
        """
        Clean up old processed events
        
        Args:
            days: Number of days to keep events
            
        Returns:
            Dict with success status and number of deleted events
        """
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            deleted_count = self.db.query(WebSocketMessageEvent).filter(
                WebSocketMessageEvent.status.in_(["sent", "failed"]),
                WebSocketMessageEvent.sent_at < cutoff_date
            ).delete()
            self.db.commit()

            return {
                "success": True,
                "data": {
                    "deleted_count": deleted_count
                }
            }
        except Exception as e:
            logger.error(f"Error cleaning up old events: {str(e)}")
            self.db.rollback()
            return {
                "success": False,
                "error": f"Failed to cleanup events: {str(e)}"
            }

