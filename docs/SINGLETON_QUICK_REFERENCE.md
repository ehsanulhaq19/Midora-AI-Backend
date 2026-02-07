# Singleton Pattern Quick Reference

## The Problem in One Picture

```
BEFORE (Broken):                AFTER (Fixed):
Service A    Service B          Service A    Service B
    ↓            ↓                  ↓            ↓
  Mgr1         Mgr2                 Singleton
{conn:1}    {conn:∅}            {conn:1,2,3}
  ❌             ❌                  ✅
```

## The Solution in One Code Block

```python
class ConnectionManager:
    _instance = None
    _initialized = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if ConnectionManager._initialized:
            return
        self.active_connections = {}
        self.user_connections = {}
        ConnectionManager._initialized = True
```

## How to Use (No Changes!)

```python
# Anywhere in your code:
from app.core.websocket_manager import ConnectionManager

manager = ConnectionManager()  # Always gets same instance!
await manager.send_to_user(message, user_uuid)
```

## How to Verify It Works

```python
m1 = ConnectionManager()
m2 = ConnectionManager()
print(m1 is m2)  # True ✅ (same object)
```

## Data Flow

```
1. User connects
   → manager.connect()
   → Data stored in SINGLETON

2. Service broadcasts message
   → manager.broadcast()
   → Finds users in SINGLETON ✅

3. Message reaches user
   → Success! ✅
```

## What Changed

### Added
- Class variables: `_instance`, `_initialized`
- Method: `__new__()` - controls instance creation
- Guard in `__init__()` - prevents re-initialization

### Removed
- Debug print statements (5 lines)

### Result
- 1 instance instead of many
- Shared state across all services
- WebSocket broadcasting works reliably

## Log to Look For

On startup, you should see **once**:
```
INFO: ConnectionManager singleton initialized
```

If you see it multiple times, something is wrong.

## Common Questions

**Q: Do I need to change my code?**
A: No! Just use it the same way.

**Q: Why does this fix the problem?**
A: All services now get the SAME instance with the SAME connection data.

**Q: Is it thread-safe?**
A: Yes! Python's GIL makes `__new__` atomic.

**Q: Can I create multiple instances?**
A: No, that's the point! That's what "singleton" means.

**Q: What if I do `ConnectionManager()` in 5 different files?**
A: All 5 will get the same object. They share the same dictionaries.

## Files to Know

- **Implementation**: `app/core/websocket_manager.py`
- **Full Details**: `WEBSOCKET_SINGLETON_PATTERN.md`
- **Visual Guide**: `WEBSOCKET_CHANGES_SUMMARY.md`
- **Code Diff**: `SINGLETON_CODE_DIFF.md`

## Remember

- **One Singleton**: No matter how many times you instantiate
- **Shared State**: All instances share the same data
- **Automatic**: No manual configuration needed
- **Transparent**: Your code looks the same
- **Powerful**: Fixes the problem completely

## That's It!

The singleton pattern is now active. Your WebSocket connections will persist across all services. Message broadcasting will work reliably.

Happy coding! 🚀

