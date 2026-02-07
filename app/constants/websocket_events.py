"""
WebSocket Event Constants
Defines all message types and event constants used in WebSocket communication
"""

# ============================================================================
# Client → Server Message Types
# ============================================================================

# Ping/Pong Keep-Alive
PING = "ping"

# Event Retrieval
GET_PENDING = "get_pending"

# ============================================================================
# Server → Client Message Types
# ============================================================================

# Connection Management
CONNECTION_ESTABLISHED = "connection_established"

# Message Events (Main Event Types)
MESSAGE_GENERATE = "message_generate"
MESSAGE_REGENERATE = "message_regenerate"

# Keep-Alive Response
PONG = "pong"

# Event Retrieval Response
PENDING_CHECK_COMPLETE = "pending_check_complete"

# Error Messages
ERROR = "error"

# ============================================================================
# Event Type Collections
# ============================================================================

# Client request message types
CLIENT_MESSAGE_TYPES = {
    PING,
    GET_PENDING,
}

# Server event message types
SERVER_EVENT_TYPES = {
    CONNECTION_ESTABLISHED,
    MESSAGE_GENERATE,
    MESSAGE_REGENERATE,
    PONG,
    PENDING_CHECK_COMPLETE,
    ERROR,
}

# All valid message types
ALL_MESSAGE_TYPES = CLIENT_MESSAGE_TYPES | SERVER_EVENT_TYPES

# Message types that represent actual message delivery
CONTENT_MESSAGE_TYPES = {
    MESSAGE_GENERATE,
    MESSAGE_REGENERATE,
}

# Message types that require user action/processing
INTERACTIVE_MESSAGE_TYPES = {
    MESSAGE_GENERATE,
    MESSAGE_REGENERATE,
    ERROR,
}

# Message types that are system/meta messages
SYSTEM_MESSAGE_TYPES = {
    CONNECTION_ESTABLISHED,
    PONG,
    PENDING_CHECK_COMPLETE,
}

# Conversation message event types (broadcast to all conversation users)
MESSAGE_CREATED = "message_created"
MESSAGE_UPDATED = "message_updated"
MESSAGE_DELETED = "message_deleted"

# Conversation message event types collection
CONVERSATION_MESSAGE_EVENT_TYPES = {
    MESSAGE_CREATED,
    MESSAGE_UPDATED,
    MESSAGE_DELETED,
}

# ============================================================================
# WebSocket Error Codes
# ============================================================================

# Authentication errors
ERROR_CODE_NO_TOKEN = 4001
ERROR_CODE_INVALID_TOKEN = 4001
ERROR_CODE_AUTH_FAILED = 4001

# Validation errors
ERROR_CODE_INVALID_UUID = 4002
ERROR_CODE_INVALID_FORMAT = 4003

# Server errors
ERROR_CODE_INTERNAL_ERROR = 1011

# ============================================================================
# WebSocket Close Codes (as per WebSocket standard)
# ============================================================================

CLOSE_CODE_NORMAL = 1000
CLOSE_CODE_GOING_AWAY = 1001
CLOSE_CODE_PROTOCOL_ERROR = 1002
CLOSE_CODE_UNSUPPORTED_DATA = 1003
CLOSE_CODE_NO_STATUS = 1005
CLOSE_CODE_ABNORMAL_CLOSE = 1006
CLOSE_CODE_INVALID_FRAME_PAYLOAD = 1007
CLOSE_CODE_POLICY_VIOLATION = 1008
CLOSE_CODE_MESSAGE_TOO_BIG = 1009
CLOSE_CODE_MISSING_EXTENSION = 1010
CLOSE_CODE_INTERNAL_ERROR = 1011
CLOSE_CODE_SERVICE_RESTART = 1012
CLOSE_CODE_TRY_AGAIN_LATER = 1013
CLOSE_CODE_BAD_GATEWAY = 1014
CLOSE_CODE_TLS_HANDSHAKE = 1015

# Custom WebSocket close codes (4000-4999)
CLOSE_CODE_CUSTOM_AUTH_FAILED = 4001
CLOSE_CODE_CUSTOM_INVALID_UUID = 4002
CLOSE_CODE_CUSTOM_INVALID_MESSAGE = 4003

# ============================================================================
# Message Structure Defaults
# ============================================================================

DEFAULT_PING_INTERVAL = 30000  # milliseconds (30 seconds)
DEFAULT_MESSAGE_TIMEOUT = 5000  # milliseconds (5 seconds)
DEFAULT_RECONNECT_DELAY = 3000  # milliseconds (3 seconds)
DEFAULT_MAX_RECONNECT_ATTEMPTS = 5

# ============================================================================
# Message Type Validation
# ============================================================================


def is_valid_message_type(message_type: str) -> bool:
    """
    Validate if a message type is known and valid.
    
    Args:
        message_type: Message type string to validate
        
    Returns:
        bool: True if valid, False otherwise
    """
    return message_type in ALL_MESSAGE_TYPES


def is_server_message_type(message_type: str) -> bool:
    """
    Check if message type is sent by server.
    
    Args:
        message_type: Message type string to check
        
    Returns:
        bool: True if server message type, False otherwise
    """
    return message_type in SERVER_EVENT_TYPES


def is_client_message_type(message_type: str) -> bool:
    """
    Check if message type is sent by client.
    
    Args:
        message_type: Message type string to check
        
    Returns:
        bool: True if client message type, False otherwise
    """
    return message_type in CLIENT_MESSAGE_TYPES


def is_content_message(message_type: str) -> bool:
    """
    Check if message type represents actual content delivery.
    
    Args:
        message_type: Message type string to check
        
    Returns:
        bool: True if content message, False otherwise
    """
    return message_type in CONTENT_MESSAGE_TYPES


def is_system_message(message_type: str) -> bool:
    """
    Check if message type is a system/meta message.
    
    Args:
        message_type: Message type string to check
        
    Returns:
        bool: True if system message, False otherwise
    """
    return message_type in SYSTEM_MESSAGE_TYPES

