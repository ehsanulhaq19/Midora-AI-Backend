# WebSocket Message Delivery System

## Overview

The WebSocket Message Delivery System provides real-time message updates to users through persistent WebSocket connections. When a message is created in a conversation (either a user query or AI response), the system queues an event that is delivered to the user's individual WebSocket channel after 5 seconds.

This asynchronous delivery approach ensures:
- Message data is successfully saved to the database before delivery
- Reliable message delivery with retry capabilities
- Scalable architecture that doesn't require permanent user connections
- Real-time notifications when users are connected

## Architecture

### Components

#### 1. WebSocketMessageEvent Model (`app/models/websocket_message_event.py`)

Stores queued message events in the database with the following structure:

```python
class WebSocketMessageEvent(BaseModel):
    event_type: MessageEventType  # "message_generate" or "message_regenerate"
    user_id: Integer             # User who should receive this event
    message_data: JSON           # Complete message details (uuid, content, etc.)
    response_message: JSON       # Optional response context (conversation uuid, etc.)
    status: String               # "pending", "sent", or "failed"
    scheduled_at: DateTime       # When the event is scheduled to be sent
    sent_at: DateTime            # When the event was actually sent
    error_message: String        # Error details if delivery failed
```

**Key Design Decisions:**
- No foreign key relationships to Message, Conversation, or User models
- All required data is stored in `message_data` JSON field
- Independent from other entities - can be archived/deleted without affecting messages
- Scheduled delivery (default 5 seconds delay) ensures database consistency

#### 2. WebSocketMessageEventRepository (`app/repositories/websocket_message_event_repository.py`)

Handles database operations for WebSocket events:

- `create_event()` - Create a new pending event
- `get_pending_events_by_user()` - Retrieve events ready for delivery
- `mark_event_sent()` - Update status after successful delivery
- `mark_event_failed()` - Update status with error details
- `cleanup_old_events()` - Remove processed events older than 7 days

#### 3. WebSocketMessageService (`app/services/websocket_message_service.py`)

Business logic for WebSocket message delivery:

- `queue_message_event()` - Queue a new message event for a user
- `send_queued_events_to_user()` - Send all pending events to a user
- `prepare_message_data()` - Format message data for transmission
- `prepare_conversation_data()` - Format conversation context for transmission

#### 4. ConnectionManager (`app/core/websocket_manager.py`)

Manages WebSocket connections:

- `connect()` - Establish authenticated connection
- `disconnect()` - Close connection and cleanup
- `send_personal_message()` - Send to specific connection
- `send_to_user()` - Send to all connections of a user
- `broadcast()` - Send to all connected users

#### 5. WebSocket Routes (`app/routes/websocket_routes.py`)

Provides the WebSocket endpoint for user connections.

### Event Flow

```
1. User Initiates Query
   │
   ├─> Message created and saved to database
   │
   ├─> WebSocket event queued with 5-second delay
   │
   ├─> Response message created and saved
   │
   └─> Second WebSocket event queued

2. Cron Job (Every 10 seconds)
   │
   ├─> Retrieves pending events scheduled for delivery
   │
   ├─> Gets all users with pending events
   │
   ├─> For each user with active WebSocket connection
   │   ├─> Sends all pending events
   │   └─> Marks events as sent
   │
   └─> Cleans up old processed events

3. User's WebSocket Client
   │
   ├─> Receives message event data
   │
   ├─> Updates UI with new message
   │
   └─> Can request pending events on demand via "get_pending" message
```

## Data Flow

### Message Data Structure

When a message is queued, it includes:

```json
{
  "uuid": "encoded_message_uuid",
  "content": "message content",
  "created_at": "2024-01-28T10:30:00Z",
  "updated_at": "2024-01-28T10:30:00Z",
  "sender_id": 123,
  "model_name": "GPT-4",
  "message_type": "ai_response"
}
```

### Response Message Structure

Optional response context for the client:

```json
{
  "conversation_uuid": "encoded_conversation_uuid",
  "conversation_original_uuid": "original_uuid"
}
```

## WebSocket Endpoint

### Connection

**URL:** `ws://localhost:8000/ws/user/{encoded_user_uuid}?token={jwt_token}`

**Authentication:**
- Requires valid JWT token in query parameter
- Token is authenticated against the user's account
- Connection UUID must match the authenticated user

**Example JavaScript:**

