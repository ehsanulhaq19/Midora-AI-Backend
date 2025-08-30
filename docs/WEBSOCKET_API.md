# WebSocket API Documentation

## Overview

The WebSocket API provides real-time communication capabilities for the Midora.ai application. It supports authenticated connections, broadcasting, and personal messaging between users.

## Base URL

```
WebSocket: ws://localhost:8000/api/v1/ws
REST API: http://localhost:8000/api/v1/ws
```

## Authentication

All WebSocket connections require authentication using JWT tokens. The token should be passed as a query parameter in the WebSocket URL.

**Format:**
```
ws://localhost:8000/api/v1/ws/general?token=YOUR_JWT_TOKEN
```

## WebSocket Endpoints

### 1. General WebSocket Connection

Establishes a WebSocket connection for real-time communication.

**Endpoint:** `ws://localhost:8000/api/v1/ws/general`

**Method:** WebSocket

**Authentication:** Required (JWT token as query parameter)

**Query Parameters:**
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| token | string | Yes | JWT access token for authentication |

#### Connection Flow

1. **Connect with Token**
   ```javascript
   const token = 'your_jwt_token';
   const ws = new WebSocket(`ws://localhost:8000/api/v1/ws/general?token=${token}`);
   ```

2. **Receive Welcome Message**
   ```json
   {
     "type": "connection_established",
     "message": "Successfully connected to general WebSocket",
     "connection_id": "uuid-connection-id",
     "user_info": {
       "user_id": "encoded_user_id",
       "email": "user@example.com",
       "roles": ["user"]
     }
   }
   ```

3. **Receive Connection Stats**
   ```json
   {
     "type": "connection_stats",
     "total_connections": 5,
     "authenticated_users": 3
   }
   ```

#### Sending Messages

**Message Format:**
```json
{
  "message": "Your message content",
  "timestamp": 1234567890
}
```

**Example:**
```javascript
const messageData = {
  message: "Hello everyone!",
  timestamp: Date.now()
};
ws.send(JSON.stringify(messageData));
```

#### Receiving Messages

**Message Types:**

1. **Broadcast Messages** (from other users)
   ```json
   {
     "type": "broadcast",
     "message": "Hello everyone!",
     "sender": {
       "user_id": "encoded_user_id",
       "email": "sender@example.com"
     },
     "timestamp": 1234567890
   }
   ```

2. **System Broadcast Messages** (from system)
   ```json
   {
     "type": "system_broadcast",
     "message": "System announcement",
     "timestamp": 1234567890
   }
   ```

3. **Message Confirmation**
   ```json
   {
     "type": "message_sent",
     "message": "Message broadcasted successfully",
     "recipients_count": 3
   }
   ```

4. **Error Messages**
   ```json
   {
     "type": "error",
     "message": "Invalid message format. Expected JSON with 'message' field.",
     "error_code": "INVALID_MESSAGE_FORMAT"
   }
   ```

#### Error Handling

**Connection Errors:**
- **4001**: Authentication failed
- **4002**: Invalid token
- **4003**: User not found

**Message Errors:**
- **INVALID_MESSAGE_FORMAT**: Message format is invalid
- **INVALID_JSON**: JSON parsing failed
- **MESSAGE_TOO_LONG**: Message exceeds length limit

## REST API Endpoints

### 1. Get WebSocket Statistics

Returns current WebSocket connection statistics.

**Endpoint:** `GET /api/v1/ws/stats`

**Authentication:** Not required

**Response:**
```json
{
  "success": true,
  "data": {
    "total_connections": 5,
    "authenticated_users": 3,
    "user_connections": {
      "user1": 2,
      "user2": 1,
      "user3": 1
    }
  }
}
```

**Response Fields:**
| Field | Type | Description |
|-------|------|-------------|
| total_connections | integer | Total number of active WebSocket connections |
| authenticated_users | integer | Number of authenticated users with active connections |
| user_connections | object | Map of user IDs to their connection counts |

### 2. Broadcast Message

Broadcasts a message to all authenticated WebSocket users.

**Endpoint:** `POST /api/v1/ws/broadcast`

**Authentication:** Required (JWT token in Authorization header)

**Headers:**
```
Authorization: Bearer YOUR_JWT_TOKEN
Content-Type: application/json
```

**Request Body:**
```json
{
  "message": "System announcement",
  "timestamp": 1234567890
}
```

**Request Fields:**
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| message | string | Yes | Message content to broadcast |
| timestamp | integer | No | Unix timestamp (optional) |

**Success Response (200):**
```json
{
  "success": true,
  "data": {
    "message": "Message broadcasted successfully",
    "recipients_count": 3,
    "broadcast_message": {
      "type": "system_broadcast",
      "message": "System announcement",
      "timestamp": 1234567890
    }
  }
}
```

**Error Response (400):**
```json
{
  "success": false,
  "error": {
    "type": "INVALID_INPUT",
    "message": "Message data must contain a 'message' field",
    "status_code": 400,
    "error_id": "WS_BROADCAST_001"
  }
}
```

**Error Response (500):**
```json
{
  "success": false,
  "error": {
    "type": "WEBSOCKET_CONNECTION_FAILED",
    "message": "Failed to broadcast message",
    "status_code": 500,
    "error_id": "WS_BROADCAST_002"
  }
}
```

## Client Examples

### JavaScript Client

```javascript
class WebSocketClient {
    constructor(token) {
        this.token = token;
        this.ws = null;
        this.isConnected = false;
    }

