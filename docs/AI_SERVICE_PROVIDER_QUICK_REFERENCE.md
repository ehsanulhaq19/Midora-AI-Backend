# AI Service Provider Management - Quick Reference

## Overview

This quick reference provides a summary of AI Service Provider Management APIs for administrators. These endpoints allow managing AI service provider configurations including API keys, system prompts, image paths, and activation status.

## Endpoints Summary

| Endpoint | Method | Purpose | Auth | Returns |
|----------|--------|---------|------|---------|
| `/api/v1/admin/service-providers` | GET | Get all service providers with masked API keys | Admin | List of service providers |
| `/api/v1/admin/service-providers/{encoded_uuid}` | PUT | Update service provider configuration | Admin | Updated service provider |

## Quick API Examples

### Get All Service Providers

```bash
curl -X GET "http://localhost:8000/api/v1/admin/service-providers" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json"
```

**Success Response (200):**
```json
{
  "success": true,
  "data": [
    {
      "uuid": "encoded-uuid",
      "name": "OpenAI",
      "api_key": "sk-****...****abc123",
      "system_prompt": "You are a helpful assistant",
      "image_path": "/images/openai.png",
      "is_active": true,
      "created_at": "2024-01-15T10:30:00Z",
      "updated_at": "2024-01-22T16:00:00Z"
    }
  ]
}
```

### Update API Key

```bash
curl -X PUT "http://localhost:8000/api/v1/admin/service-providers/encoded-uuid" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "api_key": "new-api-key-value"
  }'
```

### Update System Prompt

```bash
curl -X PUT "http://localhost:8000/api/v1/admin/service-providers/encoded-uuid" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "system_prompt": "Updated system prompt with custom instructions"
  }'
```

### Toggle Active Status

```bash
curl -X PUT "http://localhost:8000/api/v1/admin/service-providers/encoded-uuid" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "is_active": false
  }'
```

### Update Multiple Fields

```bash
curl -X PUT "http://localhost:8000/api/v1/admin/service-providers/encoded-uuid" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "api_key": "new-key",
    "system_prompt": "Updated prompt",
    "is_active": true
  }'
```

## JavaScript/TypeScript Client

```typescript
import { aiServiceProviderApi } from './api/ai-service-providers';

// Get all providers
const result = await aiServiceProviderApi.getAll();
const providers = result.data;

// Update a provider
await aiServiceProviderApi.update('encoded-uuid', {
  api_key: 'new-key',
  system_prompt: 'New prompt',
  is_active: true
});
```

## Data Fields

### Service Provider Object

| Field | Type | Description |
|-------|------|-------------|
| uuid | string | Encoded unique identifier |
| name | string | Provider name (OpenAI, Anthropic, etc.) |
| api_key | string | Masked API key (first 4 + *** + last 6 chars) |
| system_prompt | string \| null | Custom system prompt (max 4000 chars) |
| image_path | string \| null | Path to provider logo/image |
| is_active | boolean | Whether provider is enabled |
| created_at | string | Creation timestamp (ISO 8601) |
| updated_at | string | Last update timestamp (ISO 8601) |

### Update Payload

```json
{
  "api_key": "optional-new-api-key",
  "system_prompt": "optional-new-prompt-max-4000-chars",
  "is_active": true
}
```

**All fields are optional.** Only include fields you want to update.

## Error Codes

| Code | Status | Meaning |
|------|--------|---------|
| UNAUTHENTICATED | 401 | Missing or invalid token |
| ADMIN_ACCESS_REQUIRED | 403 | User is not admin |
| INVALID_ENCODED_UUID | 400 | Invalid UUID format |
| AI_SERVICE_PROVIDER_NOT_FOUND | 404 | Provider doesn't exist |
| INTERNAL_SERVER_ERROR | 500 | Server error |

## Validation Rules

- **System Prompt:** Max 4000 characters
- **API Key:** Cannot be empty if provided
- **UUID:** Must be properly encoded
- **Status:** Boolean value (true/false)

