# Message Content Splitting Implementation

## Overview

This document describes the message content splitting feature that allows messages exceeding 20,000 characters to be seamlessly stored and retrieved in the Midora AI system.

## Problem Statement

Previously, messages were limited to 10,000 characters due to database schema constraints. This limitation prevented users from sending longer messages, which impacted user experience for complex queries or detailed content.

## Solution Design

The implementation uses a dual-field approach to store message content:

1. **content field**: Stores the first 20,000 characters of the message
2. **content_2 field**: Stores the remaining content (up to 20,000 additional characters)
3. **Maximum total**: 40,000 characters per message

### Why 20,000 Character Split?

- Database columns are defined as `Text(length=20000)` for both fields
- This allows efficient storage while maintaining data integrity
- Provides a clear boundary for content distribution

## Database Schema Changes

### Message Model

```python
class Message(BaseModel):
    content = Column(Text(length=20000), nullable=False)
    content_2 = Column(Text(length=20000), nullable=True)
```

**Field Details:**
- `content`: Required field, stores first 20,000 characters
- `content_2`: Optional field, stores remaining content if message exceeds 20,000 characters

## Implementation Details

### 1. Message Model (`app/models/message.py`)

The `to_dict()` method combines both content fields into a single `content` field for API responses:

```python
def to_dict(self):
    # Combine content and content_2 to return full message content
    full_content = self.content
    if self.content_2:
        full_content += self.content_2
    
    message_dict = {
        # ... other fields ...
        "content": full_content,  # Combined content
    }
    return message_dict
```

**Key Points:**
- Transparently combines both fields for seamless API responses
- Frontend receives complete message content in single `content` field
- No changes needed in client-side code

### 2. Message Repository (`app/repositories/message_repository.py`)

#### `create_message()` Method

Automatically splits content during message creation:

```python
def create_message(self, content: str, sender_id: int, conversation_id: int, parent_message_id: int = None) -> Message:
    content_stripped = content.strip()
    content_part_1 = content_stripped[:20000]
    content_part_2 = content_stripped[20000:] if len(content_stripped) > 20000 else None
    
    message = Message(
        content=content_part_1,
        content_2=content_part_2,
        sender_id=sender_id,
        conversation_id=conversation_id,
        parent_message_id=parent_message_id
    )
    self.db.add(message)
    self.db.flush()
    return message
```

**Behavior:**
- Strips whitespace from input
- Splits content at 20,000 character boundary
- Sets `content_2` to `None` if message doesn't exceed 20,000 characters

#### `update_message_content()` Method

Updates message content with automatic re-splitting:

```python
def update_message_content(self, message_id: int, new_content: str) -> Optional[Message]:
    message = self.db.query(Message).filter(Message.id == message_id).first()
    if message:
        content_stripped = new_content.strip()
        message.content = content_stripped[:20000]
        message.content_2 = content_stripped[20000:] if len(content_stripped) > 20000 else None
        self.db.flush()
        self.db.refresh(message)
    return message
```

**Behavior:**
- Re-splits content when updating messages
- Properly handles content migration between fields
- Clears `content_2` if new content doesn't exceed 20,000 characters

### 3. Message Service (`app/services/message_service.py`)

#### Validation Changes

Both `create_message()` and `update_message()` methods now validate against 40,000 character limit:

```python
if len(content.strip()) > 40000:
    return create_error_response(
        ERROR_MESSAGE_CONTENT_TOO_LONG,
        error_id="MSG_CREATE_002"
    )
```

**Validation Limits:**
- Minimum: 1 character (empty messages rejected)
- Maximum: 40,000 characters

### 4. Message Schema (`app/schemas/message.py`)

Updated field constraints to reflect new limits:

```python
class MessageBase(BaseModel):
    content: str = Field(..., min_length=1, max_length=40000, description="Message content (max 40000 characters)")
```

## API Response Format

### Single Message Response

```json
{
    "success": true,
    "data": {
        "uuid": "encoded-uuid-here",
        "id": 123,
        "content": "Full 40000 character message content here...",
        "sender_id": 1,
        "sender": { /* sender info */ },
        "conversation_id": 456,
        "parent_message_id": null,
        "linked_files": [],
        "created_at": "2024-01-20T10:30:00",
        "updated_at": "2024-01-20T10:30:00"
    }
}
```

**Note:** The `content` field automatically contains the full combined message, whether it was split or not.

### Message List Response

```json
{
    "success": true,
    "data": {
        "items": [
            { /* message 1 with full content */ },
            { /* message 2 with full content */ }
        ],
        "total": 100,
        "page": 1,
        "per_page": 20,
        "total_pages": 5
    }
}
```

## Error Handling

### Content Too Long Error

**Error Code:** `MESSAGE_CONTENT_TOO_LONG`

**HTTP Status:** 400 Bad Request

**Response:**
```json
{
    "success": false,
    "error_type": "MESSAGE_CONTENT_TOO_LONG",
    "error_message": "Message content is too long. Maximum 40000 characters allowed."
}
```