    connect() {
        const url = `ws://localhost:8000/api/v1/ws/general?token=${this.token}`;
        this.ws = new WebSocket(url);

        this.ws.onopen = () => {
            console.log('Connected to WebSocket');
            this.isConnected = true;
        };

        this.ws.onmessage = (event) => {
            const data = JSON.parse(event.data);
            this.handleMessage(data);
        };

        this.ws.onclose = () => {
            console.log('Disconnected from WebSocket');
            this.isConnected = false;
        };

        this.ws.onerror = (error) => {
            console.error('WebSocket error:', error);
        };
    }

    handleMessage(data) {
        switch(data.type) {
            case 'connection_established':
                console.log('Connection established:', data.connection_id);
                break;
            case 'connection_stats':
                console.log('Stats:', data.total_connections, 'connections');
                break;
            case 'broadcast':
                console.log('Broadcast from', data.sender.email, ':', data.message);
                break;
            case 'system_broadcast':
                console.log('System announcement:', data.message);
                break;
            case 'message_sent':
                console.log('Message sent to', data.recipients_count, 'recipients');
                break;
            case 'error':
                console.error('Error:', data.message);
                break;
            default:
                console.log('Unknown message type:', data);
        }
    }

    sendMessage(message) {
        if (!this.isConnected) {
            console.error('Not connected to WebSocket');
            return;
        }

        const messageData = {
            message: message,
            timestamp: Date.now()
        };

        this.ws.send(JSON.stringify(messageData));
    }

    disconnect() {
        if (this.ws) {
            this.ws.close();
        }
    }
}

// Usage
const client = new WebSocketClient('your_jwt_token');
client.connect();

// Send a message
client.sendMessage('Hello everyone!');

// Disconnect
client.disconnect();
```

### Python Client

```python
import asyncio
import websockets
import json
import time

