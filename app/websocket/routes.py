"""
WebSocket Routes
Provides WebSocket endpoints for real-time communication
"""

import json
import uuid
import logging
from typing import Dict, Any
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query, Depends
from fastapi.responses import JSONResponse
from app.core.websocket_manager import connection_manager, WebSocketAuthenticator
from app.utils.response_handler import create_error_response
from app.constants.error_types import (
    ERROR_UNAUTHENTICATED,
    ERROR_INVALID_INPUT,
    ERROR_WEBSOCKET_CONNECTION_FAILED,
    ERROR_WEBSOCKET_AUTHENTICATION_FAILED
)
from app.constants.error_messages import ERROR_MESSAGES
from app.services.uuid_service import UUIDService

logger = logging.getLogger(__name__)

router = APIRouter()
uuid_service = UUIDService()


@router.websocket("/ws/general")
async def websocket_general_endpoint(
    websocket: WebSocket,
    token: str = Query(..., description="JWT access token for authentication")
):
    """
    General WebSocket endpoint for authenticated users
    
    This endpoint allows authenticated users to connect to a general broadcast channel.
    All messages sent to this endpoint will be broadcast to all connected authenticated users.
    
    Args:
        websocket: WebSocket connection object
        token: JWT access token for authentication
        
    Raises:
        WebSocketDisconnect: When client disconnects
    """
    connection_id = str(uuid.uuid4())
    
    try:
        # Authenticate the WebSocket connection
        user_info = await WebSocketAuthenticator.authenticate_websocket(websocket, token)
        if not user_info:
            logger.warning(f"WebSocket authentication failed for connection {connection_id}")
            return
        
        # Connect to the manager
        connected = await connection_manager.connect(websocket, connection_id, user_info)
        if not connected:
            logger.error(f"Failed to connect WebSocket {connection_id}")
            return
        
        # Send welcome message
        welcome_message = {
            "type": "connection_established",
            "message": "Successfully connected to general WebSocket",
            "connection_id": connection_id,
            "user_info": {
                "user_id": user_info.get("user_id"),
                "email": user_info.get("email"),
                "roles": user_info.get("roles", [])
            }
        }
        await websocket.send_text(json.dumps(welcome_message))
        
        # Send connection stats
        stats_message = {
            "type": "connection_stats",
            "total_connections": connection_manager.get_connection_count(),
            "authenticated_users": connection_manager.get_authenticated_user_count()
        }
        await websocket.send_text(json.dumps(stats_message))
        
        logger.info(f"User {user_info.get('user_id')} connected to general WebSocket: {connection_id}")
        
        # Handle incoming messages
        while True:
            try:
                data = await websocket.receive_text()
                message_data = json.loads(data)
                
                # Validate message format
                if not isinstance(message_data, dict) or "message" not in message_data:
                    error_response = {
                        "type": "error",
                        "message": "Invalid message format. Expected JSON with 'message' field.",
                        "error_code": "INVALID_MESSAGE_FORMAT"
                    }
                    await websocket.send_text(json.dumps(error_response))
                    continue
                
                # Broadcast message to all authenticated users
                broadcast_message = {
                    "type": "broadcast",
                    "message": message_data["message"],
                    "sender": {
                        "user_id": user_info.get("user_id"),
                        "email": user_info.get("email")
                    },
                    "timestamp": message_data.get("timestamp")
                }
                
                sent_count = await connection_manager.broadcast_to_authenticated_users(broadcast_message)
                
                # Send confirmation to sender
                confirmation = {
                    "type": "message_sent",
                    "message": "Message broadcasted successfully",
                    "recipients_count": sent_count
                }
                await websocket.send_text(json.dumps(confirmation))
                
                logger.info(f"Message broadcasted by user {user_info.get('user_id')} to {sent_count} users")
                
            except json.JSONDecodeError:
                error_response = {
                    "type": "error",
                    "message": "Invalid JSON format",
                    "error_code": "INVALID_JSON"
                }
                await websocket.send_text(json.dumps(error_response))
                
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected: {connection_id}")
    except Exception as e:
        logger.error(f"WebSocket error for connection {connection_id}: {e}")
    finally:
        connection_manager.disconnect(connection_id)


@router.get("/ws/stats")
async def get_websocket_stats():
    """
    Get WebSocket connection statistics
    
    Returns:
        JSONResponse: Connection statistics including total connections and authenticated users
    """
    try:
        stats = {
            "success": True,
            "data": {
                "total_connections": connection_manager.get_connection_count(),
                "authenticated_users": connection_manager.get_authenticated_user_count(),
                "user_connections": {
                    user_id: len(connections)
                    for user_id, connections in connection_manager.user_connections.items()
                }
            }
        }
        return JSONResponse(content=stats, status_code=200)
    except Exception as e:
        logger.error(f"Error getting WebSocket stats: {e}")
        error_response = create_error_response(
            error_type=ERROR_WEBSOCKET_CONNECTION_FAILED,
            custom_message="Failed to retrieve WebSocket statistics",
            error_id="WS_STATS_001"
        )
        return JSONResponse(content=error_response, status_code=500)


