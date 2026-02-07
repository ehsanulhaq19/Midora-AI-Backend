# WebSocket Message Events Documentation

## Overview

The WebSocket Message Events feature enables real-time delivery of AI-generated messages to clients via WebSocket connections. When a message is created (via `/generate-stream`) or regenerated (via `/regenerate-stream`), an event is queued and delivered to the user's WebSocket connection after a 5-second delay.

## Architecture

### Components

#### 1. **WebSocket Message Event Model** (`app/models/websocket_message_event.py`)
Represents a message event to be sent through WebSocket with the following fields:
- `event_type`: Either `MESSAGE_GENERATE` or `MESSAGE_REGENERATE`
- `message_uuid`: UUID of the message being sent
- `conversation_uuid`: UUID of the conversation containing the message
- `user_id`: ID of the user receiving the message
- `message_data`: Complete message data (content, metadata, etc.)
- `conversation_data`: Conversation metadata
- `status`: Event status - `pending`, `sent`, or `failed`
- `scheduled_at`: Time when the event should be sent (5 seconds from creation)
- `sent_at`: Actual send time (NULL until sent)

#### 2. **WebSocket Message Event Repository** (`app/repositories/websocket_message_event_repository.py`)
Handles database operations for message events:
- `create_event()`: Creates a new pending event scheduled for 5 seconds from now
- `get_pending_events_by_user()`: Retrieves events ready to be sent
- `mark_event_sent()`: Marks event as successfully sent
- `mark_event_failed()`: Marks event as failed with error message
- `cleanup_old_events()`: Removes processed events older than 7 days

#### 3. **WebSocket Message Service** (`app/services/websocket_message_service.py`)
Business logic layer for message events:
- `queue_message_event()`: Queues a message for WebSocket delivery
- `send_queued_events_to_user()`: Sends all pending events to a connected user
- `prepare_message_data()`: Formats message data for transmission
- `prepare_conversation_data()`: Formats conversation data for transmission

#### 4. **User-Specific WebSocket Endpoint** (`app/websocket/routes.py`)
WebSocket endpoint for user-specific message delivery:
- **Path**: `/ws/user/{user_encoded_uuid}`
- **Authentication**: JWT token required in query parameter
- **Events Received**:
  - `user_channel_connected`: Connection confirmation
  - `message_generate`: New AI message generated
  - `message_regenerate`: AI message regenerated/resent
  - `pong`: Keepalive response

#### 5. **WebSocket Message Sender Cron Job** (`app/commands/cron/websocket_message_sender.py`)
Runs periodically to deliver queued events:
- Called every 10-30 seconds (configurable)
- Processes pending events for all connected users
- Handles failed events gracefully
- Cleans up old processed events

### Data Flow

```
AI Request                     Message Created               WebSocket Queue
   |                                 |                            |
   v                                 v                            v
/generate-stream or        Message saved to DB        Event created with 5s
/regenerate-stream         with parent link          scheduled_at timestamp
   |                                 |                            |
   +--------- Trigger ---------> WebSocket Service               |
                                    |                            |
                                    +-----> Queue Event -------> DB
                                               |
                                               v (5 second delay)
                                        Cron Job Executes
                                               |
                                               v
                                    Check WebSocket Connection
                                               |
                                    +---------+---------+
                                    |         |         |
                                Connected   Offline   Error
                                    |         |         |
                                    v         v         v
                                  Send     Wait    Mark Failed
                                  Event   Retry    (Continue)
                                    |
                                    v
                                Mark Sent
                                    |
                                    v
                                Cleanup (7 days)
```

## API Integration

### Generate Stream Endpoint
When `/api/v1/ai_content/generate-stream` completes:
1. AI message is saved to database
2. WebSocket event is automatically queued
3. Event scheduled for delivery in 5 seconds
4. Event type: `message_generate`

### Regenerate Stream Endpoint
When `/api/v1/ai_content/regenerate-stream` completes:
1. New AI message is saved (sibling to parent message)
2. WebSocket event is automatically queued
3. Event scheduled for delivery in 5 seconds
4. Event type: `message_regenerate`

## Message Format

### WebSocket Message Structure

```json
{
  "type": "message_generate|message_regenerate",
  "message": {
    "uuid": "encoded_uuid",
    "content": "AI response content",
    "created_at": "2026-01-10T16:00:00Z",
    "updated_at": "2026-01-10T16:00:00Z",
    "model_name": "gpt-4",
    "sender": {
      "email": "bot@midora.ai",
      "first_name": "Bot",
      "last_name": "User",
      "uuid": "encoded_uuid",
      "username": "bot"
    },
    "linked_files": [
      {
        "uuid": "encoded_uuid",
        "filename": "document.pdf",
        "file_extension": "pdf",
        "file_type": "application/pdf",
        "file_size": 1024
      }
    ],
    "message_type": null
  },
  "conversation": {
    "uuid": "encoded_uuid",
    "name": "Conversation Title",
    "created_at": "2026-01-10T15:00:00Z",
    "updated_at": "2026-01-10T16:00:00Z",
    "message_count": 10
  }
}
```

