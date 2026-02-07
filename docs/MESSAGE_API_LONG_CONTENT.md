# Message API - Long Content Support Documentation

## Overview

The Message API now supports messages up to **40,000 characters**, enabling users to send longer and more detailed queries to the AI system.

## API Endpoints

### 1. Create Message

**Endpoint:** `POST /api/v1/messages`

**Description:** Create a new message in a conversation.

**Authentication:** Required (Bearer Token)

**Request Body:**
```json
{
    "content": "Your message content here... (max 40,000 characters)",
    "conversation_uuid": "encoded-conversation-uuid"
}
```

**Request Parameters:**

| Parameter | Type | Required | Description | Constraints |
|-----------|------|----------|-------------|-------------|
| content | string | Yes | Message content | Min: 1, Max: 40,000 characters |
| conversation_uuid | string | Yes | Encoded UUID of conversation | Must be valid encoded UUID |

**Success Response (201 Created):**
```json
{
    "success": true,
    "data": {
        "uuid": "encoded-message-uuid",
        "id": 123,
        "content": "Your full message content here (combined from content and content_2 fields)",
        "sender_id": 1,
        "sender": {
            "id": 1,
            "uuid": "encoded-user-uuid",
            "username": "john_doe",
            "email": "john@example.com"
        },
        "conversation_id": 456,
        "parent_message_id": null,
        "model_name": null,
        "linked_files": [],
        "created_at": "2024-01-20T10:30:00",
        "updated_at": "2024-01-20T10:30:00"
    }
}
```

**Error Response - Content Too Long (400 Bad Request):**
```json
{
    "success": false,
    "error_type": "MESSAGE_CONTENT_TOO_LONG",
    "error_message": "Message content is too long. Maximum 40000 characters allowed."
}
```

**Error Response - Empty Content (400 Bad Request):**
```json
{
    "success": false,
    "error_type": "EMPTY_MESSAGE_CONTENT",
    "error_message": "Message content cannot be empty."
}
```

**Error Response - Conversation Not Found (404 Not Found):**
```json
{
    "success": false,
    "error_type": "CONVERSATION_NOT_FOUND",
    "error_message": "Conversation not found."
}
```

**Error Response - Conversation Access Denied (403 Forbidden):**
```json
{
    "success": false,
    "error_type": "CONVERSATION_ACCESS_DENIED",
    "error_message": "You do not have access to this conversation."
}
```

### 2. Update Message

**Endpoint:** `PUT /api/v1/messages/{message_uuid}`

**Description:** Update an existing message (sender only).

**Authentication:** Required (Bearer Token)

**URL Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| message_uuid | string | Yes | Encoded UUID of message to update |

**Request Body:**
```json
{
    "content": "Updated message content here... (max 40,000 characters)"
}
```

**Request Parameters:**

| Parameter | Type | Required | Description | Constraints |
|-----------|------|----------|-------------|-------------|
| content | string | Yes | New message content | Min: 1, Max: 40,000 characters |

**Success Response (200 OK):**
```json
{
    "success": true,
    "data": {
        "uuid": "encoded-message-uuid",
        "id": 123,
        "content": "Updated message content (combined)",
        "sender_id": 1,
        "sender": { /* sender info */ },
        "conversation_id": 456,
        "parent_message_id": null,
        "model_name": null,
        "linked_files": [],
        "created_at": "2024-01-20T10:30:00",
        "updated_at": "2024-01-20T11:45:00"
    }
}
```

**Error Response - Content Too Long (400 Bad Request):**
```json
{
    "success": false,
    "error_type": "MESSAGE_CONTENT_TOO_LONG",
    "error_message": "Message content is too long. Maximum 40000 characters allowed."
}
```

**Error Response - Message Not Found (404 Not Found):**
```json
{
    "success": false,
    "error_type": "MESSAGE_NOT_FOUND",
    "error_message": "Message not found."
}
```

**Error Response - Unauthorized (403 Forbidden):**
```json
{
    "success": false,
    "error_type": "MESSAGE_ACCESS_DENIED",
    "error_message": "You do not have access to this message."
}
```

### 3. Get Message

**Endpoint:** `GET /api/v1/messages/{message_uuid}`

**Description:** Retrieve a single message by UUID.

**Authentication:** Required (Bearer Token)

**URL Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| message_uuid | string | Yes | Encoded UUID of message |