@router.post("/ws/broadcast")
async def broadcast_message(message_data: Dict[str, Any]):
    """
    Broadcast a message to all authenticated WebSocket users
    
    This endpoint allows sending a message to all connected authenticated users.
    
    Args:
        message_data: Dictionary containing the message to broadcast
        
    Returns:
        JSONResponse: Success response with number of recipients
    """
    try:
        if not isinstance(message_data, dict) or "message" not in message_data:
            error_response = create_error_response(
                error_type=ERROR_INVALID_INPUT,
                custom_message="Message data must contain a 'message' field",
                error_id="WS_BROADCAST_001"
            )
            return JSONResponse(content=error_response, status_code=400)
        
        broadcast_message = {
            "type": "system_broadcast",
            "message": message_data["message"],
            "timestamp": message_data.get("timestamp")
        }
        
        sent_count = await connection_manager.broadcast_to_authenticated_users(broadcast_message)
        
        response = {
            "success": True,
            "data": {
                "message": "Message broadcasted successfully",
                "recipients_count": sent_count,
                "broadcast_message": broadcast_message
            }
        }
        
        logger.info(f"System broadcast sent to {sent_count} users")
        return JSONResponse(content=response, status_code=200)
        
    except Exception as e:
        logger.error(f"Error broadcasting message: {e}")
        error_response = create_error_response(
            error_type=ERROR_WEBSOCKET_CONNECTION_FAILED,
            custom_message="Failed to broadcast message",
            error_id="WS_BROADCAST_002"
        )
        return JSONResponse(content=error_response, status_code=500)


@router.websocket("/ws/user/{user_encoded_uuid}")
async def websocket_user_endpoint(
    websocket: WebSocket,
    user_encoded_uuid: str,
    token: str = Query(..., description="JWT access token for authentication")
):
    """
    User-specific WebSocket endpoint for receiving message events
    
    This endpoint allows authenticated users to connect to a personal channel
    to receive real-time message events for their conversations.
    Supports message_generate and message_regenerate event types.
    
    Args:
        websocket: WebSocket connection object
        user_encoded_uuid: Encoded user UUID from URL path
        token: JWT access token for authentication
        
    Raises:
        WebSocketDisconnect: When client disconnects
    """
    connection_id = str(uuid.uuid4())
    
    try:
        # Authenticate the WebSocket connection
        user_info = await WebSocketAuthenticator.authenticate_websocket(websocket, token)
        if not user_info:
            logger.warning(f"WebSocket authentication failed for connection {connection_id}")
            return
        
        # Decode the user UUID and verify it matches the authenticated user
        try:
            user_uuid = uuid_service.decode_uuid(user_encoded_uuid)
        except ValueError:
            logger.warning(f"Invalid user UUID format: {user_encoded_uuid}")
            await websocket.close(code=4002, reason="Invalid user UUID format")
            return
        
        # Verify that the authenticated user matches the requested user UUID
        current_user_uuid = user_info.get("user_uuid")
        if str(user_uuid) != str(current_user_uuid):
            logger.warning(
                f"User {user_info.get('user_id')} attempted to access "
                f"WebSocket for different user UUID"
            )
            await websocket.close(code=4003, reason="Unauthorized access to user channel")
            return
        
        # Connect to the manager
        user_id = str(user_info.get("user_id"))
        connected = await connection_manager.connect(websocket, connection_id, user_info)
        if not connected:
            logger.error(f"Failed to connect WebSocket {connection_id}")
            return
        
        # Send welcome message
        welcome_message = {
            "type": "user_channel_connected",
            "message": f"Successfully connected to user channel for {user_info.get('email')}",
            "connection_id": connection_id,
            "user_info": {
                "user_id": user_info.get("user_id"),
                "email": user_info.get("email")
            }
        }
        await websocket.send_text(json.dumps(welcome_message))
        
        logger.info(
            f"User {user_info.get('user_id')} ({user_info.get('email')}) "
            f"connected to personal WebSocket channel: {connection_id}"
        )
        
        # Handle incoming messages (keep connection alive)
        while True:
            try:
                data = await websocket.receive_text()
                # User channel is primarily for receiving messages from server
                # Any incoming data from client is just to keep connection alive
                logger.debug(f"Received ping from user {user_id} on connection {connection_id}")
                
                # Send pong response
                pong_message = {
                    "type": "pong",
                    "timestamp": json.dumps({"_type": "datetime"})
                }
                await websocket.send_text(json.dumps(pong_message))
                
            except json.JSONDecodeError:
                logger.debug(f"Invalid JSON from user {user_id}")
                continue
            
    except WebSocketDisconnect:
        logger.info(
            f"User {user_info.get('user_id') if 'user_info' in locals() else 'unknown'} "
            f"disconnected from personal WebSocket: {connection_id}"
        )
    except Exception as e:
        logger.error(f"WebSocket error for connection {connection_id}: {e}")
    finally:
        connection_manager.disconnect(connection_id)