## Configuration

### Timing
- **Queue Delay**: 5 seconds (set in `WebSocketMessageEventRepository.create_event()`)
- **Cron Frequency**: Configurable (default: every 10-30 seconds)
- **Cleanup Retention**: 7 days for processed events

### Environment Variables
None required - all configuration is in code constants.

## Error Handling

### Event Delivery Failures
1. If user is not connected to WebSocket:
   - Event remains in `pending` status
   - Will be retried on next cron execution
   - No error is recorded

2. If WebSocket send fails:
   - Event is marked as `failed`
   - Error message is stored
   - Event is not retried

3. If database error occurs:
   - Event is marked as `failed`
   - Error is logged
   - Cron job continues processing other events

### Logging
All operations are logged with appropriate levels:
- `INFO`: Connection established, events sent
- `WARNING`: Non-critical issues (e.g., user not connected)
- `ERROR`: Critical failures (e.g., DB errors, send failures)

## Database Schema

```sql
CREATE TABLE websocket_message_events (
    id INTEGER PRIMARY KEY,
    uuid VARCHAR(255) UNIQUE NOT NULL,
    event_type ENUM('message_generate', 'message_regenerate') NOT NULL,
    message_uuid VARCHAR(255) NOT NULL INDEX,
    conversation_uuid VARCHAR(255) NOT NULL INDEX,
    user_id INTEGER NOT NULL INDEX,
    message_data JSON NOT NULL,
    conversation_data JSON NOT NULL,
    status VARCHAR(50) DEFAULT 'pending',
    scheduled_at DATETIME NOT NULL,
    sent_at DATETIME,
    error_message VARCHAR(500),
    created_at DATETIME NOT NULL,
    updated_at DATETIME NOT NULL,
    deleted_at DATETIME,
    FOREIGN KEY (user_id) REFERENCES user(id)
);

CREATE INDEX idx_user_status ON websocket_message_events(user_id, status);
CREATE INDEX idx_scheduled_status ON websocket_message_events(scheduled_at, status);
```

## Frontend Integration

### WebSocket Listener Hook
The frontend uses `use-websocket-conversation` hook to:
1. Connect to `/ws/user/{user_uuid}` with JWT token
2. Listen for `message_generate` and `message_regenerate` events
3. Add messages to Redux store for current conversation
4. Handle reconnection with exponential backoff
5. Send periodic pings (every 30 seconds) to keep connection alive

### Message Display
When a WebSocket event arrives:
- If the conversation is currently open: Message is added to display immediately
- If the conversation is not open: Message is still stored in Redux (unread count can be tracked)

## Testing

### Manual Testing
1. Open two browser windows to same conversation
2. In window A, send a message
3. In window B, you should see the message appear in real-time (after ~5 second delay)

### Unit Tests
```bash
# Test message event service
pytest tests/unit/services/test_websocket_message_service.py

# Test WebSocket endpoint
pytest tests/unit/websocket/test_websocket_routes.py
```

### Integration Tests
```bash
# Test full flow
pytest tests/feature/test_websocket_message_flow.py
```

## Performance Considerations

### Database Impact
- Events are created with soft-delete support
- Cleanup runs automatically to prevent table bloat
- Indexes optimize query for pending events

### WebSocket Load
- One connection per user (multiplexed)
- Messages are sent at most once per 5 seconds
- Memory usage is minimal (events are transient)

### Scalability
- Cron job processes users sequentially (can be parallelized)
- WebSocket connections are managed by framework
- Event records are cleaned up after 7 days

## Troubleshooting

### Events Not Being Sent
1. Check if WebSocket connection is active: `GET /ws/stats`
2. Check database for pending events: `SELECT * FROM websocket_message_events WHERE status='pending'`
3. Check cron job logs for errors
4. Verify JWT token is valid

### WebSocket Connection Failures
1. Check token validity
2. Verify user UUID encoding
3. Check WebSocket endpoint URL format
4. Review browser console for connection errors

### High Database Usage
1. Run cleanup manually: `python -m app.commands.send_websocket_messages cleanup`
2. Reduce retention period in code
3. Verify cron job is running

## Future Enhancements

1. **Message Batching**: Send multiple messages in single event
2. **Typing Indicators**: Show "AI is thinking" status
3. **Delivery Confirmation**: ACK from client for reliability
4. **Message Versioning**: Support for message edit broadcasts
5. **Channel Subscriptions**: Subscribe to specific conversation channels
6. **Broadcast Groups**: Send events to multiple users in conversation

## Related Documentation

- [AI Content Generation](./AI_CONTENT_GENERATION.md)
- [Message Service](./MESSAGE_SERVICE.md)
- [WebSocket Manager](./WEBSOCKET_MANAGER.md)
- [Frontend Conversation Hook](../../../midora.ai-frontend/docs/CONVERSATION_HOOKS.md)