class WebSocketClient:
    def __init__(self, token):
        self.token = token
        self.websocket = None
        self.is_connected = False

    async def connect(self):
        uri = f"ws://localhost:8000/api/v1/ws/general?token={self.token}"
        self.websocket = await websockets.connect(uri)
        self.is_connected = True
        print("Connected to WebSocket")

    async def handle_message(self, data):
        message_type = data.get("type", "unknown")
        
        if message_type == "connection_established":
            print(f"Connection established: {data.get('connection_id')}")
        elif message_type == "connection_stats":
            print(f"Stats: {data.get('total_connections')} connections")
        elif message_type == "broadcast":
            sender = data.get("sender", {})
            print(f"Broadcast from {sender.get('email')}: {data.get('message')}")
        elif message_type == "system_broadcast":
            print(f"System announcement: {data.get('message')}")
        elif message_type == "message_sent":
            print(f"Message sent to {data.get('recipients_count')} recipients")
        elif message_type == "error":
            print(f"Error: {data.get('message')}")
        else:
            print(f"Unknown message type: {data}")

    async def send_message(self, message):
        if not self.is_connected:
            print("Not connected to WebSocket")
            return

        message_data = {
            "message": message,
            "timestamp": int(time.time())
        }

        await self.websocket.send(json.dumps(message_data))

    async def listen(self):
        async for message in self.websocket:
            data = json.loads(message)
            await self.handle_message(data)

    async def disconnect(self):
        if self.websocket:
            await self.websocket.close()
            self.is_connected = False
            print("Disconnected from WebSocket")

async def main():
    client = WebSocketClient("your_jwt_token")
    await client.connect()
    
    # Send a message
    await client.send_message("Hello from Python!")
    
    # Listen for messages
    await client.listen()

# Run the client
asyncio.run(main())
```

### cURL Examples

**Get WebSocket Statistics:**
```bash
curl -X GET "http://localhost:8000/api/v1/ws/stats"
```

**Broadcast Message:**
```bash
curl -X POST "http://localhost:8000/api/v1/ws/broadcast" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "System announcement",
    "timestamp": 1234567890
  }'
```

## Error Codes

### WebSocket Error Codes
| Code | Description |
|------|-------------|
| 4001 | Authentication failed |
| 4002 | Invalid token |
| 4003 | User not found |
| 4004 | Connection limit exceeded |
| 4005 | Message too long |

### API Error Types
| Error Type | Description | HTTP Status |
|------------|-------------|-------------|
| WEBSOCKET_CONNECTION_FAILED | WebSocket connection failed | 500 |
| WEBSOCKET_AUTHENTICATION_FAILED | WebSocket authentication failed | 401 |
| WEBSOCKET_MESSAGE_FAILED | WebSocket message failed | 500 |
| WEBSOCKET_BROADCAST_FAILED | WebSocket broadcast failed | 500 |
| WEBSOCKET_INVALID_TOKEN | Invalid WebSocket token | 401 |
| WEBSOCKET_USER_NOT_FOUND | WebSocket user not found | 404 |
| INVALID_INPUT | Invalid input data | 400 |

## Rate Limiting

Currently, there are no rate limits implemented for WebSocket connections or message sending. However, it's recommended to:

- Limit message frequency to reasonable rates
- Implement client-side rate limiting
- Monitor connection usage

## Best Practices

### Connection Management
1. **Reconnection Logic**: Implement automatic reconnection with exponential backoff
2. **Connection Monitoring**: Monitor connection health and reconnect if needed
3. **Graceful Disconnection**: Always close connections properly

### Message Handling
1. **Message Validation**: Validate all incoming messages
2. **Error Handling**: Handle all error types gracefully
3. **Message Queuing**: Queue messages if connection is not available

### Security
1. **Token Management**: Store tokens securely and refresh when needed
2. **Input Validation**: Validate all user inputs
3. **Rate Limiting**: Implement appropriate rate limiting

### Performance
1. **Connection Pooling**: Reuse connections when possible
2. **Message Batching**: Batch messages when appropriate
3. **Memory Management**: Clean up resources properly

## Testing

### Manual Testing
Use the provided test client (`test_websocket.py`) to test WebSocket functionality:

```bash
python test_websocket.py
```

### Automated Testing
Run the test suite:

```bash
# Unit tests
pytest test/unit/test_websocket_manager.py

# Feature tests
pytest test/feature/test_websocket_api.py
```

## Support

For issues or questions regarding the WebSocket API:

1. Check the error messages and codes
2. Review the connection logs
3. Verify authentication tokens
4. Test with the provided test client
5. Check the implementation documentation
