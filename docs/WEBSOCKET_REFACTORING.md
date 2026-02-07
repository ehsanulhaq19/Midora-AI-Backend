# WebSocket Refactoring - Use Encoded UUIDs

## Summary

Updated WebSocket implementation to use encoded UUIDs for secure user identification instead of raw user IDs.

## Changes Made

### 1. **app/core/websocket_manager.py**
**Updated**: WebSocket connection management to use encoded UUIDs

**Changes**:
- `user_connections` now stores `user_encoded_uuid -> [connection_ids]` instead of `user_id -> [connection_ids]`
- `connect()` method: Now extracts and uses `encoded_uuid` from user_info
- `disconnect()` method: Updated logging to show `user_encoded_uuid`
- `send_to_user()` method signature: Changed from `user_id: str` to `user_encoded_uuid: str`
- `broadcast_to_authenticated_users()`: Updated to iterate over encoded UUIDs
- `get_user_connections()`: Changed parameter to `user_encoded_uuid: str`
- Updated docstrings to reflect encoded UUID usage

**Impact**: All WebSocket messages are now routed using encoded UUIDs for security

---

### 2. **app/services/conversation_message_websocket_service.py**
**Updated**: Broadcasting service to send messages to users by encoded UUID

**Changes**:
- Added `UserRepository` import for user lookups
- `__init__()`: Now initializes `user_repository`
- Replaced `get_conversation_user_ids()` with `get_conversation_user_encoded_uuids()`
  - New method fetches user objects and returns their encoded UUIDs
- `broadcast_message_created()`: 
  - Gets encoded UUIDs for all participants
  - Sends to participants using their encoded UUIDs
- `broadcast_message_updated()`: Same updates as above
- `broadcast_message_deleted()`: Same updates as above
- All methods now send to `connection_manager.send_to_user()` with encoded UUID

**Impact**: Message broadcasts now use secure encoded UUIDs for routing

---

### 3. **app/services/websocket_message_service.py**
**Updated**: Queued event service to use encoded UUIDs

**Changes**:
- `send_queued_events_to_user()` method signature: 
  - Added parameter: `user_encoded_uuid: str`
  - Sends to `connection_manager.send_to_user()` using encoded UUID
- Updated logging to show encoded UUID

**Impact**: Queued events sent using encoded UUID

---

### 4. **app/routes/v1/ai_content.py**
**Cleaned Up**: Removed duplicate WebSocket messaging code

**Changes**:
- Removed import: `from app.services.websocket_message_service import WebSocketMessageService`
- Removed duplicate WebSocket message queueing in `generate_content_stream()` (lines ~342-354)
  - This was redundant code that tried to queue messages via WebSocketMessageService
  - Now messages are broadcast automatically by `message_service.create_message()`

**Impact**: 
- Simplified API code by removing redundant WebSocket operations
- All messaging now goes through unified `ConversationMessageWebSocketService`
- No duplicate broadcast attempts

---

## WebSocket Message Flow

```
1. User sends query via /generate-stream
   ↓
2. Message Service creates message
   ↓
3. Message Service broadcasts using ConversationMessageWebSocketService
   ↓
4. ConversationMessageWebSocketService:
   - Gets all conversation participants
   - Fetches their user objects
   - Gets encoded UUIDs
   - Sends WebSocket messages using encoded UUIDs
   ↓
5. Connection Manager routes to WebSocket clients by encoded UUID
   ↓
6. Frontend receives real-time update
```

---

## Security Benefits

✅ Uses encoded UUIDs instead of raw user IDs
✅ WebSocket routing is now secure and non-guessable
✅ Consistent with frontend WebSocket connection method (`/ws/user/{userUUID}`)
✅ Prevents user ID enumeration attacks

---

## Code Quality Improvements

✅ Removed duplicate WebSocket code in API routes
✅ Simplified message routing logic
✅ Single source of truth for broadcasting (ConversationMessageWebSocketService)
✅ No linting errors
✅ Properly scoped imports

---

## Files Modified

```
✅ app/core/websocket_manager.py (updated docstrings and methods)
✅ app/services/conversation_message_websocket_service.py (use encoded UUIDs)
✅ app/services/websocket_message_service.py (updated signature)
✅ app/routes/v1/ai_content.py (removed duplicate code)
```

---

## Testing Checklist

- [ ] User connects to WebSocket using encoded UUID
- [ ] Message created broadcasts to conversation users using their encoded UUIDs
- [ ] Multiple users in same conversation receive real-time updates
- [ ] User that sends message sees update (not duplicated)
- [ ] WebSocket disconnection handled correctly
- [ ] No errors in server logs