## Admin Interface

The test app includes a user-friendly admin interface for managing providers:

**URL:** `http://localhost:3000/dashboard/ai-service-providers`

**Features:**
- Table view of all providers
- Masked API key display
- System prompt preview
- Active/inactive status badge
- Edit button for each provider
- Modal for updating configuration

## Startup Command

The system automatically seeds image paths on startup:

```python
from app.commands.startup.seed_ai_service_provider_image_path import seed_ai_service_provider_image_paths_command

seed_ai_service_provider_image_paths_command()
```

This adds logos for:
- OpenAI: `/images/openai-logo.png`
- Anthropic: `/images/anthropic-logo.png`
- Google: `/images/google-logo.png`
- Cohere: `/images/cohere-logo.png`
- Mistral: `/images/mistral-logo.png`
- Meta: `/images/meta-logo.png`
- Local LLM: `/images/local-llm-logo.png`

## Model Information

**Database Table:** `ai_service_providers`

**Fields:**
```sql
CREATE TABLE ai_service_providers (
  id INT PRIMARY KEY,
  uuid VARCHAR(36) UNIQUE,
  name VARCHAR UNIQUE NOT NULL,
  api_key VARCHAR NOT NULL,
  system_prompt TEXT,
  image_path VARCHAR,
  is_active BOOLEAN DEFAULT TRUE,
  created_at TIMESTAMP,
  updated_at TIMESTAMP
);
```

## Security Notes

1. **API Keys are Masked:** Responses show only first 4 and last 6 characters
2. **Admin-Only Access:** All endpoints require admin authentication
3. **Input Validation:** System prompts limited to 4000 characters
4. **Error Messages:** Non-sensitive error messages for security

## Related Documentation

- [Full API Documentation](./AI_SERVICE_PROVIDER_MANAGEMENT_API.md)
- [Authentication Guide](./AUTHENTICATION_API.md)
- [Admin User Management](./ADMIN_USER_CREATION.md)

## Testing

### Unit Tests
```bash
pytest test/unit/test_ai_service_provider_admin_api.py -v
```

### Feature Tests
```bash
pytest test/feature/test_ai_service_provider_feature.py -v
```

### Run All Tests
```bash
pytest test/ -v --tb=short
```

## Common Tasks

### How to Update a Provider's API Key

1. Get the encoded UUID from GET `/admin/service-providers`
2. Call PUT `/admin/service-providers/{encoded_uuid}` with new api_key
3. Verify response contains updated key (masked)

### How to Add a System Prompt

1. Call PUT `/admin/service-providers/{encoded_uuid}`
2. Include `system_prompt` field with instructions
3. Max 4000 characters
4. Can include multiline instructions

### How to Disable a Provider

1. Call PUT `/admin/service-providers/{encoded_uuid}`
2. Set `is_active` to `false`
3. Provider becomes inactive for new requests

### How to Add Provider Logo

The image path is automatically set during startup. To manually update:
1. Call PUT `/admin/service-providers/{encoded_uuid}`
2. Include `image_path` field with path to image
3. Image should be in public directory

## Troubleshooting

### 401 Unauthorized
- Verify token is valid and not expired
- Check Authorization header format: `Bearer {token}`

### 403 Access Denied
- Verify user has admin role
- Check authentication status

### 404 Provider Not Found
- Verify encoded UUID is correct
- Check provider exists in database

### Validation Error
- System prompt exceeds 4000 characters?
- API key is empty?
- Check error message for details

## Version History

### v1.0 (Current)
- GET /admin/service-providers
- PUT /admin/service-providers/{encoded_uuid}
- System prompt field (max 4000 chars)
- Image path field
- Active status field
- API key masking

## Support

For detailed API documentation, see [AI_SERVICE_PROVIDER_MANAGEMENT_API.md](./AI_SERVICE_PROVIDER_MANAGEMENT_API.md)

For issues or questions, refer to the full documentation or check error messages for guidance.

