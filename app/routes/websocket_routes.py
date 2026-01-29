"""
WebSocket Routes
Handles WebSocket connections for real-time message delivery to users
"""

import logging
import json
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query, Depends
from app.core.websocket_manager import ConnectionManager, WebSocketAuthenticator
from app.services.websocket_message_service import WebSocketMessageService
from app.services.uuid_service import UUIDService
from app.core.database import get_db
from app.constants.websocket_events import (
    PING,
    GET_PENDING,
    CONNECTION_ESTABLISHED,
    PONG,
    PENDING_CHECK_COMPLETE,
    ERROR,
    ERROR_CODE_NO_TOKEN,
    ERROR_CODE_INVALID_UUID,
)
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)
router = APIRouter()

connection_manager = ConnectionManager()
authenticator = WebSocketAuthenticator()
uuid_service = UUIDService()


@router.websocket("/ws/user/{encoded_user_uuid}")
async def websocket_user_channel(
    websocket: WebSocket,
    encoded_user_uuid: str,
    token: str = Query(None),
    db: Session = Depends(get_db)
):
    """
    WebSocket endpoint for individual user channel.
    
    Clients connect to this endpoint with their encoded user UUID and authentication token.
    Once connected, they receive queued message events in real-time.
    
    The endpoint:
    1. Authenticates the user via JWT token
    2. Verifies user matches the connection channel
    3. Sends any pending queued events
    4. Keeps connection open to receive new events
    
    Args:
        websocket: WebSocket connection object
        encoded_user_uuid: Encoded user UUID from URL path
        token: JWT access token from query parameter
        db: Database session
        
    Example URL:
        ws://localhost:8000/ws/user/encoded_user_uuid?token=jwt_token
    """
    connection_id = f"user_{encoded_user_uuid}_{id(websocket)}"
    
    try:
        if not token:
            await websocket.close(code=ERROR_CODE_NO_TOKEN, reason="Authentication token required")
            logger.warning(f"WebSocket connection rejected: no token provided for {encoded_user_uuid}")
            return
        
        user_info = await authenticator.authenticate_websocket(websocket, token)
        if not user_info:
            logger.warning(f"WebSocket authentication failed for {encoded_user_uuid}")
            return
        
        user_id = user_info.get("user_id")
        
        try:
            user_uuid = uuid_service.decode_uuid(encoded_user_uuid)
        except ValueError:
            await websocket.close(code=ERROR_CODE_INVALID_UUID, reason="Invalid user UUID format")
            logger.warning(f"WebSocket connection rejected: invalid UUID format {encoded_user_uuid}")
            return
        
        connection_success = await connection_manager.connect(
            websocket=websocket,
            connection_id=connection_id,
            user_info=user_info
        )
        
        if not connection_success:
            logger.error(f"Failed to establish WebSocket connection for user {user_id}")
            return
        
        logger.info(f"User {user_id} connected to WebSocket channel")
        
        ws_service = WebSocketMessageService(db)
        
        send_pending_result = await ws_service.send_queued_events_to_user(user_id)
        if send_pending_result.get("success"):
            sent_count = send_pending_result.get("data", {}).get("sent_events", 0)
            if sent_count > 0:
                logger.info(f"Sent {sent_count} pending events to user {user_id}")
        
        await websocket.send_text(
            json.dumps({
                "type": CONNECTION_ESTABLISHED,
                "message": "Connected to message stream"
            })
        )
        
        while True:
            try:
                data = await websocket.receive_text()
                message = json.loads(data)
                message_type = message.get("type")
                
                if message_type == PING:
                    await websocket.send_text(
                        json.dumps({
                            "type": PONG,
                            "timestamp": message.get("timestamp")
                        })
                    )
                elif message_type == GET_PENDING:
                    result = await ws_service.send_queued_events_to_user(user_id)
                    if result.get("success"):
                        await websocket.send_text(
                            json.dumps({
                                "type": PENDING_CHECK_COMPLETE,
                                "data": result.get("data")
                            })
                        )
                else:
                    logger.debug(f"Received unknown message type: {message_type}")
                    
            except json.JSONDecodeError:
                logger.warning(f"Invalid JSON received from user {user_id}")
                await websocket.send_text(
                    json.dumps({
                        "type": ERROR,
                        "message": "Invalid message format"
                    })
                )
            except WebSocketDisconnect:
                break
            except Exception as e:
                logger.error(f"Error processing WebSocket message for user {user_id}: {str(e)}")
                break
    
    except Exception as e:
        logger.error(f"WebSocket error for {encoded_user_uuid}: {str(e)}")
    
    finally:
        connection_manager.disconnect(connection_id)
        logger.info(f"User WebSocket connection closed: {connection_id}")

