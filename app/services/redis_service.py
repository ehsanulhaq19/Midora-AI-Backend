import json
import redis
from typing import Any, Optional, List
from app.core.config import settings
from fastapi import HTTPException, status


class RedisService:
    def __init__(self):
        """
        Initialize Redis connection using the configured Redis URL
        """
        try:
            self.redis_client = redis.from_url(
                settings.REDIS_URL,
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5,
                retry_on_timeout=True
            )
            self.redis_client.ping()
        except redis.RedisError as e:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"Redis connection failed: {str(e)}"
            )

    def set(self, key: str, value: Any, expire: Optional[int] = None) -> bool:
        """
        Set a key-value pair in Redis with optional expiration time
        Args:
            key: Redis key
            value: Value to store (will be JSON serialized if not string)
            expire: Expiration time in seconds
        Returns:
            True if successful, False otherwise
        """
        try:
            if not isinstance(value, str):
                value = json.dumps(value)
            
            result = self.redis_client.set(key, value, ex=expire)
            return bool(result)
        except (redis.RedisError, json.JSONEncodeError) as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to set key {key}: {str(e)}"
            )

    def get(self, key: str, deserialize: bool = True) -> Optional[Any]:
        """
        Get value by key from Redis
        Args:
            key: Redis key
            deserialize: Whether to attempt JSON deserialization
        Returns:
            Value if found, None otherwise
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
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to get key {key}: {str(e)}"
            )

    def delete(self, key: str) -> bool:
        """
        Delete a key from Redis
        Args:
            key: Redis key to delete
        Returns:
            True if key was deleted, False if key didn't exist
        """
        try:
            result = self.redis_client.delete(key)
            return bool(result)
        except redis.RedisError as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to delete key {key}: {str(e)}"
            )

    def exists(self, key: str) -> bool:
        """
        Check if a key exists in Redis
        Args:
            key: Redis key to check
        Returns:
            True if key exists, False otherwise
        """
        try:
            return bool(self.redis_client.exists(key))
        except redis.RedisError as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to check existence of key {key}: {str(e)}"
            )

    def expire(self, key: str, seconds: int) -> bool:
        """
        Set expiration time for a key
        Args:
            key: Redis key
            seconds: Expiration time in seconds
        Returns:
            True if expiration was set, False if key doesn't exist
        """
        try:
            return bool(self.redis_client.expire(key, seconds))
        except redis.RedisError as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to set expiration for key {key}: {str(e)}"
            )

    def ttl(self, key: str) -> int:
        """
        Get time to live for a key
        Args:
            key: Redis key
        Returns:
            TTL in seconds, -1 if key exists but has no expiration, -2 if key doesn't exist
        """
        try:
            return self.redis_client.ttl(key)
        except redis.RedisError as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to get TTL for key {key}: {str(e)}"
            )

    def keys(self, pattern: str = "*") -> List[str]:
        """
        Get all keys matching a pattern
        Args:
            pattern: Pattern to match (default: all keys)
        Returns:
            List of matching keys
        """
        try:
            return self.redis_client.keys(pattern)
        except redis.RedisError as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to get keys with pattern {pattern}: {str(e)}"
            )

    def flushdb(self) -> bool:
        """
        Clear all keys from the current database
        Returns:
            True if successful
        """
        try:
            return bool(self.redis_client.flushdb())
        except redis.RedisError as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to flush database: {str(e)}"
            )

    def close(self) -> None:
        """
        Close the Redis connection
        """
        try:
            self.redis_client.close()
        except redis.RedisError:
            pass
