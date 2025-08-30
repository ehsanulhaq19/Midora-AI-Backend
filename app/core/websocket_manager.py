"""
WebSocket Connection Manager
Manages WebSocket connections, authentication, and broadcasting functionality
"""

import json
import logging
from typing import Dict, List, Optional, Any
from fastapi import WebSocket, WebSocketDisconnect
from app.services.auth_service import AuthService
from app.core.database import get_db

logger = logging.getLogger(__name__)


class ConnectionManager:
    """
    Manages WebSocket connections with authentication and broadcasting capabilities
    """

    def __init__(self):
        """Initialize the connection manager"""
        self.active_connections: Dict[str, WebSocket] = {}
        self.user_connections: Dict[str, List[str]] = {}  # user_id -> [connection_ids]

    async def connect(self, websocket: WebSocket, connection_id: str, user_info: Optional[Dict[str, Any]] = None) -> bool:
        """
        Connect a WebSocket client with authentication
        
        Args:
            websocket: WebSocket connection object
            connection_id: Unique connection identifier
            user_info: Authenticated user information
            
        Returns:
            bool: True if connection successful, False otherwise
        """
        try:
            await websocket.accept()
            self.active_connections[connection_id] = websocket
            
            if user_info:
                user_id = user_info.get("user_id")
                if user_id:
                    if user_id not in self.user_connections:
                        self.user_connections[user_id] = []
                    self.user_connections[user_id].append(connection_id)
                    logger.info(f"User {user_id} connected with connection {connection_id}")
                else:
                    logger.warning(f"Connected without user_id: {connection_id}")
            else:
                logger.info(f"Anonymous connection established: {connection_id}")
            
            return True
        except Exception as e:
            logger.error(f"Failed to establish WebSocket connection: {e}")
            return False

    def disconnect(self, connection_id: str) -> None:
        """
        Disconnect a WebSocket client
        
        Args:
            connection_id: Unique connection identifier
        """
        try:
            if connection_id in self.active_connections:
                del self.active_connections[connection_id]
                
                # Remove from user connections
                for user_id, connections in self.user_connections.items():
                    if connection_id in connections:
                        connections.remove(connection_id)
                        if not connections:
                            del self.user_connections[user_id]
                        logger.info(f"User {user_id} disconnected: {connection_id}")
                        break
                else:
                    logger.info(f"Anonymous connection disconnected: {connection_id}")
        except Exception as e:
            logger.error(f"Error during disconnect: {e}")

    async def send_personal_message(self, message: Dict[str, Any], connection_id: str) -> bool:
        """
        Send a message to a specific connection
        
        Args:
            message: Message to send (will be converted to JSON)
            connection_id: Target connection identifier
            
        Returns:
            bool: True if message sent successfully, False otherwise
        """
        try:
            if connection_id in self.active_connections:
                websocket = self.active_connections[connection_id]
                await websocket.send_text(json.dumps(message))
                return True
            return False
        except Exception as e:
            logger.error(f"Failed to send personal message to {connection_id}: {e}")
            return False

    async def send_to_user(self, message: Dict[str, Any], user_id: str) -> bool:
        """
        Send a message to all connections of a specific user
        
        Args:
            message: Message to send (will be converted to JSON)
            user_id: Target user identifier
            
        Returns:
            bool: True if message sent to at least one connection, False otherwise
        """
        try:
            if user_id in self.user_connections:
                sent = False
                for connection_id in self.user_connections[user_id]:
                    if await self.send_personal_message(message, connection_id):
                        sent = True
                return sent
            return False
        except Exception as e:
            logger.error(f"Failed to send message to user {user_id}: {e}")
            return False

    async def broadcast(self, message: Dict[str, Any]) -> int:
        """
        Broadcast a message to all connected clients
        
        Args:
            message: Message to broadcast (will be converted to JSON)
            
        Returns:
            int: Number of connections that received the message
        """
        try:
            disconnected_connections = []
            sent_count = 0
            
            for connection_id, websocket in self.active_connections.items():
                try:
                    await websocket.send_text(json.dumps(message))
                    sent_count += 1
                except Exception as e:
                    logger.error(f"Failed to send broadcast to {connection_id}: {e}")
                    disconnected_connections.append(connection_id)
            
            # Clean up disconnected connections
            for connection_id in disconnected_connections:
                self.disconnect(connection_id)
            
            return sent_count
        except Exception as e:
            logger.error(f"Broadcast failed: {e}")
            return 0

    async def broadcast_to_authenticated_users(self, message: Dict[str, Any]) -> int:
        """
        Broadcast a message to all authenticated users only
        
        Args:
            message: Message to broadcast (will be converted to JSON)
            
        Returns:
            int: Number of authenticated users that received the message
        """
        try:
            sent_count = 0
            for user_id in self.user_connections:
                if await self.send_to_user(message, user_id):
                    sent_count += 1
            return sent_count
        except Exception as e:
            logger.error(f"Authenticated broadcast failed: {e}")
            return 0

    def get_connection_count(self) -> int:
        """
        Get the total number of active connections
        
        Returns:
            int: Number of active connections
        """
        return len(self.active_connections)

    def get_authenticated_user_count(self) -> int:
        """
        Get the number of authenticated users with active connections
        
        Returns:
            int: Number of authenticated users
        """
        return len(self.user_connections)

    def get_user_connections(self, user_id: str) -> List[str]:
        """
        Get all connection IDs for a specific user
        
        Args:
            user_id: User identifier
            
        Returns:
            List[str]: List of connection IDs for the user
        """
        return self.user_connections.get(user_id, [])


class WebSocketAuthenticator:
    """
    Handles WebSocket authentication using JWT tokens
    """

    @staticmethod
    async def authenticate_websocket(websocket: WebSocket, token: str) -> Optional[Dict[str, Any]]:
        """
        Authenticate WebSocket connection using JWT token
        
        Args:
            websocket: WebSocket connection object
            token: JWT access token
            
        Returns:
            Optional[Dict[str, Any]]: User information if authenticated, None otherwise
        """
        try:
            db = next(get_db())
            auth_service = AuthService(db)
            
            user_info = auth_service.require_authenticated_user(token)
            if user_info:
                return user_info
            else:
                await websocket.close(code=4001, reason="Authentication failed")
                return None
        except Exception as e:
            logger.error(f"WebSocket authentication error: {e}")
            await websocket.close(code=4001, reason="Authentication error")
            return None


# Global connection manager instance
connection_manager = ConnectionManager()
