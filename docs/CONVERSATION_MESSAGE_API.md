# Conversation and Message API Documentation

## Overview

The Conversation and Message API provides endpoints for managing chat conversations and messages between users. The system supports multi-user conversations with proper access control and message visibility management.

## Architecture

### Repository Pattern Implementation

The system follows the Repository Pattern with clear separation of concerns:

```
┌─────────────────┐
│   API Routes    │  ← HTTP endpoints, UUID decoding, and request handling
├─────────────────┤
│   Services      │  ← Business logic and orchestration (works with decoded UUIDs)
├─────────────────┤
│  Repositories   │  ← Data access and database operations (works with decoded UUIDs)
├─────────────────┤
│     Models      │  ← Database entities and relationships
└─────────────────┘
```

**Key Benefits**:
- **Separation of Concerns**: Business logic is separated from data access logic
- **Testability**: Each layer can be tested independently
- **Maintainability**: Easy to modify and extend functionality
- **SOLID Principles**: Adherence to software design principles
- **Security**: UUID decoding happens at the route layer, services work with original UUIDs

### UUID Handling Architecture

The system implements a secure UUID handling approach:

1. **Route Layer**: Receives encoded UUIDs from API requests and decodes them using the UUID service
2. **Service Layer**: Works with decoded (original) UUIDs for business logic operations
3. **Repository Layer**: Performs database operations using decoded UUIDs
4. **Model Layer**: Stores and returns encoded UUIDs in responses for security

**Security Benefits**:
- **External Security**: API endpoints expose only encoded UUIDs
- **Internal Consistency**: Services and repositories work with consistent decoded UUIDs
- **Error Handling**: UUID decoding errors are handled at the route layer with proper error responses

### Database Schema

The system consists of four main tables:

1. **conversations** - Stores conversation information
   - `id` (Primary Key)
   - `uuid` (Unique identifier)
   - `name` (Conversation name)
   - `created_by` (User ID who created the conversation)
   - `created_at`, `updated_at` (Timestamps)

2. **conversation_users** - Manages conversation participants
   - `id` (Primary Key)
   - `uuid` (Unique identifier)
   - `conversation_id` (Foreign key to conversations)
   - `user_id` (Foreign key to users)
   - `created_at`, `updated_at` (Timestamps)

3. **messages** - Stores message content
   - `id` (Primary Key)
   - `uuid` (Unique identifier)
   - `content` (Message text content)
   - `sender_id` (User ID who sent the message)
   - `conversation_id` (Foreign key to conversations)
   - `created_at`, `updated_at` (Timestamps)

4. **message_users** - Manages message visibility
   - `id` (Primary Key)
   - `uuid` (Unique identifier)
   - `message_id` (Foreign key to messages)
   - `user_id` (Foreign key to users)
   - `created_at`, `updated_at` (Timestamps)

### Security Features

- **UUID Encoding**: All external IDs are encoded using the UUID service for security
- **UUID Decoding**: Route layer decodes UUIDs before passing to services
- **Access Control**: Users can only access conversations they are participants in
- **Message Ownership**: Only message senders can update or delete their messages
- **Conversation Ownership**: Only conversation creators can delete conversations
- **Error Handling**: Proper error responses for invalid encoded UUIDs

## Authentication

All endpoints require authentication using Bearer tokens. Include the token in the Authorization header:

```
Authorization: Bearer <your_access_token>
```

## Error Handling

### UUID Decoding Errors

When an invalid encoded UUID is provided, the API returns a standardized error response:

```json
{
  "success": false,
  "error": {
    "type": "INVALID_ENCODED_UUID",
    "message": "Invalid encoded UUID provided.",
    "status_code": 400,
    "error_id": "CONV_GET_003"
  }
}
```

### Common Error Types

- `INVALID_ENCODED_UUID`: The provided encoded UUID is invalid or cannot be decoded
- `CONVERSATION_NOT_FOUND`: The conversation with the specified UUID was not found
- `CONVERSATION_ACCESS_DENIED`: User does not have access to the specified conversation
- `MESSAGE_NOT_FOUND`: The message with the specified UUID was not found
- `MESSAGE_ACCESS_DENIED`: User does not have permission to modify the specified message

