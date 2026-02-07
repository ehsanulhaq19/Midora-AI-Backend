# AI Service Provider Management API

## Overview

This documentation covers the AI Service Provider Management APIs that allow administrators to manage AI service provider configurations, including their API keys, system prompts, image paths, and activation status.

**Base Path:** `/api/v1/admin`

**Authentication:** All endpoints require Bearer token authentication with admin access level.

## Table of Contents

- [Endpoints](#endpoints)
- [Data Models](#data-models)
- [Response Formats](#response-formats)
- [Error Handling](#error-handling)
- [Usage Examples](#usage-examples)

## Endpoints

### 1. Get All Service Providers

Retrieve all AI service providers with masked API keys and their configurations.

**Endpoint:** `GET /admin/service-providers`

**Authentication:** Required (Admin only)

**Request Headers:**
```
Authorization: Bearer {access_token}
Content-Type: application/json
```

**Request Parameters:** None

**Response:** `200 OK`
```json
{
  "success": true,
  "data": [
    {
      "uuid": "encoded-uuid-string",
      "name": "OpenAI",
      "api_key": "sk-****...****abc123",
      "system_prompt": "You are a helpful assistant...",
      "image_path": "/images/openai-logo.png",
      "is_active": true,
      "created_at": "2024-01-15T10:30:00Z",
      "updated_at": "2024-01-20T14:45:00Z"
    },
    {
      "uuid": "another-encoded-uuid",
      "name": "Anthropic",
      "api_key": "sk-****...****def456",
      "system_prompt": null,
      "image_path": "/images/anthropic-logo.png",
      "is_active": true,
      "created_at": "2024-01-15T10:35:00Z",
      "updated_at": "2024-01-19T09:20:00Z"
    }
  ]
}
```

**Error Responses:**

| Status | Error Type | Message |
|--------|-----------|---------|
| 401 | UNAUTHENTICATED | Authentication required. Please log in to continue. |
| 403 | ADMIN_ACCESS_REQUIRED | Admin access is required to view service providers. |
| 500 | INTERNAL_SERVER_ERROR | Failed to retrieve service providers. Please try again later. |

### 2. Update Service Provider

Update AI service provider configuration including API key, system prompt, and activation status.

**Endpoint:** `PUT /admin/service-providers/{encoded_uuid}`

**Authentication:** Required (Admin only)

**Path Parameters:**
- `encoded_uuid` (string, required): Encoded UUID of the service provider

**Request Headers:**
```
Authorization: Bearer {access_token}
Content-Type: application/json
```

**Request Body:**
```json
{
  "api_key": "new-api-key-value",
  "system_prompt": "Updated system prompt...",
  "is_active": true
}
```

**Field Specifications:**
- `api_key` (string, optional): New API key for the service provider. If provided, replaces the existing key.
- `system_prompt` (string, optional): Custom system prompt. Maximum 4000 characters. If provided, replaces the existing prompt.
- `is_active` (boolean, optional): Enable or disable the service provider. If provided, updates the status.

**Note:** All fields are optional. Only the fields provided in the request will be updated.

**Response:** `200 OK`
```json
{
  "success": true,
  "data": {
    "uuid": "encoded-uuid-string",
    "name": "OpenAI",
    "api_key": "sk-****...****new123",
    "system_prompt": "Updated system prompt...",
    "image_path": "/images/openai-logo.png",
    "is_active": true,
    "created_at": "2024-01-15T10:30:00Z",
    "updated_at": "2024-01-22T16:00:00Z"
  }
}
```

**Error Responses:**

| Status | Error Type | Message |
|--------|-----------|---------|
| 400 | INVALID_ENCODED_UUID | Invalid encoded UUID provided. |
| 400 | VALIDATION_ERROR | System prompt must not exceed 4000 characters |
| 401 | UNAUTHENTICATED | Authentication required. Please log in to continue. |
| 403 | ADMIN_ACCESS_REQUIRED | Admin access is required to update service providers. |
| 404 | AI_SERVICE_PROVIDER_NOT_FOUND | AI service provider not found. |
| 500 | INTERNAL_SERVER_ERROR | Failed to update service provider. Please try again later. |

## Data Models

### AiServiceProvider

**Fields:**
| Field | Type | Description | Example |
|-------|------|-------------|---------|
| uuid | string | Encoded unique identifier for the provider | "ZW5jb2Rpbmdz..." |
| name | string | Name of the AI service provider | "OpenAI" |
| api_key | string | Masked API key (first 4 + asterisks + last 6 characters) | "sk-****...****abc123" |
| system_prompt | string \| null | System prompt instructions for the provider | "You are a helpful assistant..." |
| image_path | string \| null | Path to provider's logo/image | "/images/openai-logo.png" |
| is_active | boolean | Whether the provider is active | true |
| created_at | string (ISO 8601) | Creation timestamp | "2024-01-15T10:30:00Z" |
| updated_at | string (ISO 8601) | Last update timestamp | "2024-01-22T16:00:00Z" |

### UpdateServiceProviderPayload

**Fields:**
| Field | Type | Required | Constraints | Description |
|-------|------|----------|-------------|-------------|
| api_key | string | No | - | New API key value |
| system_prompt | string | No | Max 4000 chars | Custom system prompt |
| is_active | boolean | No | - | Activation status |

## Response Formats

### Success Response

All successful responses follow this structure:

```json
{
  "success": true,
  "data": {
    // Response data specific to the endpoint
  }
}
```

### Error Response

All error responses follow this structure:

```json
{
  "success": false,
  "error_type": "ERROR_CODE_TYPE",
  "error_message": "Human readable error message"
}
```

## Error Handling

### Common Error Types

| Error Type | Status | Description |
|-----------|--------|-------------|
| UNAUTHENTICATED | 401 | User is not authenticated or token is invalid |
| ADMIN_ACCESS_REQUIRED | 403 | User is authenticated but does not have admin privileges |
| INVALID_ENCODED_UUID | 400 | The provided encoded UUID is invalid or malformed |
| AI_SERVICE_PROVIDER_NOT_FOUND | 404 | Service provider with the given UUID does not exist |
| INTERNAL_SERVER_ERROR | 500 | Unexpected server error |

### Validation Errors

- **System Prompt Length:** Maximum 4000 characters
- **API Key:** Cannot be empty if provided
- **UUID Format:** Must be a valid encoded UUID

## Usage Examples

### Example 1: Get All Service Providers

```bash
curl -X GET "http://localhost:8000/api/v1/admin/service-providers" \
  -H "Authorization: Bearer your-token-here" \
  -H "Content-Type: application/json"
```

### Example 2: Update Service Provider API Key

```bash
curl -X PUT "http://localhost:8000/api/v1/admin/service-providers/encoded-uuid" \
  -H "Authorization: Bearer your-token-here" \
  -H "Content-Type: application/json" \
  -d '{
    "api_key": "new-api-key-value"
  }'
```

### Example 3: Update Service Provider System Prompt

```bash
curl -X PUT "http://localhost:8000/api/v1/admin/service-providers/encoded-uuid" \
  -H "Authorization: Bearer your-token-here" \
  -H "Content-Type: application/json" \
  -d '{
    "system_prompt": "You are an expert in machine learning and provide detailed explanations."
  }'
```

### Example 4: Disable Service Provider

```bash
curl -X PUT "http://localhost:8000/api/v1/admin/service-providers/encoded-uuid" \
  -H "Authorization: Bearer your-token-here" \
  -H "Content-Type: application/json" \
  -d '{
    "is_active": false
  }'
```

### Example 5: Update Multiple Fields

```bash
curl -X PUT "http://localhost:8000/api/v1/admin/service-providers/encoded-uuid" \
  -H "Authorization: Bearer your-token-here" \
  -H "Content-Type: application/json" \
  -d '{
    "api_key": "new-api-key",
    "system_prompt": "Updated system prompt",
    "is_active": true
  }'
```

## JavaScript/TypeScript Client

The test app includes a TypeScript API client for easy integration:

```typescript
import { aiServiceProviderApi } from './api/ai-service-providers';

// Get all providers
const { data: providers } = await aiServiceProviderApi.getAll();

// Update a provider
const result = await aiServiceProviderApi.update('encoded-uuid', {
  api_key: 'new-key',
  system_prompt: 'New prompt',
  is_active: true
});
```

## Startup Command

The system includes an automatic startup command that seeds image paths for all AI service providers:

**Command:** `seed_ai_service_provider_image_paths_command()`

**Location:** `app/commands/startup/seed_ai_service_provider_image_path.py`

**Purpose:** Automatically assigns image paths to service providers based on provider names during application initialization.

**Provider Image Mappings:**
| Provider | Image Path |
|----------|-----------|
| OpenAI | /images/openai-logo.png |
| Anthropic | /images/anthropic-logo.png |
| Google | /images/google-logo.png |
| Cohere | /images/cohere-logo.png |
| Mistral | /images/mistral-logo.png |
| Meta | /images/meta-logo.png |
| Local LLM | /images/local-llm-logo.png |

## Admin Interface

The admin test app provides a user-friendly interface for managing service providers:

**Location:** `test-app/src/pages/AiServiceProviders.tsx`

**Features:**
- View all service providers in a table
- See masked API keys for security
- View current system prompts (truncated)
- Check provider activation status
- Edit providers with a modal form
- Real-time form validation

**Edit Modal Features:**
- Update API key (password input for security)
- Edit system prompt with character counter (max 4000)
- Toggle active status
- Read-only provider name display
- Form validation and error handling

## Deployment Notes

1. **Database Migration:** The model updates include new fields (system_prompt, image_path, is_active). Ensure your database schema is updated.

2. **Startup Command:** The startup command automatically runs during application initialization to seed image paths.

3. **Authentication:** All admin endpoints require admin-level access. Verify user roles before accessing these endpoints.

4. **API Key Security:** API keys are masked in responses showing only first 4 and last 6 characters. Original keys are never exposed in API responses.

5. **Character Limits:** System prompts are limited to 4000 characters. Validate on both frontend and backend.

## Related Documentation

- [Authentication API](./AUTHENTICATION_API.md)
- [Error Handling Guide](./error_handling.md)
- [Admin User Management](./ADMIN_USER_CREATION.md)