**Success Response (200 OK):**
```json
{
    "success": true,
    "data": {
        "uuid": "encoded-message-uuid",
        "id": 123,
        "content": "Full message content (combined)",
        "sender_id": 1,
        "sender": { /* sender info */ },
        "conversation_id": 456,
        "parent_message_id": null,
        "model_name": null,
        "linked_files": [],
        "created_at": "2024-01-20T10:30:00",
        "updated_at": "2024-01-20T10:30:00"
    }
}
```

### 4. Get Messages for Conversation

**Endpoint:** `GET /api/v1/messages?conversation_uuid={uuid}&page={page}&per_page={per_page}&order_by={order_by}`

**Description:** Retrieve paginated messages from a conversation.

**Authentication:** Required (Bearer Token)

**Query Parameters:**

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| conversation_uuid | string | Yes | - | Encoded conversation UUID |
| page | integer | No | 1 | Page number for pagination |
| per_page | integer | No | 20 | Items per page (1-100) |
| order_by | string | No | -created_at | Sort field (created_at, updated_at, -created_at, -updated_at) |

**Success Response (200 OK):**
```json
{
    "success": true,
    "data": {
        "items": [
            {
                "uuid": "encoded-message-uuid-1",
                "id": 123,
                "content": "Message 1 content (combined if split)",
                "sender_id": 1,
                "sender": { /* sender info */ },
                "conversation_id": 456,
                "parent_message_id": null,
                "model_name": null,
                "linked_files": [],
                "created_at": "2024-01-20T10:30:00",
                "updated_at": "2024-01-20T10:30:00"
            },
            {
                "uuid": "encoded-message-uuid-2",
                "id": 124,
                "content": "Message 2 content (another long message up to 40,000 chars)",
                "sender_id": 2,
                "sender": { /* sender info */ },
                "conversation_id": 456,
                "parent_message_id": 123,
                "model_name": "gpt-4",
                "linked_files": [],
                "created_at": "2024-01-20T10:32:00",
                "updated_at": "2024-01-20T10:32:00"
            }
        ],
        "total": 45,
        "page": 1,
        "per_page": 20,
        "total_pages": 3
    }
}
```

### 5. Get Grouped Messages

**Endpoint:** `GET /api/v1/messages/grouped?conversation_uuid={uuid}&page={page}&per_page={per_page}`

**Description:** Retrieve messages grouped by parent-child relationships.

**Authentication:** Required (Bearer Token)

**Query Parameters:**

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| conversation_uuid | string | Yes | - | Encoded conversation UUID |
| page | integer | No | 1 | Page number for pagination |
| per_page | integer | No | 20 | Groups per page (1-100) |

**Success Response (200 OK):**
```json
{
    "success": true,
    "data": {
        "items": [
            {
                "type": "single_message",
                "messages": [
                    {
                        "uuid": "encoded-parent-uuid",
                        "id": 100,
                        "content": "Parent message content (40,000 chars max)",
                        "sender_id": 1,
                        "sender": { /* sender info */ },
                        "conversation_id": 456,
                        "parent_message_id": null,
                        "model_name": null,
                        "linked_files": [],
                        "created_at": "2024-01-20T10:30:00",
                        "updated_at": "2024-01-20T10:30:00"
                    }
                ],
                "parent_message_uuid": null
            },
            {
                "type": "multi_message",
                "messages": [
                    {
                        "uuid": "encoded-response-uuid",
                        "id": 101,
                        "content": "AI Response (40,000 chars max)",
                        "sender_id": 2,
                        "sender": { /* ai user info */ },
                        "conversation_id": 456,
                        "parent_message_id": 100,
                        "model_name": "gpt-4",
                        "linked_files": [],
                        "created_at": "2024-01-20T10:32:00",
                        "updated_at": "2024-01-20T10:32:00"
                    }
                ],
                "parent_message_uuid": "encoded-parent-uuid"
            }
        ],
        "total": 10,
        "page": 1,
        "per_page": 20,
        "total_pages": 1
    }
}
```

### 6. Delete Message

**Endpoint:** `DELETE /api/v1/messages/{message_uuid}`

**Description:** Delete a message (sender only).

**Authentication:** Required (Bearer Token)

**URL Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| message_uuid | string | Yes | Encoded UUID of message to delete |

**Success Response (200 OK):**
```json
{
    "success": true,
    "message": "Message deleted successfully"
}
```