## Conversation Endpoints

### 1. Get Conversations

**Endpoint:** `GET /api/v1/conversations`

**Description:** Retrieve all conversations where the authenticated user is a participant.

**Query Parameters:**
- `page` (optional): Page number for pagination (default: 1, min: 1)
- `per_page` (optional): Number of items per page (default: 10, min: 1, max: 100)

**Response:**
```json
{
  "conversations": [
    {
      "uuid": "encoded_uuid_here",
      "name": "Project Discussion",
      "created_by": 1,
      "created_at": "2024-01-15T10:30:00Z",
      "updated_at": "2024-01-15T10:30:00Z"
    }
  ],
  "total": 5,
  "page": 1,
  "per_page": 10,
  "total_pages": 1
}
```

**Error Responses:**
- `401 Unauthorized`: Invalid or expired token
- `400 Bad Request`: Database error or validation failure

### 2. Get Conversation by UUID

**Endpoint:** `GET /api/v1/conversations/{conversation_uuid}`

**Description:** Retrieve a specific conversation by its encoded UUID.

**Path Parameters:**
- `conversation_uuid`: Encoded UUID of the conversation

**Response:**
```json
{
  "uuid": "encoded_uuid_here",
  "name": "Project Discussion",
  "created_by": 1,
  "created_at": "2024-01-15T10:30:00Z",
  "updated_at": "2024-01-15T10:30:00Z"
}
```

**Error Responses:**
- `401 Unauthorized`: Invalid or expired token
- `400 Bad Request`: Invalid encoded UUID, conversation not found, or access denied

### 3. Create Conversation

**Endpoint:** `POST /api/v1/conversations`

**Description:** Create a new conversation and add participants.

**Request Body:**
```json
{
  "name": "New Project Discussion"
}
```

**Query Parameters:**
- `user_ids` (optional): List of user IDs to add to the conversation

**Response:**
```json
{
  "uuid": "encoded_uuid_here",
  "name": "New Project Discussion",
  "created_by": 1,
  "created_at": "2024-01-15T10:30:00Z",
  "updated_at": "2024-01-15T10:30:00Z"
}
```

**Error Responses:**
- `401 Unauthorized`: Invalid or expired token
- `400 Bad Request`: Invalid conversation name or creation failure

### 4. Delete Conversation

**Endpoint:** `DELETE /api/v1/conversations/{conversation_uuid}`

**Description:** Delete a conversation (only by the creator).

**Path Parameters:**
- `conversation_uuid`: Encoded UUID of the conversation

**Response:**
```json
{
  "success": true,
  "message": "Conversation deleted successfully"
}
```

**Error Responses:**
- `401 Unauthorized`: Invalid or expired token
- `400 Bad Request`: Invalid encoded UUID, conversation not found, or access denied

## Message Endpoints

### 1. Get Messages

**Endpoint:** `GET /api/v1/messages/conversations/{conversation_uuid}`

**Description:** Retrieve messages for a specific conversation with pagination.

**Path Parameters:**
- `conversation_uuid`: Encoded UUID of the conversation

**Query Parameters:**
- `page` (optional): Page number for pagination (default: 1, min: 1)
- `per_page` (optional): Number of items per page (default: 20, min: 1, max: 100)

**Response:**
```json
{
  "messages": [
    {
      "uuid": "encoded_message_uuid",
      "content": "Hello everyone!",
      "sender_id": 1,
      "conversation_id": 1,
      "created_at": "2024-01-15T10:30:00Z",
      "updated_at": "2024-01-15T10:30:00Z"
    }
  ],
  "total": 15,
  "page": 1,
  "per_page": 20,
  "total_pages": 1
}
```

**Error Responses:**
- `401 Unauthorized`: Invalid or expired token
- `400 Bad Request`: Invalid encoded UUID, conversation not found, or access denied

### 2. Create Message