```javascript
const token = localStorage.getItem('auth_token');
const userUUID = localStorage.getItem('encoded_user_uuid');
const ws = new WebSocket(`ws://localhost:8000/ws/user/${userUUID}?token=${token}`);
```

### Message Types

#### Server → Client

**Connection Established:**
```json
{
  "type": "connection_established",
  "message": "Connected to message stream"
}
```

**Message Event:**
```json
{
  "type": "message_generate",
  "message": {
    "uuid": "...",
    "content": "...",
    ...
  },
  "response_message": {
    "conversation_uuid": "..."
  }
}
```

**Pong Response:**
```json
{
  "type": "pong",
  "timestamp": 1234567890
}
```

**Pending Check Complete:**
```json
{
  "type": "pending_check_complete",
  "data": {
    "total_events": 5,
    "sent_events": 5
  }
}
```

#### Client → Server

**Ping (Keep-alive):**
```json
{
  "type": "ping",
  "timestamp": 1234567890
}
```

**Get Pending Events:**
```json
{
  "type": "get_pending"
}
```

## Integration Points

### 1. AI Content Generation (`app/routes/v1/ai_content.py`)

When messages are created via `/generate-stream` or `/regenerate-stream`:

```python
# Message is saved to database
# → WebSocket event automatically queued in _save_and_complete_stream()

ws_service.queue_message_event(
    event_type="message_generate",
    user_id=user_id,
    message_data=WebSocketMessageService.prepare_message_data(message),
    response_message={"conversation_uuid": conversation_uuid}
)
```

### 2. Cron Job (`app/commands/cron/websocket_message_sender.py`)

Runs every 10 seconds to deliver pending events:

```bash
# Via APScheduler - executes continuously
websocket_message_sender_command()
```

### 3. Frontend Integration

See `Frontend WebSocket Integration` section below.

## Event Lifecycle

### State Transitions

```
pending (scheduled for delivery)
   ↓
[5 seconds delay]
   ↓
pending (ready for delivery)
   ↓
[Cron job runs]
   ↓
sent or failed (marked based on delivery result)
   ↓
[7 days pass]
   ↓
deleted (cleaned up by cron job)
```

### Status Details

- **pending**: Event is waiting to be sent (may be scheduled or ready)
- **sent**: Event was successfully delivered to user's WebSocket
- **failed**: Event delivery failed with error (stored in error_message)

## Database Schema

### websocket_message_events Table

```sql
CREATE TABLE websocket_message_events (
    id INTEGER PRIMARY KEY,
    uuid VARCHAR(36) UNIQUE NOT NULL,
    event_type ENUM('message_generate', 'message_regenerate') NOT NULL,
    user_id INTEGER NOT NULL,
    message_data JSON NOT NULL,
    response_message JSON,
    status VARCHAR(50) DEFAULT 'pending' NOT NULL,
    scheduled_at DATETIME NOT NULL,
    sent_at DATETIME,
    error_message VARCHAR(500),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_user_status_scheduled (user_id, status, scheduled_at),
    INDEX idx_status_scheduled (status, scheduled_at)
);
```

## Configuration

### Timing Parameters

Edit these in `app/repositories/websocket_message_event_repository.py`:

```python
# Delay before event delivery
scheduled_at = datetime.utcnow() + timedelta(seconds=5)

# Event cleanup retention
cleanup_old_events(days=7)
```

### Cron Schedule

Edit in APScheduler configuration to change delivery frequency:

```python
# Default: Every 10 seconds
scheduler.add_job(
    websocket_message_sender_command,
    'interval',
    seconds=10
)
```

## Error Handling

### Delivery Failures

If an event fails to send (user not connected, network error, etc.):

1. Event is marked as failed with error message
2. Error is logged for debugging
3. Event remains in database for 7 days
4. Next cron cycle retries (if status reset)

### Network Failures

- User disconnects: Events stay queued for next connection
- Connection drops: Automatic cleanup happens on reconnect
- Timeout: Events marked as failed after timeout period

### Database Errors

- Checked and logged in try-except blocks
- Rolls back transactions on failure
- Returns error responses with details

## Testing

### Unit Tests

Located in `tests/unit/`:

```python
# Test event creation
test_queue_message_event_success()
test_queue_message_event_invalid_type()

# Test event retrieval
test_get_pending_events_by_user()
test_get_pending_events_empty()

# Test event status updates
test_mark_event_sent()
test_mark_event_failed()

# Test cleanup
test_cleanup_old_events()
```

### Integration Tests

Located in `tests/integration/`:

```python
# Test WebSocket connection
test_websocket_connection_authenticated()
test_websocket_connection_invalid_token()

# Test event delivery
test_websocket_event_delivery()
test_websocket_message_queueing_on_message_creation()

# Test cron execution
test_cron_sends_pending_events()
```

## Frontend Integration

### Setup Phase

1. User authenticates and receives JWT token
2. User UUID is stored (encoded format)
3. On app load, create WebSocket connection if user is logged in

### Connection Phase

```javascript
const userUUID = localStorage.getItem('encoded_user_uuid');
const token = localStorage.getItem('auth_token');
const ws = new WebSocket(
  `ws://localhost:8000/ws/user/${userUUID}?token=${token}`
);