**Error Response - Message Not Found (404 Not Found):**
```json
{
    "success": false,
    "error_type": "MESSAGE_NOT_FOUND",
    "error_message": "Message not found."
}
```

## Data Structure Details

### Message Object

```typescript
interface Message {
    uuid: string;                    // Encoded UUID for API use
    id: number;                      // Internal ID
    content: string;                 // Full message content (up to 40,000 chars)
    sender_id: number;               // ID of message sender
    sender: User;                    // Sender user object
    conversation_id: number;         // ID of conversation
    parent_message_id: number | null;// ID of parent message (for nested)
    model_name: string | null;       // AI model name (if AI-generated)
    linked_files: LinkedFile[];      // Attached files
    created_at: string;              // ISO 8601 timestamp
    updated_at: string;              // ISO 8601 timestamp
}
```

### Validation Rules

#### Content Field

- **Minimum:** 1 character
- **Maximum:** 40,000 characters
- **Trimming:** Leading/trailing whitespace is automatically removed
- **Rejection:** Messages with only whitespace are rejected
- **Splitting:** Content > 20,000 chars is automatically split in database

#### Message Limits

| Scenario | Behavior |
|----------|----------|
| 0 characters | ❌ Rejected: EMPTY_MESSAGE_CONTENT |
| 1-20,000 characters | ✅ Stored in `content` field only |
| 20,001-40,000 characters | ✅ First 20,000 in `content`, rest in `content_2` |
| 40,001+ characters | ❌ Rejected: MESSAGE_CONTENT_TOO_LONG |

## Implementation Notes

### Content Combination

The API automatically combines `content` and `content_2` database fields when returning message responses. This is transparent to API clients:

```
API Response: { "content": "full message content" }
Database:     { "content": "first 20,000 chars", "content_2": "remaining chars" }
```

### Performance

- **Read Performance:** O(1) - No additional queries needed
- **Write Performance:** O(n) where n = message length - String splitting at application layer
- **Network:** No overhead - Single combined field in JSON response

### Backward Compatibility

- Existing messages (created before this feature) work seamlessly
- `content_2` field is `NULL` for messages under 20,000 characters
- No migration required - field is optional

## Error Codes

| Error Type | HTTP Status | Description |
|------------|-------------|-------------|
| MESSAGE_CONTENT_TOO_LONG | 400 | Message exceeds 40,000 character limit |
| EMPTY_MESSAGE_CONTENT | 400 | Message is empty or whitespace-only |
| MESSAGE_NOT_FOUND | 404 | Message doesn't exist |
| MESSAGE_ACCESS_DENIED | 403 | User is not message sender (for update/delete) |
| CONVERSATION_NOT_FOUND | 404 | Conversation doesn't exist |
| CONVERSATION_ACCESS_DENIED | 403 | User doesn't have access to conversation |
| UNAUTHENTICATED | 401 | No valid authentication token |

## Usage Examples

### Example 1: Create a Long Message

```bash
curl -X POST https://api.example.com/api/v1/messages \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "content": "This is a very long message... (up to 40,000 characters)",
    "conversation_uuid": "encoded-uuid-here"
  }'
```

### Example 2: Update Message with Long Content

```bash
curl -X PUT https://api.example.com/api/v1/messages/encoded-message-uuid \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "content": "Updated long message content... (up to 40,000 characters)"
  }'
```

### Example 3: Retrieve Long Message

```bash
curl -X GET https://api.example.com/api/v1/messages/encoded-message-uuid \
  -H "Authorization: Bearer YOUR_TOKEN"
```

The response will include the full combined content:
```json
{
    "success": true,
    "data": {
        "content": "Full message content here (combined from database fields)"
    }
}
```

## Testing

### Character Limits to Test

```python
# Boundary tests
- 1 character: ✅ Should pass
- 20,000 characters: ✅ Should pass
- 20,001 characters: ✅ Should pass
- 40,000 characters: ✅ Should pass
- 40,001 characters: ❌ Should fail
```

### Content Integrity Tests

```python
# Verify round-trip
1. Create message with 30,000 chars
2. Retrieve message
3. Verify content matches exactly
```

## Release Notes

**Version 2.0.0**

- ✨ Support for messages up to 40,000 characters
- 🔄 Automatic content splitting at 20,000 character boundary
- ✅ Validation against 40,000 character maximum
- 📝 Comprehensive error messages
- 🔙 Full backward compatibility






