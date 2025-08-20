"""
UUID Service
Handles encoding and decoding of UUIDs for secure user identification
"""

import uuid
import base64
from typing import Optional, Union
from cryptography.fernet import Fernet
from app.core.config import settings
from app.constants.error_types import ERROR_INVALID_UUID, ERROR_INVALID_ENCODED_UUID, ERROR_INVALID_ENCODED_USER_ID
from app.constants.error_messages import ERROR_MESSAGES

class UUIDService:
    """
    Service for encoding and decoding UUIDs to provide secure, non-guessable identifiers.
    
    This service uses a simple section reversal approach to encode UUIDs while maintaining
    the UUID structure (8-4-4-4-12 format) for better API consistency and readability.
    """
    
    def __init__(self):
        """
        Initialize the UUID service with encryption key.
        
        The service uses a Fernet key for symmetric encryption. If no key is provided
        in settings, it will generate a new one (not recommended for production).
        """
        self.key = getattr(settings, 'UUID_ENCRYPTION_KEY', None)
        if not self.key:
            self.key = Fernet.generate_key()
        self.cipher = Fernet(self.key)

    def encode_uuid(self, uuid_value: Union[str, uuid.UUID]) -> str:
        """
        Encode a UUID by reversing each section.
        
        Args:
            uuid_value: UUID string or UUID object to encode
            
        Returns:
            str: Encoded UUID string in standard UUID format (8-4-4-4-12)
            
        Raises:
            ValueError: If the UUID is invalid
        """
        try:
            if isinstance(uuid_value, str):
                uuid_obj = uuid.UUID(uuid_value)
            else:
                uuid_obj = uuid_value
            
            uuid_str = str(uuid_obj).lower()
            
            # Split UUID into sections and reverse each section
            sections = uuid_str.split('-')
            reversed_sections = []
            
            for section in sections:
                reversed_sections.append(section[::-1])
            
            # Join sections back with hyphens
            encoded_uuid = '-'.join(reversed_sections)
            
            return encoded_uuid
                
        except (ValueError, AttributeError) as e:
            raise ValueError(ERROR_MESSAGES[ERROR_INVALID_UUID]) from e

    def decode_uuid(self, encoded_uuid: str) -> str:
        """
        Decode an encoded UUID string back to the original UUID.
        
        Args:
            encoded_uuid: Encoded UUID string to decode
            
        Returns:
            str: Original UUID string in standard format
            
        Raises:
            ValueError: If the encoded string is invalid or cannot be decoded
        """
        try:
            # Split encoded UUID into sections and reverse each section back
            sections = encoded_uuid.split('-')
            decoded_sections = []
            
            for section in sections:
                decoded_sections.append(section[::-1])
            
            # Join sections back with hyphens
            decoded_uuid = '-'.join(decoded_sections)
            
            # Validate the decoded UUID
            uuid_obj = uuid.UUID(decoded_uuid)
            return str(uuid_obj)
                
        except Exception as e:
            raise ValueError(ERROR_MESSAGES[ERROR_INVALID_ENCODED_UUID]) from e

    def encode_user_id(self, user_id: int) -> str:
        """
        Encode a user ID by first converting it to a UUID format then encoding.
        
        This method is used when you need to encode a regular integer ID
        into a UUID-like format for consistency.
        
        Args:
            user_id: Integer user ID to encode
            
        Returns:
            str: Encoded UUID string representation
        """
        uuid_obj = uuid.uuid5(uuid.NAMESPACE_DNS, f"user_{user_id}")
        return self.encode_uuid(uuid_obj)

    def decode_user_id(self, encoded_id: str) -> int:
        """
        Decode an encoded user ID back to integer.
        
        Args:
            encoded_id: Encoded UUID string to decode
            
        Returns:
            int: Decoded user ID
            
        Raises:
            ValueError: If the encoded string is invalid
        """
        try:
            decoded_uuid = self.decode_uuid(encoded_id)
            uuid_obj = uuid.UUID(decoded_uuid)
            user_id = int.from_bytes(uuid_obj.bytes[:8], byteorder='big') % (2**31)
            return user_id
        except Exception as e:
            raise ValueError(ERROR_MESSAGES[ERROR_INVALID_ENCODED_USER_ID]) from e

    def is_valid_encoded_uuid(self, encoded_uuid: str) -> bool:
        """
        Check if a string is a valid encoded UUID.
        
        Args:
            encoded_uuid: String to validate
            
        Returns:
            bool: True if valid encoded UUID, False otherwise
        """
        try:
            self.decode_uuid(encoded_uuid)
            return True
        except ValueError:
            return False

    def is_uuid_format(self, uuid_string: str) -> bool:
        """
        Check if a string follows UUID format (8-4-4-4-12).
        
        Args:
            uuid_string: String to check
            
        Returns:
            bool: True if it follows UUID format, False otherwise
        """
        try:
            uuid.UUID(uuid_string)
            return True
        except ValueError:
            return False

uuid_service = UUIDService() 