ws.onopen = () => console.log('Connected to message stream');
ws.onmessage = (event) => handleMessage(JSON.parse(event.data));
ws.onerror = (error) => console.error('WebSocket error:', error);
ws.onclose = () => console.log('Disconnected from message stream');
```

### Message Handling

```javascript
function handleMessage(data) {
  switch (data.type) {
    case 'connection_established':
      console.log('Ready to receive messages');
      break;
      
    case 'message_generate':
    case 'message_regenerate':
      // Update UI with new message
      updateConversation(data.message);
      break;
      
    case 'error':
      console.error('Received error:', data.message);
      break;
  }
}
```

### Reconnection Strategy

```javascript
let ws;
const maxRetries = 5;
let retryCount = 0;

function connectWebSocket() {
  const userUUID = localStorage.getItem('encoded_user_uuid');
  const token = localStorage.getItem('auth_token');
  
  if (!userUUID || !token) return;
  
  ws = new WebSocket(
    `ws://localhost:8000/ws/user/${userUUID}?token=${token}`
  );
  
  ws.onopen = () => {
    retryCount = 0;
    // Request any pending events
    ws.send(JSON.stringify({ type: 'get_pending' }));
  };
  
  ws.onclose = () => {
    if (retryCount < maxRetries) {
      retryCount++;
      setTimeout(connectWebSocket, 1000 * retryCount);
    }
  };
}
```

## Monitoring & Debugging

### Logging

Key log messages to monitor:

```
# Successful queueing
"Queued message_generate event for user 123, message abc123"

# Successful delivery
"User 123: Sent 5/5 events"

# Issues
"User 123 is not connected to WebSocket"
"Error sending event 456: ..."
"Failed to queue WebSocket event: ..."
```

### Database Queries

Monitor pending events:

```sql
-- Check pending events
SELECT * FROM websocket_message_events 
WHERE status = 'pending' 
ORDER BY scheduled_at;

-- Check failed events
SELECT * FROM websocket_message_events 
WHERE status = 'failed' 
ORDER BY created_at DESC 
LIMIT 10;

-- Check event distribution by user
SELECT user_id, COUNT(*) as count, status 
FROM websocket_message_events 
GROUP BY user_id, status;
```

## Performance Considerations

### Database

- Indexes on user_id, status, scheduled_at for efficient queries
- Automatic cleanup of old events (7-day retention)
- Batch processing in cron job to reduce database load

### Memory

- Connection manager uses weak references where possible
- Events are processed and marked as sent immediately
- No in-memory queue needed (database serves as queue)

### Network

- 5-second delay between message creation and delivery
- Batched event delivery in single WebSocket message
- Ping/pong keep-alive to detect stale connections

## Troubleshooting

### Events not being delivered

1. Check WebSocket connection is established
2. Verify JWT token is valid
3. Check event status in database
4. Review cron job logs

### Duplicate events

1. Check if cron job is running multiple times
2. Verify mark_event_sent() is being called
3. Check for database transaction issues

### Memory leaks

1. Monitor connection_manager active_connections
2. Ensure disconnect() is called on connection close
3. Check for unclosed event listeners

### Database filling up

1. Verify cleanup_old_events() is running (cron job)
2. Check for failed events that aren't being retried
3. Monitor event status distribution

## API Reference

### WebSocketMessageService

```python
# Queue a new event
queue_message_event(
    event_type: str,              # "message_generate" or "message_regenerate"
    user_id: int,                 # User who should receive event
    message_data: Dict,           # Message details
    response_message: Dict = None # Optional context
) -> Dict[str, Any]

# Send pending events to user
async send_queued_events_to_user(user_id: int) -> Dict[str, Any]

# Prepare data for transmission
prepare_message_data(message: Dict) -> Dict[str, Any]
prepare_conversation_data(conversation: Dict) -> Dict[str, Any]
```

### WebSocketMessageEventRepository

```python
# Create event
create_event(
    event_type: MessageEventType,
    user_id: int,
    message_data: Dict[str, Any],
    response_message: Dict[str, Any] = None
) -> Dict[str, Any]

# Get pending events
get_pending_events_by_user(user_id: int, limit: int = 100) -> Dict[str, Any]

# Update event status
mark_event_sent(event_id: int) -> Dict[str, Any]
mark_event_failed(event_id: int, error_message: str) -> Dict[str, Any]

# Cleanup
cleanup_old_events(days: int = 7) -> Dict[str, Any]
```

## Related Documentation

- [Conversation API](CONVERSATION_API.html) - Message and conversation management
- [AI Content Streaming](AI_CONTENT_STREAMING_SERVICE_REFACTORING.md) - Message generation
- [WebSocket Manager](websocket_manager.py) - Connection management
- [Cron Jobs Architecture](CRON_JOBS_ARCHITECTURE.md) - Event delivery scheduling

## Version History

- **v1.0** (2024-01-28): Initial implementation with simplified model structure and independent event storage

