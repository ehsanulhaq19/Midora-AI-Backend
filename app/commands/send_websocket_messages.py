"""
Command to send queued WebSocket messages to users

This command:
- Retrieves pending WebSocket message events from the database
- Sends them to connected users via WebSocket
- Marks events as sent or failed based on delivery status
- Runs periodically via APScheduler to ensure message delivery
"""

import asyncio
import logging
from sqlalchemy.orm import Session
from app.core.database import SessionLocal
from app.services.websocket_message_service import WebSocketMessageService
from app.repositories.websocket_message_event_repository import WebSocketMessageEventRepository
from datetime import datetime

logger = logging.getLogger(__name__)


def send_websocket_messages():
    """
    Send all pending WebSocket message events to their respective users.
    
    This function:
    1. Gets all users with pending WebSocket message events
    2. For each user, sends all their pending events via WebSocket
    3. Marks events as sent or failed based on delivery status
    4. Returns statistics about the operation
    
    Returns:
        dict: Result dictionary with success status and statistics
    """
    from app.models.user import User
    from app.models.websocket_message_event import WebSocketMessageEvent

    db: Session = SessionLocal()
    try:
        # Get all users with pending events
        pending_users = db.query(User).filter(
            User.id.in_(
                db.query(WebSocketMessageEvent.user_id).filter(
                    WebSocketMessageEvent.status == "pending",
                    WebSocketMessageEvent.scheduled_at <= datetime.utcnow()
                ).distinct()
            )
        ).all()

        logger.info(f"Found {len(pending_users)} users with pending WebSocket messages")

        total_events = 0
        total_sent = 0
        total_failed = 0

        for user in pending_users:
            try:
                ws_service = WebSocketMessageService(db)

                # Send queued events to user asynchronously
                result = asyncio.run(ws_service.send_queued_events_to_user(user.id))

                if result.get("success"):
                    data = result.get("data", {})
                    events_count = data.get("total_events", 0)
                    sent_count = data.get("sent_events", 0)

                    total_events += events_count
                    total_sent += sent_count

                    if events_count > 0:
                        logger.info(
                            f"User {user.id} ({user.email}): "
                            f"Sent {sent_count}/{events_count} events"
                        )
                else:
                    error = result.get("error", "Unknown error")
                    logger.warning(f"Failed to send events for user {user.id}: {error}")
                    total_failed += 1

            except Exception as e:
                logger.error(f"Error processing user {user.id}: {str(e)}")
                total_failed += 1

        # Clean up old events (older than 7 days)
        cleanup_result = WebSocketMessageEventRepository(db).cleanup_old_events(days=7)
        cleanup_count = 0
        if cleanup_result.get("success"):
            cleanup_count = cleanup_result.get("data", {}).get("deleted_count", 0)
            logger.info(f"Cleaned up {cleanup_count} old WebSocket message events")

        result = {
            "success": True,
            "message": (
                f"WebSocket message sending completed. "
                f"Total pending: {total_events}, Sent: {total_sent}, "
                f"Failed users: {total_failed}, Cleaned up: {cleanup_count}"
            ),
            "total_events": total_events,
            "total_sent": total_sent,
            "failed_users": total_failed,
            "cleaned_up": cleanup_count
        }

        logger.info(result["message"])
        return result

    except Exception as e:
        logger.error(f"Error in send_websocket_messages command: {str(e)}")
        return {
            "success": False,
            "message": f"Error: {str(e)}"
        }
    finally:
        db.close()


if __name__ == "__main__":
    result = send_websocket_messages()
    print(result)








