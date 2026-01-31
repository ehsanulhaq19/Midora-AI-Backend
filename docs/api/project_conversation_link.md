# Project Conversation Link API

## Overview

The Project Conversation Link API provides functionality to link conversations to projects. This allows users to organize and manage conversations within specific projects.

## Endpoint

### Link Conversation to Project

**POST** `/api/v1/projects/{project_uuid}/conversations/{conversation_uuid}/link`

#### Description

Links a conversation to a project. If the conversation is already linked to another project, the existing link is automatically removed before creating the new link.

#### Authentication

Requires HTTP Bearer token authentication. The authenticated user must be:
- The creator of the project
- The creator of the conversation

#### Path Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `project_uuid` | string | Encoded UUID of the project |
| `conversation_uuid` | string | Encoded UUID of the conversation |

#### Headers

```
Authorization: Bearer {token}
```

#### Request Body

No request body required.

#### Response

##### Success Response (200 OK)

```json
{
  "success": true,
  "data": {
    "uuid": "encoded_project_conversation_uuid",
    "created_at": "2024-01-31T10:30:00Z",
    "updated_at": "2024-01-31T10:30:00Z"
  }
}
```

##### Error Response

```json
{
  "success": false,
  "error_type": "ERROR_TYPE",
  "error_message": "Description of the error"
}
```

## Error Handling

### Error Types

| Error Type | HTTP Status | Description |
|-----------|------------|-------------|
| `INVALID_TOKEN` | 401 | Invalid or expired authentication token |
| `PROJECT_NOT_FOUND` | 404 | Project does not exist |
| `PROJECT_ACCESS_DENIED` | 403 | User is not the creator of the project |
| `CONVERSATION_NOT_FOUND` | 404 | Conversation does not exist |
| `CONVERSATION_ACCESS_DENIED` | 403 | User is not the creator of the conversation |
| `INVALID_ENCODED_UUID` | 400 | Invalid encoded UUID format |
| `PROJECT_CONVERSATION_CREATION_FAILED` | 500 | Failed to create the project-conversation link |

## Business Logic

### Link Creation Process

1. **Authentication Verification**: Validates the user's authentication token
2. **UUID Decoding**: Decodes the project and conversation UUIDs
3. **Project Validation**: 
   - Verifies project exists
   - Confirms user is the project creator
4. **Conversation Validation**:
   - Verifies conversation exists
   - Confirms user is the conversation creator
5. **Existing Link Check**: 
   - Returns success if conversation is already linked to the same project
6. **Previous Link Removal**: 
   - If conversation is linked to another project, removes that link
7. **Link Creation**: Creates new project-conversation relationship
8. **Database Commit**: Persists changes to database

### Constraints

- Only the creator of a project can link conversations to it
- Only the creator of a conversation can link it to projects
- A conversation can only belong to one project at a time
- Linking automatically removes any previous project associations

## Usage Examples

### cURL

```bash
curl -X POST \
  "https://api.example.com/api/v1/projects/abc123/conversations/xyz789/link" \
  -H "Authorization: Bearer your_token_here"
```

### JavaScript/Fetch

```javascript
const projectUuid = 'abc123';
const conversationUuid = 'xyz789';

const response = await fetch(
  `/api/v1/projects/${projectUuid}/conversations/${conversationUuid}/link`,
  {
    method: 'POST',
    headers: {
      'Authorization': `Bearer ${token}`
    }
  }
);

const data = await response.json();
if (data.success) {
  console.log('Conversation linked:', data.data);
} else {
  console.error('Error:', data.error_message);
}
```

### Python

```python
import requests

project_uuid = 'abc123'
conversation_uuid = 'xyz789'
token = 'your_token_here'

url = f'https://api.example.com/api/v1/projects/{project_uuid}/conversations/{conversation_uuid}/link'
headers = {
    'Authorization': f'Bearer {token}'
}

response = requests.post(url, headers=headers)
data = response.json()

if data['success']:
    print('Conversation linked:', data['data'])
else:
    print('Error:', data['error_message'])
```

## Implementation Details

### Service Layer

**File**: `app/services/project_conversation_service.py`

The `ProjectConversationService` class handles:
- Authorization checks for project and conversation ownership
- Validation of project and conversation existence
- Management of existing links
- Creation of new project-conversation relationships

### Repository Layer

**File**: `app/repositories/project_conversation_repository.py`

The repository handles all database operations:
- `get_project_conversation()`: Retrieve existing link
- `get_project_conversations_by_conversation_id()`: Get all project links for a conversation
- `create_project_conversation()`: Create new link
- `soft_delete_project_conversation()`: Remove link (soft delete)

### Request Routing

**File**: `app/routes/v1/project_routes.py`

The `link_conversation_to_project()` endpoint:
- Validates authentication
- Decodes UUIDs
- Calls ProjectConversationService
- Returns formatted response

## Testing

### Unit Tests

Test file: `tests/unit/services/test_project_conversation_service.py`

Test scenarios:
- Successful conversation linking
- Authorization failures
- Non-existent project/conversation
- Duplicate link handling
- Previous link removal
- Database transaction handling

### Integration Tests

Test file: `tests/integration/routes/test_project_conversation_routes.py`

Test scenarios:
- Full API endpoint testing
- Authentication validation
- Error response formatting
- Database state verification

## Related Endpoints

- **GET** `/api/v1/projects/{project_uuid}/conversations` - Get all conversations in a project
- **GET** `/api/v1/projects/{project_uuid}` - Get project details
- **GET** `/api/v1/conversations/{conversation_uuid}` - Get conversation details

## Future Enhancements

- Bulk linking of multiple conversations to a project
- Unlink endpoint for removing conversations from projects
- Conversation migration history tracking
- Audit logging for link operations

