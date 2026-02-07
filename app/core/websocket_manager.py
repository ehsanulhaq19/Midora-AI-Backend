"""
WebSocket Connection Manager
Manages WebSocket connections with authenticated users via encoded UUIDs
Stores user connections in Redis for distributed persistence
"""

import json
import logging
from typing import Dict, List, Optional, Any
from fastapi import WebSocket, WebSocketDisconnect
from app.services.auth_service import AuthService
from app.services.redis_service import RedisService
from app.core.database import get_db

logger = logging.getLogger(__name__)


class ConnectionManager:
    """
    Manages WebSocket connections with authentication and broadcasting capabilities.
    Stores connections per user using encoded UUID as the key.
    
    Implements singleton pattern to ensure all instances share the same connection state.
    """
    
    _instance: Optional['ConnectionManager'] = None
    _initialized: bool = False

    def __new__(cls):
        """
        Implement singleton pattern to ensure only one instance exists.
        
        Returns:
            ConnectionManager: The single instance of ConnectionManager
        """
        if cls._instance is None:
            cls._instance = super(ConnectionManager, cls).__new__(cls)
        return cls._instance

    def __init__(self):
        """
        Initialize the connection manager.
        Only initializes once due to _initialized flag.
        Initializes Redis connection for persistent storage.
        All user connections are stored exclusively in Redis.
        """
        if ConnectionManager._initialized:
            return
        
        # Initialize Redis service for persistent user connections storage
        try:
            self.redis_service = RedisService()
            logger.info("Redis service initialized for connection persistence")
        except Exception as e:
            logger.warning(f"Failed to initialize Redis service: {e}")
            self.redis_service = None
        
        ConnectionManager._initialized = True
        logger.info("ConnectionManager singleton initialized")

    async def connect(self, websocket: WebSocket, connection_id: str, user_info: Optional[Dict[str, Any]] = None) -> bool:
        """
        Connect a WebSocket client with authentication.
        Stores connection mapping in Redis exclusively.
        
        Args:
            websocket: WebSocket connection object
            connection_id: Unique connection identifier
            user_info: Authenticated user information with encoded_uuid
            
        Returns:
            bool: True if connection successful, False otherwise
        """
        try:
            await websocket.accept()
            
            if user_info:
                print("--------user_info: ", user_info)
                # Use uuid as the user key for WebSocket routing
                user_encoded_uuid = user_info.get("uuid")
                if user_encoded_uuid:
                    print("--------user_encoded_uuid: ", user_encoded_uuid)
                    # Add connection to Redis (all operations now Redis-based)
                    success = self._add_user_connection_to_redis(user_encoded_uuid, connection_id)
                    print("--------success: ", success)
                    if success:
                        logger.info(f"User {user_encoded_uuid} connected with connection {connection_id}")
                    else:
                        logger.warning(f"Failed to add user {user_encoded_uuid} connection to Redis")
                else:
                    logger.warning(f"Connected without encoded_uuid: {connection_id}")
            else:
                logger.info(f"Anonymous connection established: {connection_id}")
            
            return True
        except Exception as e:
            logger.error(f"Failed to establish WebSocket connection: {e}")
            return False

    def disconnect(self, connection_id: str) -> None:
        """
        Disconnect a WebSocket client.
        Removes connection mapping from Redis exclusively.
        
        Args:
            connection_id: Unique connection identifier
        """
        try:
            active_connections = self._get_all_user_connections_from_redis()
            if connection_id in active_connections:
                del active_connections[connection_id]
                
                for user_encoded_uuid, connection_ids in active_connections.items():
                    if connection_id in connection_ids:
                        # Remove connection from this user
                        self._remove_user_connection_from_redis(user_encoded_uuid, connection_id)
                        logger.info(f"User {user_encoded_uuid} disconnected: {connection_id}")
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
            active_connections = self._get_all_user_connections_from_redis()
            if connection_id in active_connections:
                for connection_id in active_connections[connection_id]:
                    websocket = active_connections[connection_id]
                    await websocket.send_text(json.dumps(message))
                    return True
            return False
        except Exception as e:
            logger.error(f"Failed to send personal message to {connection_id}: {e}")
            return False
    async def send_to_user(self, message: Dict[str, Any], user_encoded_uuid: str) -> bool:
        """
        Send a message to all connections of a specific user using encoded UUID.
        Retrieves connection list from memory or Redis if not in memory.
        
        Args:
            message: Message to send (will be converted to JSON)
            user_encoded_uuid: Target user's encoded UUID
            
        Returns:
            bool: True if message sent to at least one connection, False otherwise
        """
        try:
            print("--------send_to_user: ", user_encoded_uuid)
            # Load connections exclusively from Redis
            connection_ids = self._load_user_connections_from_redis(user_encoded_uuid)
            print("--------connection_ids: ", connection_ids)
            if connection_ids:
                sent = False
                for connection_id in connection_ids:
                    if await self.send_personal_message(message, connection_id):
                        sent = True
                print("--------sent: ", sent)
                return sent
            return False
        except Exception as e:
            logger.error(f"Failed to send message to user {user_encoded_uuid}: {e}")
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
            
            active_connections = self._get_all_user_connections_from_redis()
            for connection_id in active_connections.keys():
                websocket = active_connections[connection_id]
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
        Broadcast a message to all authenticated users using their encoded UUIDs.
        Retrieves all user connections exclusively from Redis.
        
        Args:
            message: Message to broadcast (will be converted to JSON)
            
        Returns:
            int: Number of authenticated users that received the message
        """
        try:
            sent_count = 0
            all_user_connections = self._get_all_user_connections_from_redis()
            
            for user_encoded_uuid in all_user_connections.keys():
                if await self.send_to_user(message, user_encoded_uuid):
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
        active_connections = self._get_all_user_connections_from_redis()
        return len(active_connections)

    def get_authenticated_user_count(self) -> int:
        """
        Get the number of authenticated users with active connections.
        Retrieves count exclusively from Redis.
        
        Returns:
            int: Number of authenticated users
        """
        all_user_connections = self._get_all_user_connections_from_redis()
        return len(all_user_connections)

    def get_user_connections(self, user_encoded_uuid: str) -> List[str]:
        """
        Get all connection IDs for a specific user using their encoded UUID.
        Retrieves from Redis exclusively.
        
        Args:
            user_encoded_uuid: User's encoded UUID
            
        Returns:
            List[str]: List of connection IDs for the user
        """
        connection_ids = self._load_user_connections_from_redis(user_encoded_uuid)
        return connection_ids if connection_ids else []

    def _add_user_connection_to_redis(self, user_encoded_uuid: str, connection_id: str) -> bool:
        """
        Add a new connection for a user to Redis.
        Creates or appends to existing connections.
        
        Args:
            user_encoded_uuid: User's encoded UUID
            connection_id: Connection ID to add
            
        Returns:
            bool: True if added successfully, False otherwise
        """
        print("--------_add_user_connection_to_redis: ", user_encoded_uuid, connection_id)
        if not self._get_redis_service():
            return False
        
        try:
            redis_key = f"websocket:user_connections:{user_encoded_uuid}"
            print("--------redis_key: ", redis_key)
            # Load existing connections
            connection_ids = self._get_redis_service().get(redis_key, deserialize=True)
            print("--------connection_ids: ", connection_ids)
            if not connection_ids:
                connection_ids = []
            elif not isinstance(connection_ids, list):
                connection_ids = []
            print("--------connection_ids: ", connection_ids)
            # Add new connection if not already exists
            if connection_id not in connection_ids:
                connection_ids.append(connection_id)
            print("--------connection_ids: ", connection_ids)
            # Save back to Redis with 24-hour expiration
            result = self._get_redis_service().set(redis_key, connection_ids, expire=86400)
            print("--------result: ", result)
            if result is True:
                logger.debug(f"Added connection {connection_id} for user {user_encoded_uuid}")
                return True
            else:
                logger.warning(f"Failed to add connection for user {user_encoded_uuid}")
                return False
        except Exception as e:
            print("--------error: ", e)
            logger.error(f"Error adding user connection to Redis: {e}")
            return False

    def _load_user_connections_from_redis(self, user_encoded_uuid: str) -> Optional[List[str]]:
        """
        Load user connections from Redis.
        
        Args:
            user_encoded_uuid: User's encoded UUID
            
        Returns:
            Optional[List[str]]: List of connection IDs or None if not found
        """
        if not self._get_redis_service():
            return None
        
        try:
            redis_key = f"websocket:user_connections:{user_encoded_uuid}"
            connection_ids = self._get_redis_service().get(redis_key, deserialize=True)
            
            if connection_ids and isinstance(connection_ids, list):
                logger.debug(f"Loaded {len(connection_ids)} connections for user {user_encoded_uuid} from Redis")
                return connection_ids
            return None
        except Exception as e:
            logger.error(f"Error loading user connections from Redis: {e}")
            return None

    def _remove_user_connection_from_redis(self, user_encoded_uuid: str, connection_id: str) -> bool:
        """
        Remove a specific connection for a user from Redis.
        Deletes the entire user entry if no connections remain.
        
        Args:
            user_encoded_uuid: User's encoded UUID
            connection_id: Connection ID to remove
            
        Returns:
            bool: True if removed successfully, False otherwise
        """
        if not self._get_redis_service():
            return False
        
        try:
            redis_key = f"websocket:user_connections:{user_encoded_uuid}"
            
            # Load existing connections
            connection_ids = self._get_redis_service().get(redis_key, deserialize=True)
            if not connection_ids or not isinstance(connection_ids, list):
                return False
            
            # Remove the connection
            if connection_id in connection_ids:
                connection_ids.remove(connection_id)
            
            # Delete user entry if no connections remain
            if not connection_ids:
                result = self._get_redis_service().delete(redis_key)
                if result is True:
                    logger.debug(f"Deleted all connections for user {user_encoded_uuid} from Redis")
                    return True
            else:
                # Update with remaining connections
                result = self._get_redis_service().set(redis_key, connection_ids, expire=86400)
                if result is True:
                    logger.debug(f"Removed connection {connection_id} for user {user_encoded_uuid}")
                    return True
            
            return False
        except Exception as e:
            logger.error(f"Error removing user connection from Redis: {e}")
            return False

    def _get_all_user_connections_from_redis(self) -> Dict[str, List[str]]:
        """
        Get all user connections from Redis.
        
        Returns:
            Dict[str, List[str]]: Dictionary of user_encoded_uuid -> connection_ids
        """
        if not self._get_redis_service():
            return {}
        
        try:
            all_connections = {}
            redis_keys = self._get_redis_service().keys("websocket:user_connections:*")
            
            if not redis_keys:
                return {}
            
            for key in redis_keys:
                # Extract user_encoded_uuid from key
                user_encoded_uuid = key.replace("websocket:user_connections:", "")
                connection_ids = self._get_redis_service().get(key, deserialize=True)
                
                if connection_ids and isinstance(connection_ids, list):
                    all_connections[user_encoded_uuid] = connection_ids
            
            logger.debug(f"Retrieved {len(all_connections)} users with connections from Redis")
            return all_connections
        except Exception as e:
            logger.error(f"Error getting all user connections from Redis: {e}")
            return {}

    def load_all_user_connections_from_redis(self) -> Dict[str, List[str]]:
        """
        Load all user connections from Redis on application startup.
        Useful for recovering connections after restart.
        
        Returns:
            Dict[str, List[str]]: Dictionary of user_encoded_uuid -> connection_ids
        """
        if not self._get_redis_service():
            return {}
        
        try:
            all_connections = {}
            redis_keys = self._get_redis_service().keys("websocket:user_connections:*")
            
            if not redis_keys:
                logger.info("No user connections found in Redis")
                return {}
            
            for key in redis_keys:
                # Extract user_encoded_uuid from key
                user_encoded_uuid = key.replace("websocket:user_connections:", "")
                connection_ids = self._get_redis_service().get(key, deserialize=True)
                
                if connection_ids and isinstance(connection_ids, list):
                    all_connections[user_encoded_uuid] = connection_ids
            
            logger.info(f"Loaded {len(all_connections)} users with connections from Redis")
            return all_connections
        except Exception as e:
            logger.error(f"Error loading all user connections from Redis: {e}")
            return {}
        
    def _get_redis_service(self):
        """
        Initialize the Redis service.
        """
        if not self.redis_service:
            try:
                self.redis_service = RedisService()
                logger.info("Redis service initialized for connection persistence")
            except Exception as e:
                logger.warning(f"Failed to initialize Redis service: {e}")
                self.redis_service = None
        return self.redis_service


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
