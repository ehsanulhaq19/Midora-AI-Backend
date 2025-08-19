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
    
    This service uses Fernet symmetric encryption to encode UUIDs into base64 strings
    that can be safely transmitted in API responses without exposing internal database IDs.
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

    def encode_uuid(self, uuid_value: Union[str, uuid.UUID], max_length: int = 22) -> str:
        """
        Encode a UUID into a secure base64 string that fits within max_length.
        
        Args:
            uuid_value: UUID string or UUID object to encode
            max_length: Maximum length of the encoded string (default: 22)
            
        Returns:
            str: Base64 encoded string representation of the UUID, fitting within max_length
            
        Raises:
            ValueError: If the UUID is invalid or max_length is too small
        """
        try:
            if isinstance(uuid_value, str):
                uuid_obj = uuid.UUID(uuid_value)
            else:
                uuid_obj = uuid_value
            
            if max_length < 16:
                raise ValueError(f"max_length must be at least 16 characters, got {max_length}")
            
            uuid_bytes = uuid_obj.bytes
            
            encrypted_bytes = self.cipher.encrypt(uuid_bytes)
            encoded_string = base64.urlsafe_b64encode(encrypted_bytes).decode('utf-8')

            encoded_string = encoded_string.rstrip('=')
            
            if len(encoded_string) > max_length:
                import hashlib
                import struct
                
                hash_input = uuid_bytes + self.key
                hash_obj = hashlib.sha256(hash_input)
                hash_bytes = hash_obj.digest()
                short_bytes = hash_bytes[:8]
                
                encoded_string = base64.urlsafe_b64encode(short_bytes).decode('utf-8')
                encoded_string = encoded_string.rstrip('=')
                
                if len(encoded_string) > max_length:
                    encoded_string = encoded_string[:max_length]
                
            return encoded_string
            
        except (ValueError, AttributeError) as e:
            raise ValueError(ERROR_MESSAGES[ERROR_INVALID_UUID]) from e

    def decode_uuid(self, encoded_uuid: str) -> str:
        """
        Decode a base64 encoded string back to UUID.
        
        Args:
            encoded_uuid: Base64 encoded string to decode
            
        Returns:
            str: UUID string in standard format
            
        Raises:
            ValueError: If the encoded string is invalid or cannot be decoded
        """
        try:
            try:
                padding_needed = len(encoded_uuid) % 4
                if padding_needed:
                    encoded_uuid += '=' * (4 - padding_needed)
                
                encrypted_bytes = base64.urlsafe_b64decode(encoded_uuid.encode('utf-8'))
                decrypted_bytes = self.cipher.decrypt(encrypted_bytes)
                uuid_obj = uuid.UUID(bytes=decrypted_bytes)
                return str(uuid_obj)
            except (ValueError, base64.binascii.Error):
                if len(encoded_uuid) <= 11:
                    raise ValueError("Short encoded UUID cannot be fully decoded back to original UUID")
                else:
                    raise
                    
        except Exception as e:
            raise ValueError(ERROR_MESSAGES[ERROR_INVALID_ENCODED_UUID]) from e

    def is_short_format(self, encoded_uuid: str) -> bool:
        """
        Check if an encoded UUID is in short format (non-reversible).
        
        Args:
            encoded_uuid: String to check
            
        Returns:
            bool: True if it's a short format that cannot be fully decoded
        """
        return len(encoded_uuid) <= 11

    def encode_user_id(self, user_id: int) -> str:
        """
        Encode a user ID by first converting it to a UUID format then encoding.
        
        This method is used when you need to encode a regular integer ID
        into a UUID-like format for consistency.
        
        Args:
            user_id: Integer user ID to encode
            
        Returns:
            str: Base64 encoded string representation
        """
        uuid_obj = uuid.uuid5(uuid.NAMESPACE_DNS, f"user_{user_id}")
        return self.encode_uuid(uuid_obj)

    def decode_user_id(self, encoded_id: str) -> int:
        """
        Decode an encoded user ID back to integer.
        
        Args:
            encoded_id: Base64 encoded string to decode
            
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
            if self.is_short_format(encoded_uuid):
                try:
                    padding_needed = len(encoded_uuid) % 4
                    if padding_needed:
                        test_uuid = encoded_uuid + '=' * (4 - padding_needed)
                    else:
                        test_uuid = encoded_uuid
                    base64.urlsafe_b64decode(test_uuid.encode('utf-8'))
                    return True
                except (ValueError, base64.binascii.Error):
                    return False
            else:
                self.decode_uuid(encoded_uuid)
                return True
        except ValueError:
            return False

uuid_service = UUIDService() 