**Error ID:** `MSG_CREATE_002` (for create), `MSG_UPDATE_002` (for update)

### Empty Message Error

**Error Code:** `EMPTY_MESSAGE_CONTENT`

**HTTP Status:** 400 Bad Request

**Response:**
```json
{
    "success": false,
    "error_type": "EMPTY_MESSAGE_CONTENT",
    "error_message": "Message content cannot be empty."
}
```

## Backward Compatibility

### Migration Considerations

1. **Existing Messages:** All existing messages have `content_2` as `NULL`
2. **API Transparency:** Clients receive identical response format regardless of whether content is split
3. **No Client Changes Required:** Frontend components work seamlessly with the new implementation

### Field Population

For existing messages created before this feature:
- `content` field: Contains original message content (up to 20,000 chars)
- `content_2` field: Will be `NULL`
- API response: Returns original content as-is

## Usage Examples

### Creating a Long Message

**Request:**
```bash
POST /api/v1/messages
Content-Type: application/json

{
    "content": "This is a very long message that exceeds 20000 characters...[content continues]",
    "conversation_uuid": "encoded-uuid"
}
```

**What Happens Behind Scenes:**
1. MessageService validates content length ≤ 40,000 characters
2. MessageRepository splits content:
   - First 20,000 chars → `content` field
   - Remaining chars → `content_2` field
3. Single Message object created and saved
4. API returns combined content in response

### Updating a Message

**Request:**
```bash
PUT /api/v1/messages/:message_uuid
Content-Type: application/json

{
    "content": "Updated message content that might be long..."
}
```

**What Happens:**
1. Existing message retrieved by UUID
2. Content validation performed (≤ 40,000 characters)
3. Repository updates and re-splits content as needed
4. Changes committed and combined response returned

## Performance Considerations

### Database Queries

- **Read Performance:** No impact. The `to_dict()` method combines fields during serialization
- **Write Performance:** Minimal impact. String concatenation happens during application layer, not database
- **Storage:** Content-based splitting (not indexed), so no indexing overhead

### Recommended Indexes

Current indexes remain effective:
```sql
-- Existing effective indexes
CREATE INDEX idx_messages_conversation_id ON messages(conversation_id);
CREATE INDEX idx_messages_created_at ON messages(created_at);
CREATE INDEX idx_messages_uuid ON messages(uuid);
```

## Testing

### Unit Tests

Created in `test/unit/test_message_content_splitting.py`:

- `test_create_message_under_limit`: Message < 20,000 characters
- `test_create_message_at_limit`: Message = 20,000 characters
- `test_create_message_between_limits`: 20,000 < Message < 40,000
- `test_create_message_over_limit`: Message > 40,000 characters (validation error)
- `test_update_message_with_split`: Update message across content fields
- `test_content_combination_in_response`: Verify combined content in API response

### Integration Tests

Created in `test/feature/test_message_long_content.py`:

- Full API flow for long message creation
- Full API flow for long message updates
- Pagination with long messages
- Message retrieval and combination verification

## Migration Path

### For Existing Deployments

1. **Database Migration:** Add `content_2` column (auto-created by SQLAlchemy ORM)
2. **Deployment:** Deploy updated code
3. **Validation:** Verify existing messages work correctly
4. **Monitoring:** Monitor for any anomalies in message handling

### No Data Migration Required

- Existing messages automatically compatible
- `content_2` defaults to `NULL` for existing records
- Seamless transition with zero downtime

## Future Enhancements

### Potential Improvements

1. **Content Compression:** Consider compression for stored content
2. **Additional Split Fields:** If limit needs to increase further
3. **Archival Strategy:** Long messages could trigger archival process
4. **Full-Text Search:** Index combined content for search capabilities

## Troubleshooting

### Issue: Message Content Truncated

**Symptom:** Messages appear cut off at 20,000 characters

**Solution:** 
- Verify `content_2` field exists in database
- Check Message model includes `content_2` definition
- Verify `to_dict()` method combines both fields

### Issue: content_2 Appears in API Response

**Symptom:** API responses include both `content` and `content_2` fields

**Solution:**
- This should not occur with current implementation
- Check schema definitions use correct fields
- Verify Pydantic models serialize correctly

## References

- **Message Model:** `app/models/message.py`
- **Message Repository:** `app/repositories/message_repository.py`
- **Message Service:** `app/services/message_service.py`
- **Message Schema:** `app/schemas/message.py`
- **Error Constants:** `app/constants/error_messages.py`
- **Tests:** `test/unit/test_message_content_splitting.py`, `test/feature/test_message_long_content.py`

## Maintenance

### Monitoring

Monitor these metrics:
- Average message length
- Distribution of messages by size category
- `content_2` field usage percentage
- Query performance on long messages

### Support

For issues or questions:
1. Check this documentation
2. Review unit and integration tests for usage patterns
3. Examine message model and service implementations





