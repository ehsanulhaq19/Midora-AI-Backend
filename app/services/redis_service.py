import redis
import json
from typing import Optional, Any, Union, Dict
from app.utils.response_handler import handle_database_error
from app.constants.error_types import (
    ERROR_REDIS_CONNECTION_FAILED,
    ERROR_REDIS_SET_FAILED,
    ERROR_REDIS_GET_FAILED,
    ERROR_REDIS_DELETE_FAILED,
    ERROR_REDIS_EXISTS_FAILED,
    ERROR_REDIS_EXPIRE_FAILED,
    ERROR_REDIS_TTL_FAILED,
    ERROR_REDIS_KEYS_FAILED,
    ERROR_REDIS_FLUSH_FAILED,
    ERROR_REDIS_PING_FAILED
)

class RedisService:
    """
    Redis service for caching and session management
    """
    
    def __init__(self, host: str = "redis", port: int = 6379, db: int = 0):
        """
        Initialize Redis connection
        Args:
            host: Redis host
            port: Redis port
            db: Redis database number
        """
        try:
            self.redis_client = redis.Redis(
                host=host,
                port=port,
                db=db,
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5,
                retry_on_timeout=True
            )
            self.redis_client.ping()
        except redis.RedisError as e:
            print("--------redis.RedisError: ", e)
            return handle_database_error(
                error_type=ERROR_REDIS_CONNECTION_FAILED,
                operation_context={
                    "operation": "connection",
                    "error_details": str(e)
                },
                error_id="REDIS_CONN_001"
            )

    def set(self, key: str, value: Any, expire: Optional[int] = None) -> Union[bool, Dict[str, Any]]:
        """
        Set a key-value pair in Redis with optional expiration time
        Args:
            key: Redis key
            value: Value to store (will be JSON serialized if not string)
            expire: Expiration time in seconds
        Returns:
            True if successful, error response otherwise
        """
        try:
            if not isinstance(value, str):
                value = json.dumps(value)
            
            result = self.redis_client.set(key, value, ex=expire)
            return bool(result)
        except (redis.RedisError, json.JSONEncodeError) as e:
            return handle_database_error(
                error_type=ERROR_REDIS_SET_FAILED,
                operation_context={
                    "operation": "set",
                    "key": key,
                    "error_details": str(e)
                },
                error_id="REDIS_SET_001"
            )

    def get(self, key: str, deserialize: bool = True) -> Union[Optional[Any], Dict[str, Any]]:
        """
        Get value by key from Redis
        Args:
            key: Redis key
            deserialize: Whether to attempt JSON deserialization
        Returns:
            Value if found, None if not found, error response if error
        """
        try:
            value = self.redis_client.get(key)
            if value is None:
                return None
            
            if deserialize:
                try:
                    return json.loads(value)
                except json.JSONDecodeError:
                    return value
            return value
        except redis.RedisError as e:
            return handle_database_error(
                error_type=ERROR_REDIS_GET_FAILED,
                operation_context={
                    "operation": "get",
                    "key": key,
                    "error_details": str(e)
                },
                error_id="REDIS_GET_001"
            )

    def delete(self, key: str) -> Union[bool, Dict[str, Any]]:
        """
        Delete a key from Redis
        Args:
            key: Redis key to delete
        Returns:
            True if key was deleted, False if key didn't exist, error response if error
        """
        try:
            result = self.redis_client.delete(key)
            return bool(result)
        except redis.RedisError as e:
            return handle_database_error(
                error_type=ERROR_REDIS_DELETE_FAILED,
                operation_context={
                    "operation": "delete",
                    "key": key,
                    "error_details": str(e)
                },
                error_id="REDIS_DEL_001"
            )

    def exists(self, key: str) -> Union[bool, Dict[str, Any]]:
        """
        Check if a key exists in Redis
        Args:
            key: Redis key to check
        Returns:
            True if key exists, False otherwise, error response if error
        """
        try:
            result = self.redis_client.exists(key)
            return bool(result)
        except redis.RedisError as e:
            return handle_database_error(
                error_type=ERROR_REDIS_EXISTS_FAILED,
                operation_context={
                    "operation": "exists",
                    "key": key,
                    "error_details": str(e)
                },
                error_id="REDIS_EXISTS_001"
            )

    def expire(self, key: str, seconds: int) -> Union[bool, Dict[str, Any]]:
        """
        Set expiration time for a key
        Args:
            key: Redis key
            seconds: Expiration time in seconds
        Returns:
            True if expiration was set, False if key doesn't exist, error response if error
        """
        try:
            result = self.redis_client.expire(key, seconds)
            return bool(result)
        except redis.RedisError as e:
            return handle_database_error(
                error_type=ERROR_REDIS_EXPIRE_FAILED,
                operation_context={
                    "operation": "expire",
                    "key": key,
                    "seconds": seconds,
                    "error_details": str(e)
                },
                error_id="REDIS_EXPIRE_001"
            )

    def ttl(self, key: str) -> Union[int, Dict[str, Any]]:
        """
        Get time to live for a key
        Args:
            key: Redis key
        Returns:
            TTL in seconds, -1 if no expiration, -2 if key doesn't exist, error response if error
        """
        try:
            result = self.redis_client.ttl(key)
            return result
        except redis.RedisError as e:
            return handle_database_error(
                error_type=ERROR_REDIS_TTL_FAILED,
                operation_context={
                    "operation": "ttl",
                    "key": key,
                    "error_details": str(e)
                },
                error_id="REDIS_TTL_001"
            )

    def keys(self, pattern: str = "*") -> Union[list, Dict[str, Any]]:
        """
        Get keys matching pattern
        Args:
            pattern: Key pattern (default: all keys)
        Returns:
            List of matching keys, error response if error
        """
        try:
            result = self.redis_client.keys(pattern)
            return result
        except redis.RedisError as e:
            return handle_database_error(
                error_type=ERROR_REDIS_KEYS_FAILED,
                operation_context={
                    "operation": "keys",
                    "pattern": pattern,
                    "error_details": str(e)
                },
                error_id="REDIS_KEYS_001"
            )

    def flush_db(self) -> Union[bool, Dict[str, Any]]:
        """
        Flush all keys from current database
        Returns:
            True if successful, error response if error
        """
        try:
            result = self.redis_client.flushdb()
            return bool(result)
        except redis.RedisError as e:
            return handle_database_error(
                error_type=ERROR_REDIS_FLUSH_FAILED,
                operation_context={
                    "operation": "flush_db",
                    "error_details": str(e)
                },
                error_id="REDIS_FLUSH_001"
            )

    def ping(self) -> Union[bool, Dict[str, Any]]:
        """
        Ping Redis server
        Returns:
            True if successful, error response if error
        """
        try:
            result = self.redis_client.ping()
            return bool(result)
        except redis.RedisError as e:
            return handle_database_error(
                error_type=ERROR_REDIS_PING_FAILED,
                operation_context={
                    "operation": "ping",
                    "error_details": str(e)
                },
                error_id="REDIS_PING_001"
            )
