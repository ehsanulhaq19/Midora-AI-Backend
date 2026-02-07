# WebSocket Singleton - Visual Guide

## The Problem (Before)

```
┌─────────────────────────────────────────────────────────────────┐
│                    Application Memory                            │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  websocket.py                                                    │
│  ┌──────────────────────┐                                        │
│  │ ConnectionManager #1 │                                        │
│  ├──────────────────────┤                                        │
│  │ active_connections:  │                                        │
│  │ {conn_1, conn_2}     │                                        │
│  │ user_connections:    │                                        │
│  │ {uuid_1: [conn_1]}   │                                        │
│  └──────────────────────┘                                        │
│                                                                  │
│  conversation_message_websocket_service.py                      │
│  ┌──────────────────────┐                                        │
│  │ ConnectionManager #2 │                                        │
│  ├──────────────────────┤                    ← Different Object! │
│  │ active_connections:  │                                        │
│  │ {}                   │  ← Empty! Lost data!                   │
│  │ user_connections:    │                                        │
│  │ {}                   │                                        │
│  └──────────────────────┘                                        │
│                                                                  │
│  ai_content_streaming_service.py                                │
│  ┌──────────────────────┐                                        │
│  │ ConnectionManager #3 │                                        │
│  ├──────────────────────┤                    ← Different Object! │
│  │ active_connections:  │                                        │
│  │ {}                   │  ← Empty! Can't find users!            │
│  │ user_connections:    │                                        │
│  │ {}                   │                                        │
│  └──────────────────────┘                                        │
│                                                                  │
│  ❌ RESULT: Broadcasting fails, messages don't reach users!      │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## The Solution (After)

```
┌─────────────────────────────────────────────────────────────────┐
│                    Application Memory                            │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│                 SINGLETON INSTANCE                              │
│           (All services reference this)                         │
│                                                                  │
│         ┌──────────────────────────────────┐                    │
│         │  ConnectionManager (The One!)    │                    │
│         ├──────────────────────────────────┤                    │
│         │  active_connections:            │                    │
│         │  {                               │                    │
│         │    conn_1: WebSocket,            │                    │
│         │    conn_2: WebSocket,            │                    │
│         │    conn_3: WebSocket             │                    │
│         │  }                               │                    │
│         │  user_connections:              │                    │
│         │  {                               │                    │
│         │    uuid_1: [conn_1, conn_2],     │                    │
│         │    uuid_2: [conn_3]              │                    │
│         │  }                               │                    │
│         └──────────────────────────────────┘                    │
│                         △                                        │
│         ┌───────────────┼───────────────┐                       │
│         │               │               │                       │
│    websocket.py    service.py    streaming.py                  │
│    (imports)       (imports)      (imports)                    │
│    ConnectionM()   ConnectionM()  ConnectionM()               │
│         │               │               │                       │
│         └───────────────┼───────────────┘                       │
│                         │                                        │
│              All get the SAME object!                           │
│                                                                  │
│  ✅ RESULT: All services share the same connection state!       │
│  ✅ Broadcasting works! Messages reach all users!               │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## How Singleton Creation Works

### First Time

```
Code: manager = ConnectionManager()
        │
        ├─→ Python calls __new__
        │     │
        │     └─→ _instance is None?
        │         │
        │         ├─→ YES: Create new object
        │         │        Store in _instance
        │         │        Return it
        │         │
        │
        ├─→ Python calls __init__
        │     │
        │     └─→ _initialized is True?
        │         │
        │         └─→ NO: Initialize dictionaries
        │                Set _initialized = True
        │                Log "initialized"
        │
        └─→ Return: Initialized instance
             Log: "ConnectionManager singleton initialized"
```

### Subsequent Times

```
Code: manager = ConnectionManager()
        │
        ├─→ Python calls __new__
        │     │
        │     └─→ _instance is None?
        │         │
        │         └─→ NO: Return existing _instance
        │                (Same object as before)
        │
        ├─→ Python calls __init__
        │     │
        │     └─→ _initialized is True?
        │         │
        │         └─→ YES: Return immediately
        │                 (Skip initialization)
        │
        └─→ Return: Same instance as before
             No logging (already initialized)
```

---

## Data Flow Architecture

### User Connects

```
User opens WebSocket
        │
        ├─→ websocket_endpoint()
        │    (in websocket.py)
        │
        └─→ ConnectionManager()
             (Gets SINGLETON)
             │
             ├─→ connect(websocket, conn_id, user_info)
             │    │
             │    └─→ Store in SINGLETON:
             │         active_connections[conn_id] = ws
             │         user_connections[uuid] = [conn_id, ...]
             │
             └─→ ✅ Connection stored in shared state
```

### Service Broadcasts Message

```
AI generates response
        │
        ├─→ ai_content_streaming_service.py
        │    │
        │    └─→ ConversationMessageWebSocketService()
        │         │
        │         └─→ broadcast_message_created()
        │              │
        │              └─→ ConnectionManager()
        │                  (Gets SAME SINGLETON!)
        │                  │
        │                  ├─→ Send to all conversation users
        │                  │    │
        │                  │    └─→ Access SINGLETON:
        │                  │         user_connections[uuid]
        │                  │         (Has the data from step 1!) ✅
        │                  │
        │                  └─→ send_to_user(message, uuid)
        │
        └─→ ✅ Message reaches user!
```

---

## Class Diagram

