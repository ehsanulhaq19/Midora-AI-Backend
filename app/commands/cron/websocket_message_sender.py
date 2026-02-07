"""
WebSocket Message Sender Cron Job
Sends queued WebSocket messages to connected users at regular intervals
"""

import logging
from app.commands.send_websocket_messages import send_websocket_messages

logger = logging.getLogger(__name__)


def websocket_message_sender_command():
    """
    Execute WebSocket message sending cron job.
    
    Sends all pending WebSocket message events to their respective users.
    Should run every 10 seconds to ensure timely delivery of messages.
    
    Returns:
        dict: Result dictionary with execution status
    """
    try:
        logger.info("Starting WebSocket message sender cron job...")
        result = send_websocket_messages()
        
        if result.get("success"):
            logger.info(result.get("message", "WebSocket messages sent successfully"))
        else:
            logger.error(f"WebSocket message sending failed: {result.get('message', 'Unknown error')}")
        
        return result
        
    except Exception as e:
        logger.error(f"Error in WebSocket message sender cron job: {str(e)}")
        return {
            "success": False,
            "message": f"Error: {str(e)}"
        }