**Endpoint:** `POST /api/v1/messages/conversations/{conversation_uuid}`

**Description:** Create a new message in a conversation.

**Path Parameters:**
- `conversation_uuid`: Encoded UUID of the conversation

**Request Body:**
```json
{
  "content": "Hello everyone!"
}
```

**Response:**
```json
{
  "uuid": "encoded_message_uuid",
  "content": "Hello everyone!",
  "sender_id": 1,
  "conversation_id": 1,
  "created_at": "2024-01-15T10:30:00Z",
  "updated_at": "2024-01-15T10:30:00Z"
}
```

**Error Responses:**
- `401 Unauthorized`: Invalid or expired token
- `400 Bad Request`: Invalid encoded UUID, conversation not found, access denied, or invalid message content

### 3. Update Message

**Endpoint:** `PUT /api/v1/messages/{message_uuid}`

**Description:** Update a message (only by the sender).

**Path Parameters:**
- `message_uuid`: Encoded UUID of the message

**Request Body:**
```json
{
  "content": "Updated message content"
}
```

**Response:**
```json
{
  "uuid": "encoded_message_uuid",
  "content": "Updated message content",
  "sender_id": 1,
  "conversation_id": 1,
  "created_at": "2024-01-15T10:30:00Z",
  "updated_at": "2024-01-15T10:35:00Z"
}
```

**Error Responses:**
- `401 Unauthorized`: Invalid or expired token
- `400 Bad Request`: Invalid encoded UUID, message not found, access denied, or invalid message content

### 4. Delete Message

**Endpoint:** `DELETE /api/v1/messages/{message_uuid}`

**Description:** Delete a message (only by the sender).

**Path Parameters:**
- `message_uuid`: Encoded UUID of the message

**Response:**
```json
{
  "success": true,
  "message": "Message deleted successfully"
}
```

**Error Responses:**
- `401 Unauthorized`: Invalid or expired token
- `400 Bad Request`: Invalid encoded UUID, message not found, or access denied

## Implementation Details

### UUID Decoding Flow

1. **Route Layer**: Receives encoded UUID from API request
2. **UUID Service**: Decodes the UUID using `uuid_service.decode_uuid()`
3. **Error Handling**: If decoding fails, returns `INVALID_ENCODED_UUID` error
4. **Service Layer**: Receives decoded UUID and performs business logic
5. **Repository Layer**: Uses decoded UUID for database queries
6. **Response**: Returns encoded UUIDs in API responses

### Code Example

```python
# Route layer - UUID decoding
try:
    decoded_uuid = uuid_service.decode_uuid(conversation_uuid)
except ValueError:
    error_response = create_error_response(
        ERROR_INVALID_ENCODED_UUID,
        error_id="CONV_GET_003"
    )
    raise HTTPException(status_code=400, detail=error_response)

# Service layer - works with decoded UUID
result = conversation_service.get_conversation_by_uuid(
    conversation_uuid=decoded_uuid,
    user_id=user_info["id"]
)
```

### Error Handling

The system provides comprehensive error handling for UUID-related operations:

- **Invalid Encoded UUID**: Proper error response with error ID for tracking
- **Not Found**: When decoded UUID doesn't match any record
- **Access Denied**: When user doesn't have permission to access the resource
- **Validation Errors**: For invalid input data

## Testing

### Unit Tests

The system includes comprehensive unit tests for:

- UUID decoding in route layer
- Service layer business logic with decoded UUIDs
- Repository layer database operations
- Error handling for invalid UUIDs
- Access control validation

### Integration Tests

Integration tests cover:

- Complete API request/response flow
- UUID encoding/decoding round-trip
- Error response formats
- Authentication and authorization

## Security Considerations

1. **UUID Encoding**: Prevents enumeration attacks and hides internal IDs
2. **Route Layer Decoding**: Centralizes UUID validation and error handling
3. **Service Layer Isolation**: Services work with clean, decoded UUIDs
4. **Error Information**: Provides sufficient error details for debugging without exposing sensitive information
5. **Access Control**: Validates user permissions after UUID decoding 