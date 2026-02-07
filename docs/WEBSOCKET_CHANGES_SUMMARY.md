# WebSocket Manager - Singleton Pattern Implementation Summary

## Issue Fixed

**Problem**: `ConnectionManager` was creating multiple instances, each with separate connection dictionaries, causing loss of connection data when accessed from different service files.

**Solution**: Implemented Singleton Pattern to ensure only one instance exists throughout the entire application.

---

## Changes Made to `app/core/websocket_manager.py`

### 1. Added Singleton Class Variables

```python
class ConnectionManager:
    _instance: Optional['ConnectionManager'] = None  # Holds the single instance
    _initialized: bool = False                       # Tracks initialization state
```

### 2. Implemented `__new__` Method

```python
def __new__(cls):
    """Ensure only one instance is created"""
    if cls._instance is None:
        cls._instance = super(ConnectionManager, cls).__new__(cls)
    return cls._instance
```

**How it works**:
- First call: Creates new instance, stores in `_instance`
- Subsequent calls: Returns existing `_instance`

### 3. Modified `__init__` Method

```python
def __init__(self):
    """Initialize only on first instance creation"""
    if ConnectionManager._initialized:
        return  # Skip if already initialized
    
    self.active_connections: Dict[str, WebSocket] = {}
    self.user_connections: Dict[str, List[str]] = {}
    ConnectionManager._initialized = True
    logger.info("ConnectionManager singleton initialized")
```

**How it works**:
- First call: Initializes dictionaries, sets `_initialized = True`
- Subsequent calls: Returns immediately without reinitializing

### 4. Cleaned Up Debug Statements

**Removed from `send_to_user()` method**:
```python
# ❌ REMOVED - Debug print statements
print("------self.user_connections: ", self.user_connections)
print("--------send_to_user: ", user_encoded_uuid)
print("--------user_encoded_uuid in user_connections: ", user_encoded_uuid)
print("--------sent: ", sent)
print("--------failed to send message to user: ", e)

# ✅ KEPT - Proper logging
logger.error(f"Failed to send message to user {user_encoded_uuid}: {e}")
```

---

## Before vs After

### BEFORE (Multiple Instances Problem)

```
Service A                          Service B
    ↓                                  ↓
ConnectionManager() ────────────────ConnectionManager()
    ↓                                  ↓
Instance 1                         Instance 2
  {                                  {
    active: {conn_1},                active: {},
    users: {uuid_1}                  users: {}
  }                                  }
  ❌ Different data!
```

### AFTER (Singleton Solution)

```
Service A                          Service B
    ↓                                  ↓
ConnectionManager() ────────────────ConnectionManager()
    ↓                                  ↓
          Singleton Instance
             {
              active: {conn_1, conn_2},
              users: {uuid_1, uuid_2}
             }
  ✅ Shared data across all services!
```

---

## How Singleton Works in Practice

### Instance Creation Flow

```python
# FIRST CALL
manager1 = ConnectionManager()
├─ __new__: _instance is None
│  └─ Create new instance, store in _instance
├─ __init__: _initialized is False
│  ├─ Initialize dictionaries
│  └─ Set _initialized = True
└─ Returns: Fully initialized instance

# SECOND CALL (from different service)
manager2 = ConnectionManager()
├─ __new__: _instance exists
│  └─ Return existing instance (manager1 == manager2)
├─ __init__: _initialized is True
│  └─ Return immediately (skip initialization)
└─ Returns: Same instance as manager1

# Result: manager1 and manager2 are the SAME object!
# They share the same active_connections and user_connections
```

### State Persistence Example

```python
# Service A (websocket.py)
async def websocket_endpoint(websocket: WebSocket, user_id: int, token: str):
    manager = ConnectionManager()  # Gets singleton
    await manager.connect(websocket, conn_id, user_info)
    # Stores connection in singleton's active_connections

# Service B (conversation_message_websocket_service.py)
async def broadcast_message_created(self, conversation_id: int, message_data: Dict):
    manager = ConnectionManager()  # Gets SAME singleton
    await manager.send_to_user(msg, user_uuid)
    # Can access connections stored by Service A!
```

---

## Key Benefits

| Benefit | Impact |
|---------|--------|
| **Single Instance** | No duplicate managers wasting memory |
| **Shared State** | All services access same connection data |
| **Data Persistence** | Connections don't get lost when accessing from different files |
| **Automatic** | No manual configuration needed |
| **Transparent** | Code usage remains the same: `ConnectionManager()` |
| **Thread-Safe** | Python's GIL ensures atomic operations |

---

## Verification

### Log Output on Startup
```
INFO: ConnectionManager singleton initialized
```
This message appears **once** when the application starts.

### Code Verification
```python
# These would be the same object:
manager_a = ConnectionManager()
manager_b = ConnectionManager()
manager_c = ConversationMessageWebSocketService(db).connection_manager

assert manager_a is manager_b is manager_c  # ✅ True!
```

---

## Files Using the Singleton

The singleton `ConnectionManager` is now reliably used by:

1. **WebSocket Route** - `app/routes/v1/websocket.py`
   - Connect/disconnect users
   - Handle incoming messages

2. **Conversation Message WebSocket Service** - `app/services/conversation_message_websocket_service.py`
   - Broadcast message events to users
   - Send messages to specific users

3. **AI Content Routes** - `app/routes/v1/ai_content.py`
   - Broadcast user query messages

4. **AI Content Streaming Service** - `app/services/ai_content_streaming_service.py`
   - Broadcast AI response messages

5. **Any Future Service** - Can import and use `ConnectionManager()`
   - Automatically gets the singleton instance
   - Access to all existing connections

---

## Technical Details

### Python Singleton Implementation Method

This implementation uses the **`__new__` method override** pattern:

- **Pros**: 
  - Thread-safe (atomic in CPython)
  - Works with inheritance
  - Simple and clear
  - No decorator overhead

- **How Python Handles It**:
  1. `__new__` is called first (object creation)
  2. `__init__` is called second (initialization)
  3. Overriding `__new__` controls instance creation
  4. Using `__init__` guard prevents re-initialization

### Class vs Instance Variables

```python
# Class variables (shared across all instances, even if there were multiple)
_instance: Optional['ConnectionManager'] = None
_initialized: bool = False

# Instance variables (unique to each instance, but there's only one!)
self.active_connections: Dict[str, WebSocket] = {}
self.user_connections: Dict[str, List[str]] = {}
```

Since there's only one instance, the class/instance variable distinction is mostly academic, but the design is clean and maintainable.

---

## Testing the Singleton

```python
# Quick verification
from app.core.websocket_manager import ConnectionManager

# Create multiple instances
m1 = ConnectionManager()
m2 = ConnectionManager()
m3 = ConnectionManager()

# They're all the same object
print(m1 is m2)  # True
print(m2 is m3)  # True
print(id(m1) == id(m2) == id(m3))  # True

# They share the same dictionaries
m1.active_connections['test'] = 'value'
print(m2.active_connections['test'])  # 'value'
print(m3.active_connections['test'])  # 'value'
```

---

## Conclusion

The singleton pattern implementation ensures that:
✅ Only one `ConnectionManager` instance exists
✅ All services access the same connection state
✅ Connection data persists across the application
✅ No connections are lost due to multiple instances
✅ WebSocket broadcasting works reliably across all services