```
┌──────────────────────────────────────────────┐
│         ConnectionManager (Singleton)        │
├──────────────────────────────────────────────┤
│ CLASS VARIABLES:                             │
│  - _instance: ConnectionManager = None       │
│  - _initialized: bool = False                │
├──────────────────────────────────────────────┤
│ INSTANCE VARIABLES:                          │
│  - active_connections: Dict[str, WebSocket]  │
│  - user_connections: Dict[str, List[str]]    │
├──────────────────────────────────────────────┤
│ KEY METHODS:                                 │
│  + __new__(cls) → instance                   │
│  + __init__()                                │
│  + connect(ws, conn_id, user_info)           │
│  + disconnect(conn_id)                       │
│  + send_to_user(msg, uuid)                   │
│  + broadcast(msg)                            │
│  + broadcast_to_authenticated_users(msg)     │
└──────────────────────────────────────────────┘
           ▲
           │
    ┌──────┴──────┐
    │             │
Service A    Service B    ... Service N
  │              │              │
  └──────────────┴──────────────┘
     All get SAME instance!
```

---

## Method Execution Sequence Diagram

### ConnectionManager Creation Sequence

```
Client Code           Python          __new__          __init__
    │                  │                │                 │
    ├─ Create()        │                │                 │
    │───────────────────┼───────────────→│                 │
    │                  │        Check _instance           │
    │                  │        _instance = None? YES      │
    │                  │        Create new object          │
    │                  │        Save to _instance ───┐     │
    │                  │        Return instance      │     │
    │                  │────────────────────────────→├────→│
    │                  │                 │           │     Check _initialized
    │                  │                 │           │     _initialized = False?
    │                  │                 │           │     Initialize dicts
    │                  │                 │           │     Set _initialized = True
    │                  │                 │           │     Log message
    │←──────────────────────────────────────────────────────┤
    │  Ready to use!   │                │                 │
```

### Subsequent Creation Sequence

```
Client Code           Python          __new__          __init__
    │                  │                │                 │
    ├─ Create()        │                │                 │
    │───────────────────┼───────────────→│                 │
    │                  │        Check _instance           │
    │                  │        _instance = None? NO       │
    │                  │        Return existing ────┐      │
    │                  │────────────────────────────→├────→│
    │                  │                 │           │     Check _initialized
    │                  │                 │           │     _initialized = True?
    │                  │                 │           │     Return (skip init)
    │←──────────────────────────────────────────────────────┤
    │  Same as before! │                │                 │
```

---

## State Comparison

### BEFORE Singleton

```
Service A calls ConnectionManager()
└─ Instance #1: {connections: [A's data]}

Service B calls ConnectionManager()
└─ Instance #2: {connections: []} ← Lost A's data!

Service C calls ConnectionManager()
└─ Instance #3: {connections: []} ← Lost A's and B's data!

Result: ❌ Each service works with incomplete data
```

### AFTER Singleton

```
Service A calls ConnectionManager()
└─ Singleton: {connections: [A's data]}

Service B calls ConnectionManager()
└─ Singleton: {connections: [A's data]} ← Sees A's data! ✅

Service C calls ConnectionManager()
└─ Singleton: {connections: [A's data]} ← Sees A's data! ✅

Result: ✅ All services work with complete, shared data
```

---

## Memory Layout

### Before (Multiple Instances)

```
Heap Memory:

0x1000: ConnectionManager Instance #1
        ├─ active_connections
        ├─ user_connections
        └─ 48 bytes

0x2000: ConnectionManager Instance #2
        ├─ active_connections
        ├─ user_connections
        └─ 48 bytes

0x3000: ConnectionManager Instance #3
        ├─ active_connections
        ├─ user_connections
        └─ 48 bytes

Total: 3 instances × 48 bytes = 144 bytes
       (And they don't share data!)
```

### After (Singleton)

```
Heap Memory:

0x1000: ConnectionManager Instance (The One!)
        ├─ active_connections
        ├─ user_connections
        └─ 48 bytes

Class Variables (Shared):
  _instance → 0x1000
  _initialized → True

Total: 1 instance × 48 bytes = 48 bytes
       (All code references the same object!)
```

---

## Lifecycle Timeline

```
Application Startup
│
├─ Module Import
│  └─ ConnectionManager class defined
│     ├─ _instance = None
│     └─ _initialized = False
│
├─ First Service Instantiates
│  └─ m1 = ConnectionManager()
│     ├─ __new__: Create instance, save to _instance
│     ├─ __init__: Initialize dictionaries, set _initialized = True
│     ├─ Store connection data
│     └─ Log: "singleton initialized"
│
├─ Second Service Instantiates
│  └─ m2 = ConnectionManager()
│     ├─ __new__: Return existing _instance
│     ├─ __init__: _initialized is True, return (skip)
│     └─ Can access connection data from Service 1 ✅
│
├─ Third Service Instantiates
│  └─ m3 = ConnectionManager()
│     ├─ __new__: Return existing _instance
│     ├─ __init__: _initialized is True, return (skip)
│     └─ Can access connection data from Services 1 & 2 ✅
│
└─ Application Running
   └─ All services use same instance
      ├─ WebSocket broadcasting works
      ├─ Connection data is shared
      └─ ✅ System functions correctly!
```

---

## Summary

```
┌─────────────────────────────────────────────────┐
│  SINGLETON PATTERN ENSURES:                     │
├─────────────────────────────────────────────────┤
│ ✅ One instance per application                 │
│ ✅ Shared state across all services             │
│ ✅ No lost connection data                       │
│ ✅ Reliable message broadcasting                │
│ ✅ Efficient memory usage                       │
│ ✅ Thread-safe (Python's GIL)                   │
│ ✅ Transparent to existing code                 │
│ ✅ Easy to debug (single state)                 │
│ ✅ Production-ready                             │
└─────────────────────────────────────────────────┘
```

---

The singleton pattern transforms ConnectionManager from a problematic multi-instance system into a reliable single-instance system that works seamlessly across the entire application! 🚀

