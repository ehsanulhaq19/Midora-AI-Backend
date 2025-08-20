# AI Content Generation with Conversation Management API

## Overview

The AI Content Generation API has been enhanced to support conversation management, allowing users to maintain chat history with AI responses. The API now automatically creates conversations, saves user queries and AI responses as messages, and provides conversation UUIDs for continued interactions.

## Features

- **Automatic Conversation Creation**: Creates new conversations when no conversation UUID is provided
- **Message Persistence**: Saves both user queries and AI responses as messages
- **Bot User Integration**: Uses a dedicated bot user for AI responses
- **Conversation Continuity**: Supports continuing conversations using conversation UUIDs
- **User Authentication**: Requires valid JWT authentication
- **Error Handling**: Comprehensive error handling with proper error codes and messages

## API Endpoints

### POST /api/v1/ai-content/generate

Generate AI content with conversation management.

#### Request Body

```json
{
  "query": "string",
  "conversation_uuid": "string (optional)"
}
```

**Parameters:**
- `query` (required): The user's input query for AI content generation
- `conversation_uuid` (optional): UUID of an existing conversation to continue

#### Response

```json
{
  "success": true,
  "content": "Generated AI content",
  "error": null,
  "model_used": "gpt-4",
  "query_category": "general",
  "category_confidence": 0.95,
  "selected_provider": "OpenAI",
  "selected_model": "gpt-4",
  "conversation_uuid": "encoded-conversation-uuid"
}
```

**Response Fields:**
- `success`: Boolean indicating if the request was successful
- `content`: Generated AI content (null if error)
- `error`: Error message if request failed (null if successful)
- `model_used`: AI model used for generation
- `query_category`: Categorized query type
- `category_confidence`: Confidence score for categorization
- `selected_provider`: AI provider used
- `selected_model`: Specific model used
- `conversation_uuid`: UUID of the conversation (new or existing)

#### Authentication

Requires valid JWT Bearer token in Authorization header:
```
Authorization: Bearer <jwt_token>
```

## Flow Description

### New Conversation Flow

1. **Authentication**: Validates user JWT token
2. **Bot User Check**: Ensures bot user exists in the system
3. **Conversation Creation**: Creates new conversation with user and bot
4. **User Message**: Saves user query as a message
5. **AI Generation**: Generates content using AI routing service
6. **AI Message**: Saves AI response as a message
7. **Response**: Returns generated content with conversation UUID

### Existing Conversation Flow

1. **Authentication**: Validates user JWT token
2. **Bot User Check**: Ensures bot user exists in the system
3. **Conversation Validation**: Decodes and validates conversation UUID
4. **User Message**: Saves user query as a message
5. **AI Generation**: Generates content using AI routing service
6. **AI Message**: Saves AI response as a message
7. **Response**: Returns generated content with conversation UUID

## Error Handling

### Error Response Format

```json
{
  "error": {
    "type": "ERROR_TYPE",
    "message": "Human readable error message",
    "error_id": "UNIQUE_ERROR_ID"
  }
}
```

### Common Error Codes

| Error Code | HTTP Status | Description |
|------------|-------------|-------------|
| `ERROR_INVALID_TOKEN` | 401 | Invalid or expired JWT token |
| `ERROR_BOT_USER_NOT_FOUND` | 500 | Bot user not found in system |
| `ERROR_CONVERSATION_CREATION_FAILED` | 500 | Failed to create conversation |
| `ERROR_MESSAGE_CREATION_FAILED` | 500 | Failed to save message |
| `ERROR_INVALID_CONVERSATION_UUID` | 400/404 | Invalid or not found conversation UUID |
| `ERROR_CONTENT_GENERATION_FAILED` | 400 | AI content generation failed |

## Database Schema

### User Model Updates

The User model now includes a `user_type` field using integer constants:

```python
# User type constants
USER_TYPE_USER = 1
USER_TYPE_BOT = 2

class User(BaseModel):
    # ... existing fields ...
    user_type = Column(SmallInteger, default=USER_TYPE_USER, nullable=True)
```

### Bot User

A dedicated bot user is automatically created on application startup:
- **Email**: bot@midora.ai
- **Username**: midora_bot
- **Name**: Midora Bot
- **Type**: 2 (BOT)
- **Status**: Active and verified

## Implementation Details

### Services Used

1. **AuthService**: User authentication and token validation
2. **BotUserService**: Bot user management
3. **ConversationService**: Conversation creation and management
4. **MessageService**: Message creation and management
5. **AIRoutingService**: AI content generation
6. **UUIDService**: UUID encoding/decoding

### Repository Pattern

All database operations are handled through repositories:
- **UserRepository**: User and bot user operations
- **ConversationRepository**: Conversation operations
- **MessageRepository**: Message operations

### Error Handling

Uses centralized error handling with:
- **Error Types**: Defined in `app/constants/error_types.py`
- **Error Messages**: Defined in `app/constants/error_messages.py`
- **Error Handler**: `app/utils/error_handler.py`

## Usage Examples

### Starting a New Conversation

```bash
curl -X POST "http://localhost:8000/api/v1/ai-content/generate" \
  -H "Authorization: Bearer <jwt_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What is artificial intelligence?"
  }'
```

### Continuing an Existing Conversation

```bash
curl -X POST "http://localhost:8000/api/v1/ai-content/generate" \
  -H "Authorization: Bearer <jwt_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Can you explain more about machine learning?",
    "conversation_uuid": "encoded-conversation-uuid"
  }'
```

## Security Considerations

1. **JWT Authentication**: All requests require valid JWT tokens
2. **UUID Encoding**: Conversation UUIDs are encoded for security
3. **User Access Control**: Users can only access their own conversations
4. **Input Validation**: All inputs are validated and sanitized
5. **Error Information**: Error responses don't expose sensitive information

## Performance Considerations

1. **Database Transactions**: All database operations use transactions
2. **Error Recovery**: Failed operations are rolled back
3. **Async Operations**: AI generation is handled asynchronously
4. **Connection Management**: Database connections are properly managed

## Testing

The API includes comprehensive unit tests covering:
- Authentication scenarios
- Conversation creation and management
- Message creation and persistence
- Error handling and edge cases
- Bot user integration

## Migration

To apply the database changes:

```bash
alembic upgrade head
```

This will add the `user_type` field to the users table and create the bot user on application startup. 