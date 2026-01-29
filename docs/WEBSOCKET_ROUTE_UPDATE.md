# WebSocket Route Configuration - Updated ✅

## Changes Completed

WebSocket endpoint has been updated to use the simpler route: `ws://<domain>/ws/user/<encoded_uuid>`

### Backend Changes

#### 1. **app/main.py** ✅
- Added import for WebSocket router
- Registered WebSocket router without `/api/v1` prefix
- WebSocket routes now direct at root level

```python
from app.websocket.routes import router as websocket_router
...
app.include_router(websocket_router)  # WebSocket routes without prefix
```

#### 2. **app/routes/routes.py** ✅
- Removed WebSocket router import
- Removed WebSocket router from include_router
- WebSocket routes no longer nested in /api/v1 hierarchy

### Frontend Configuration

#### **src/hooks/use-websocket.ts** ✅ (Already Correct)
- Route already configured at line 162:
```typescript
wsUrl = `${wsProtocol}://${wsHost}/ws/user/${userUUID}?token=${encodeURIComponent(token)}`
```

## WebSocket Endpoint

### Complete Endpoint Path

**Old (Before):**
```
ws://localhost:8000/api/v1/ws/user/{encoded_user_uuid}?token={jwt_token}
```

**New (After):** ✅
```
ws://localhost:8000/ws/user/{encoded_user_uuid}?token={jwt_token}
```

Or with domain:
```
ws://<your-domain>/ws/user/{encoded_user_uuid}?token={jwt_token}
```

### Route Hierarchy

```
app/main.py
├─ app.include_router(router, prefix="/api/v1")
│  └─ app/routes/routes.py (all other endpoints)
│
└─ app.include_router(websocket_router)  ← NEW (no prefix)
   └─ app/websocket/routes.py
      ├─ /ws/general (general broadcast channel)
      ├─ /ws/user/{user_encoded_uuid} ← USER CHANNEL
      ├─ /ws/stats (connection statistics)
      └─ /ws/broadcast (system broadcast)
```

## Available WebSocket Endpoints

All WebSocket routes are now at root level (no `/api/v1` prefix):

1. **User Personal Channel** ✅
   ```
   /ws/user/{user_encoded_uuid}?token={jwt_token}
   ```
   - For receiving personal message events
   - Requires valid JWT token
   - User UUID must match authenticated user

2. **General Broadcast Channel**
   ```
   /ws/general?token={jwt_token}
   ```
   - For general broadcast messages to all users
   - Requires valid JWT token

3. **Connection Stats** (HTTP GET, not WebSocket)
   ```
   /ws/stats
   ```
   - Returns current WebSocket connection statistics

4. **System Broadcast** (HTTP POST, not WebSocket)
   ```
   /ws/broadcast
   ```
   - Broadcast message to all connected users

## Backend Route File Structure

- **Active Routes**: `app/websocket/routes.py` ✅
  - Contains all WebSocket endpoints
  - Registered in main.py without prefix

- **Inactive Routes**: `app/routes/websocket_routes.py` ❌
  - Legacy file - not imported or used
  - Can be deleted or kept for reference

## Frontend Integration

### WebSocketInitializer.tsx

Token source updated (already done):
```typescript
import { tokenManager } from '@/lib/token-manager'

const token = typeof window !== 'undefined' ? tokenManager.getAccessToken() || undefined : undefined
```

WebSocket URL construction (already correct):
```typescript
const wsProtocol = window.location.protocol === 'https:' ? 'wss' : 'ws'
const wsHost = window.location.host
const wsUrl = `${wsProtocol}://${wsHost}/ws/user/${userUUID}?token=${encodeURIComponent(token)}`
```

## Testing

### Test the New Endpoint

```bash
# Replace with your actual values
curl 'ws://localhost:8000/ws/user/fb00ce6f-4ba5-5e64-dce9-4faf7e514515?token=YOUR_JWT_TOKEN' \
  -H 'Upgrade: websocket' \
  -H 'Connection: Upgrade' \
  -H 'Sec-WebSocket-Key: zp24oUe3dfbSUjW8LW6lMw==' \
  -H 'Sec-WebSocket-Version: 13'
```

### Verify Backend Startup

Check logs for:
```
User X connected to personal WebSocket channel: {connection_id}
```

### Test Connection Stats

```bash
curl http://localhost:8000/ws/stats
```

Should return:
```json
{
  "success": true,
  "data": {
    "total_connections": 1,
    "authenticated_users": 1,
    "user_connections": {...}
  }
}
```

## Configuration Summary

| Aspect | Value |
|--------|-------|
| **Protocol** | WebSocket (ws/wss) |
| **Host** | Backend server |
| **Base Path** | `/ws` |
| **User Channel** | `/ws/user/{encoded_uuid}` |
| **Query Parameter** | `token={jwt_token}` |
| **Full URL** | `ws://localhost:8000/ws/user/{encoded_uuid}?token={jwt_token}` |
| **Prefix** | None (root level) |
| **API Prefix** | N/A (separate from /api/v1) |

## Routing Comparison

### Before This Update
- REST API: `/api/v1/...` (e.g., `/api/v1/messages`)
- WebSocket: `/api/v1/ws/user/...` (same prefix)
- Problem: Mixed REST and WebSocket under same prefix

### After This Update ✅
- REST API: `/api/v1/...` (e.g., `/api/v1/messages`)
- WebSocket: `/ws/user/...` (root level)
- Benefit: Clean separation, simpler URL, faster routing

## Files Modified

✅ **Backend**
- `app/main.py` - Added direct WebSocket router registration
- `app/routes/routes.py` - Removed WebSocket from nested routers

✅ **Frontend**
- `src/components/providers/WebSocketInitializer.tsx` - Already using token manager
- `src/hooks/use-websocket.ts` - Already using correct URL path

## Status

✅ **COMPLETE** - WebSocket endpoint successfully configured at `ws://<domain>/ws/user/<encoded_uuid>`

All components are ready for WebSocket connections with the simplified route structure.

