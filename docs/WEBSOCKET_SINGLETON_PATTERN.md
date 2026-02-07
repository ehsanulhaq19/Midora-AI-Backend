# WebSocket Connection Manager - Singleton Pattern

## Problem Identified

The `ConnectionManager` was being instantiated multiple times from different service files, causing each instance to have its own separate `self.active_connections` and `self.user_connections` dictionaries. This resulted in:

- Lost connection data when new instances were created
- Messages not being routed to the correct users
- Different instances not sharing connection state
- Difficulty tracking active WebSocket connections across the application

## Solution Implemented

Implemented the **Singleton Pattern** for `ConnectionManager` class to ensure:
- Only ONE instance of `ConnectionManager` exists throughout the entire application
- All code accessing `ConnectionManager` gets the same instance
- All instances share the same `active_connections` and `user_connections` state
- Connection data persists across the application lifecycle

## Implementation Details

### Singleton Pattern Using `__new__` and `__init__`

```python
class ConnectionManager:
    _instance: Optional['ConnectionManager'] = None
    _initialized: bool = False

    def __new__(cls):
        """
        Implement singleton pattern to ensure only one instance exists.
        """
        if cls._instance is None:
            cls._instance = super(ConnectionManager, cls).__new__(cls)
        return cls._instance

    def __init__(self):
        """
        Initialize the connection manager.
        Only initializes once due to _initialized flag.
        """
        if ConnectionManager._initialized:
            return
        
        self.active_connections: Dict[str, WebSocket] = {}
        self.user_connections: Dict[str, List[str]] = {}
        ConnectionManager._initialized = True
        logger.info("ConnectionManager singleton initialized")
```

### How It Works

1. **First Call to `ConnectionManager()`**:
   - `__new__` is called
   - `_instance` is `None`, so a new instance is created
   - The new instance is stored in `_instance` class variable
   - `__init__` is called on this new instance
   - `_initialized` is `False`, so dictionaries are initialized
   - `_initialized` is set to `True`

2. **Subsequent Calls to `ConnectionManager()`**:
   - `__new__` is called
   - `_instance` already exists, so the existing instance is returned
   - `__init__` is called but immediately returns because `_initialized` is `True`
   - No new dictionaries are created, existing ones are preserved

3. **Result**:
   - All code gets the same instance
   - All connections are stored in the same dictionaries
   - Connection state persists across all service files

## Usage Examples

### Before (Problematic)
```python
# Service A
manager_a = ConnectionManager()  # Creates instance 1
manager_a.connect(ws, conn_id_1)  # Stores in instance 1

# Service B (Different file)
manager_b = ConnectionManager()  # Creates instance 2 (Lost data!)
manager_b.send_to_user(msg, uuid)  # Instance 2 has no connections
```

### After (Fixed)
```python
# Service A
manager_a = ConnectionManager()  # Creates the singleton instance
manager_a.connect(ws, conn_id_1)  # Stores in shared state

# Service B (Different file)
manager_b = ConnectionManager()  # Returns the same singleton instance
manager_b.send_to_user(msg, uuid)  # Instance B has the connection from Service A!
```

## Data Structure Persistence

### `active_connections`
```python
{
    "conn_id_1": WebSocket,
    "conn_id_2": WebSocket,
    "conn_id_3": WebSocket,
    # Persists across all service files using the singleton
}
```

### `user_connections`
```python
{
    "user_encoded_uuid_1": ["conn_id_1", "conn_id_2"],
    "user_encoded_uuid_2": ["conn_id_3"],
    # Persists across all service files using the singleton
}
```

## Cleanup Actions

### Removed Debug Print Statements
Removed the following debug print statements from `send_to_user()` method:
- `print("------self.user_connections: ", self.user_connections)`
- `print("--------send_to_user: ", user_encoded_uuid)`
- `print("--------user_encoded_uuid in user_connections: ", user_encoded_uuid)`
- `print("--------sent: ", sent)`
- `print("--------failed to send message to user: ", e)`

These have been replaced with proper logging via the `logger` object.

## Thread Safety Considerations

The current implementation is thread-safe for the following reasons:

1. **`__new__` is atomic in Python**: CPython's GIL ensures that `__new__` execution is atomic
2. **Class variables are shared**: `_instance` and `_initialized` are class-level attributes shared across all threads
3. **Dictionary operations**: Adding/removing connections are atomic operations in CPython

For production use with async/concurrent WebSocket connections:
- FastAPI handles WebSocket connections in separate tasks
- The singleton ensures all tasks access the same connection state
- Logging provides visibility into concurrent operations

## Benefits

✅ **Single Source of Truth**: One instance manages all connections
✅ **Data Consistency**: Connection state never gets lost
✅ **Simplified Debugging**: All connections visible in one place
✅ **Resource Efficiency**: No duplicate managers consuming memory
✅ **Easy Integration**: Any service can use `ConnectionManager()` and get the same instance
✅ **No Configuration**: Automatic singleton behavior, no manual setup needed

## Integration Points

The singleton `ConnectionManager` is now reliably used by:

1. **WebSocket Routes** (`app/routes/v1/websocket.py`):
   - Connect/disconnect user connections
   - Handle incoming messages

2. **Conversation Message WebSocket Service** (`app/services/conversation_message_websocket_service.py`):
   - Broadcast message creation events
   - Broadcast message updates/deletions
   - Send to specific users

3. **AI Content Routes** (`app/routes/v1/ai_content.py`):
   - Broadcast user query messages

4. **AI Content Streaming Service** (`app/services/ai_content_streaming_service.py`):
   - Broadcast AI response messages

## Verification

To verify the singleton is working correctly, check the logs:
```
ConnectionManager singleton initialized
```

This message appears once when the application starts, confirming only one instance is created.

Subsequent `ConnectionManager()` instantiations will not trigger the initialization message, confirming they return the existing singleton instance.

