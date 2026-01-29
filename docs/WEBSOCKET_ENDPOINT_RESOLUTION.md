# WebSocket Endpoint Resolution

## Problem

Error: "WebSocket is closed before the connection is established."

The curl command was trying to connect to: `ws://localhost:3000/ws/user/...`

## Root Cause

Multiple issues:

1. **Wrong Port**: Connecting to `localhost:3000` (frontend) instead of backend port
2. **Wrong Path**: The WebSocket route is registered with `/api/v1` prefix
3. **Duplicate Route Files**: Two WebSocket route files exist, but only one is registered

## Solution

### Correct WebSocket Endpoint

```
ws://localhost:8000/api/v1/ws/user/{encoded_user_uuid}?token={jwt_token}
```

### Route Registration Flow

```
Backend (main.py)
  ├─ app.include_router(router, prefix="/api/v1")
  │
  └─ routes.py (router)
     ├─ ... other routers ...
     └─ websocket_router (imported from app/websocket/routes.py)
        ├─ /ws/general (general broadcast channel)
        ├─ /ws/user/{user_encoded_uuid} ← YOUR ENDPOINT
        ├─ /ws/stats (get connection stats)
        └─ /ws/broadcast (broadcast message)
```

**Full path with prefix**: `/api/v1/ws/user/{user_encoded_uuid}`

### File Structure

#### ✅ **Active (Registered)**
- **File**: `app/websocket/routes.py`
- **Location**: Line 223
- **Route**: `/ws/user/{user_encoded_uuid}`
- **Status**: REGISTERED in routes.py line 32

#### ❌ **Inactive (NOT Registered)**
- **File**: `app/routes/websocket_routes.py`
- **Route**: `/ws/user/{encoded_user_uuid}` (different parameter name)
- **Status**: NOT imported anywhere - not used

## Correct Curl Command

```bash
curl 'ws://localhost:8000/api/v1/ws/user/fb00ce6f-4ba5-5e64-dce9-4faf7e514515?token=YOUR_JWT_TOKEN' \
  -H 'Upgrade: websocket' \
  -H 'Connection: Upgrade' \
  -H 'Sec-WebSocket-Key: zp24oUe3dfbSUjW8LW6lMw==' \
  -H 'Sec-WebSocket-Version: 13'
```

## WebSocket Endpoint Details

**Endpoint**: `ws://localhost:8000/api/v1/ws/user/{user_encoded_uuid}`

**Method**: WebSocket upgrade

**Parameters**:
- `user_encoded_uuid` (path): Encoded user UUID
- `token` (query): JWT access token

**Authentication**:
- ✅ JWT token validation
- ✅ User UUID verification (must match authenticated user)

**Response on Connect**:
```json
{
  "type": "user_channel_connected",
  "message": "Successfully connected to user channel for {email}",
  "connection_id": "{uuid}",
  "user_info": {
    "user_id": "{user_id}",
    "email": "{user_email}"
  }
}
```

## Connection Flow

1. **Client** initiates WebSocket connection to: `/api/v1/ws/user/{encoded_uuid}?token={jwt}`
2. **Backend** receives connection
3. **WebSocketAuthenticator** validates JWT token
4. **UUID Verification** ensures user matches the UUID in path
5. **ConnectionManager** registers the connection
6. **Welcome Message** sent to client
7. **Keep Alive** loop waits for ping/pong or client messages

## Frontend Integration

In `WebSocketInitializer.tsx`:

```typescript
const wsProtocol = window.location.protocol === 'https:' ? 'wss' : 'ws'
const wsHost = window.location.host
const wsUrl = `${wsProtocol}://${wsHost}/api/v1/ws/user/${userUUID}?token=${encodeURIComponent(token)}`
```

**Note**: If frontend is on different domain than backend, update `window.location.host` to backend URL.

## Testing

### 1. Verify Route is Registered
```bash
curl -X GET http://localhost:8000/api/v1/ws/stats
```

Should return WebSocket statistics.

### 2. Test WebSocket Connection
```bash
# Replace with your actual values
ws://localhost:8000/api/v1/ws/user/YOUR_ENCODED_UUID?token=YOUR_JWT_TOKEN
```

### 3. Check Logs
```bash
tail -f backend.log | grep -i websocket
```

Should show:
- "User X connected to personal WebSocket channel"
- "Successfully connected to user channel"

## Backend File Locations

- **Registered Route**: `app/websocket/routes.py` line 223
- **Connection Manager**: `app/core/websocket_manager.py`
- **Message Service**: `app/services/websocket_message_service.py`
- **Route Registration**: `app/routes/routes.py` line 32 and 83

## Summary

| Item | Value |
|------|-------|
| Correct Full Path | `/api/v1/ws/user/{encoded_user_uuid}` |
| Backend Port | 8000 (default) |
| Frontend Port | 3000 (separate) |
| Authentication | JWT token in query param |
| File Active | `app/websocket/routes.py` |
| File Inactive | `app/routes/websocket_routes.py` |
| Status | ✅ WORKING (correct endpoint) |

---

**Status**: WebSocket endpoint is properly configured and registered. Use the correct path with `/api/v1` prefix and backend port.

