# API Keys Migration to Database

## Overview
API keys for all AI providers (OpenAI, Claude, Gemini, DeepSeek) have been migrated from environment variables to database management through the `AiServiceProvider` model.

## Changes Made

### 1. Configuration (`app/core/config.py`)
**Removed:**
- `OPENAI_API_KEY` environment variable
- `ANTHROPIC_API_KEY` environment variable
- `GOOGLE_API_KEY` environment variable
- `DEEPSEEK_API_KEY` environment variable
- Properties: `openai_api_key`, `anthropic_api_key`, `google_api_key`, `deepseek_api_key`

**Impact:** Settings class no longer manages AI provider API keys

### 2. LLM Service (`app/services/llm_service.py`)
**Changes:**
- Removed: `from app.core.config import settings`
- Updated `_setup_clients()` to exclusively use `AIProviderKeyService`
- Added logging warnings when database service is unavailable
- Removed fallback to environment variable settings
- Added logger import for better diagnostics

**Key Method:**
```python
def _setup_clients(self):
    """Setup API clients for each provider using database API keys"""
    
    # Get API keys from database
    if not self.provider_key_service:
        logger.warning("AIProviderKeyService not initialized...")
        return
    
    db_keys = self.provider_key_service.get_all_provider_keys()
    
    if not db_keys:
        logger.warning("No API keys found in database...")
        return
    
    # Setup clients using db_keys only
```

### 3. Documentation Updates

#### `AI_ROUTING_IMPLEMENTATION_SUMMARY.html`
- Replaced "Environment Variables Required" section with "Database Configuration"
- Added reference to admin API endpoints for key management

#### `AI_ROUTING_SERVICE_API.html`
- Updated from environment variables to database configuration
- Referenced admin endpoints for key management

#### `SIMPLE_AI_APIS_README.html`
- Removed environment variable setup instructions
- Added database configuration approach

### 4. Test Updates

#### `test_ai_routing.py`
- Updated entry point message to inform about database-based key management
- Removed environment variable validation

#### `test_ai_services_llm_integration.py`
- Updated `mock_settings` fixture to not include API keys
- Settings no longer need to be mocked with API keys

#### `test_llm_service.py`
- Updated `mock_settings` fixture
- Removed `test_init_setup_llm_config` verification of individual keys
- Removed `test_generate_content_no_api_key` test (no longer applicable)

## API Management

### Admin Endpoints for Key Management
```bash
# Get all service providers with keys
GET /api/v1/admin/service-providers

# Update service provider API key and settings
PUT /api/v1/admin/service-providers/{encoded_uuid}
{
    "api_key": "new-api-key",
    "system_prompt": "optional-system-prompt",
    "is_active": true
}
```

## Benefits

✅ **Runtime Configuration** - Change API keys without redeployment  
✅ **Database-Driven** - Centralized key management  
✅ **No Environment Leakage** - Keys not exposed in environment  
✅ **Multi-Instance Support** - Different keys per environment  
✅ **Audit Trail** - Database records of key changes  
✅ **Security** - API keys only in database, never in config files  

## Migration Steps

1. Remove environment variables from `.env` file:
   - `OPENAI_API_KEY`
   - `ANTHROPIC_API_KEY`
   - `GOOGLE_API_KEY`
   - `DEEPSEEK_API_KEY`

2. Add AI service providers via API:
   ```bash
   POST /api/v1/admin/service-providers
   {
       "name": "OpenAI",
       "api_key": "sk-...",
       "system_prompt": "optional",
       "is_active": true
   }
   ```

3. Verify providers are active:
   ```bash
   GET /api/v1/admin/service-providers
   ```

## Backward Compatibility

⚠️ **Breaking Change:** Code that relied on `settings.openai_api_key` will fail.

**Update required for:**
- Any code importing API keys from `app.core.config.settings`
- Test mocks that set `mock_settings.openai_api_key`

## Troubleshooting

If providers are not loading:
1. Check `AIProviderKeyService` has database session
2. Verify providers exist in database with `is_active = true`
3. Check database logs for SQL errors
4. Enable debug logging to see key retrieval attempts

```python
# Enable debug logging
import logging
logging.getLogger("app.services.ai_provider_key_service").setLevel(logging.DEBUG)
```

## Future Enhancements

- [ ] Key rotation policies
- [ ] Encryption at rest for database keys
- [ ] Audit logging for key access
- [ ] Rate limiting per provider
- [ ] Provider-specific rate limits

