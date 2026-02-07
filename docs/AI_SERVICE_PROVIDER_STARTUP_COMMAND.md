# AI Service Provider Startup Command

## Overview

The AI Service Provider Image Path Seeding command automatically assigns image paths to all AI service providers during application startup. This ensures that providers have visual identifiers (logos) in the admin interface.

## Command Details

### Location

**File:** `app/commands/startup/seed_ai_service_provider_image_path.py`

**Function:** `seed_ai_service_provider_image_paths_command()`

### Purpose

- Automatically seed image paths for existing AI service providers
- Assign provider-specific logos based on provider names
- Run during application startup before admin operations
- Handle errors gracefully without blocking application start

## How It Works

### Execution Flow

```
Application Startup
    ↓
run_startup_commands()
    ↓
seed_ai_service_provider_image_paths_command()
    ↓
Create AiServiceProviderImagePathSeeder instance
    ↓
Get all existing providers from database
    ↓
For each provider:
    - Check if provider has image_path set
    - If not, look up image path from mapping
    - Update provider with image path
    ↓
Log results and completion status
```

### Image Path Mappings

The command uses predefined mappings for common AI providers:

| Provider Name | Image Path |
|---------------|-----------|
| OpenAI | /images/openai-logo.png |
| Anthropic | /images/anthropic-logo.png |
| Google | /images/google-logo.png |
| Cohere | /images/cohere-logo.png |
| Mistral | /images/mistral-logo.png |
| Meta | /images/meta-logo.png |
| Local LLM | /images/local-llm-logo.png |

**To add more providers:**

Edit `PROVIDER_IMAGE_PATHS` constant in `seed_ai_service_provider_image_path.py`:

```python
PROVIDER_IMAGE_PATHS = {
    "OpenAI": "/images/openai-logo.png",
    "YourProvider": "/images/your-logo.png",  # Add new mapping
}
```

## Integration with Startup Flow

### File: `app/commands/startup/run_startup_commands.py`

The command is integrated into the main startup sequence:

```python
from app.commands.startup.seed_ai_service_provider_image_path import seed_ai_service_provider_image_paths_command

def run_startup_commands():
    logger.info("Starting application startup commands...")
    
    check_migration_status()
    run_migrations_command()
    create_bot_user_command()
    create_admin_user_startup()
    seed_ai_models_data_command()
    seed_ai_service_provider_image_paths_command()  # <-- HERE
    seed_query_category_data_command()
    seed_subscription_plans_data_command()
```

### Execution Order

1. **Run Migrations** - Database schema setup
2. **Create Bot User** - System bot for operations
3. **Create Admin User** - Initial admin account
4. **Seed AI Models** - AI models and service providers created
5. **Seed Image Paths** - (THIS COMMAND) Assign logos to providers
6. **Seed Categories** - Query categories
7. **Seed Plans** - Subscription plans

**Important:** This command runs AFTER `seed_ai_models_data_command()` which creates the service providers.

## Command Implementation

### Main Function

```python
def seed_ai_service_provider_image_paths_command():
    """
    Seed image paths for all existing AI service providers on application startup.
    This command should be called during application initialization.
    """
    try:
        db = SessionLocal()
        seeder = AiServiceProviderImagePathSeeder(db)
        
        result = seeder.seed_image_paths()
        
        if result.get("success"):
            data = result.get("data", {})
            logger.info(f"AI service provider image paths seeding: {result.get('message')}")
            logger.info(f"Updated {data.get('providers_updated', 0)} service providers with image paths")
        else:
            logger.error(f"AI service provider image paths seeding failed: ...")
```

### Seeder Class

```python
class AiServiceProviderImagePathSeeder:
    def __init__(self, db: Session):
        self.db = db
        self.provider_service = AiServiceProviderService(db)
        self.provider_repo = AiServiceProviderRepository(db)

    def seed_image_paths(self) -> Dict[str, Any]:
        # Get all existing providers
        # For each provider:
        #   - If no image_path, look up from mapping
        #   - Update provider with image path
        # Return results
```

## Logging Output

When the command runs successfully, you'll see logs like:

```
INFO:app.commands.startup.seed_ai_service_provider_image_path:AI service provider image paths seeding: AI service provider image paths seeded successfully. Updated 7 providers.
INFO:app.commands.startup.seed_ai_service_provider_image_path:Updated 7 service providers with image paths
INFO:app.commands.startup.seed_ai_service_provider_image_path:Updated provider 'OpenAI' with image path: /images/openai-logo.png
INFO:app.commands.startup.seed_ai_service_provider_image_path:Updated provider 'Anthropic' with image path: /images/anthropic-logo.png
```

## Error Handling

### Graceful Error Handling

The command handles errors gracefully to avoid blocking application startup:

```python
try:
    # Seeding logic
except Exception as e:
    logger.error(f"Error during AI service provider image paths seeding: {e}")
finally:
    db.close()  # Always close database connection
```

### Individual Provider Errors

If updating a specific provider fails:

```
WARNING:app.commands.startup.seed_ai_service_provider_image_path:Failed to update image path for provider 'OpenAI': [error details]
```

The command continues processing other providers.

### Error Results

If errors occur, results include:

```python
{
    "success": True,  # Still True if some succeeded
    "data": {
        "providers_updated": 6,  # Number successfully updated
        "errors": [
            "Update failed for Provider1: ...",
            "Error processing Provider2: ..."
        ]
    },
    "message": "AI service provider image paths seeding completed with 1 errors"
}
```

## Idempotency

The command is **idempotent** - safe to run multiple times:

1. Only updates providers that don't already have `image_path` set
2. Providers with existing `image_path` are skipped
3. Re-running the command won't duplicate or overwrite existing paths

```python
if not provider.image_path and image_path:  # Only if not already set
    # Update provider
```

## Manual Execution

You can manually run the command outside of startup:

```python
from app.commands.startup.seed_ai_service_provider_image_path import seed_ai_service_provider_image_paths_command

seed_ai_service_provider_image_paths_command()
```

Or via CLI:

```bash
python -c "from app.commands.startup.seed_ai_service_provider_image_path import seed_ai_service_provider_image_paths_command; seed_ai_service_provider_image_paths_command()"
```

## Configuration Options

### Adding Custom Image Paths

Edit the `PROVIDER_IMAGE_PATHS` dictionary:

```python
PROVIDER_IMAGE_PATHS = {
    "OpenAI": "/images/openai-logo.png",
    "Anthropic": "/images/anthropic-logo.png",
    # Add your custom providers here
    "MyCustomProvider": "/images/custom-logo.png",
}
```

### Custom Logo Locations

Logos should be placed in:

- **Static files:** `app/static/logo/`
- **Public files:** `public/images/`

Then reference them in mappings:

```python
"MyProvider": "/images/my-provider-logo.png"  # Served from public/
```

## Dependencies

The command uses:

```python
from app.core.database import SessionLocal
from app.services.ai_service_provider_service import AiServiceProviderService
from app.repositories.ai_service_provider_repository import AiServiceProviderRepository
from app.schemas.ai_service_provider import AiServiceProviderUpdate
from app.services.uuid_service import UUIDService
```

## Database Considerations

### Updated Fields

The command updates the `image_path` field on the `ai_service_providers` table:

```sql
UPDATE ai_service_providers 
SET image_path = '/images/openai-logo.png'
WHERE name = 'OpenAI' AND image_path IS NULL;
```

### Timestamps

The `updated_at` field is automatically updated by the database when records are modified.

## Performance

- **Execution Time:** Typically < 100ms for 7 standard providers
- **Database Queries:** One SELECT + multiple UPDATEs (one per provider)
- **Memory Usage:** Minimal, processes providers sequentially
- **Blocking:** No blocking of application startup

## Testing

To test the command locally:

```python
# Create test database with providers
# Run command
python -c "from app.commands.startup.seed_ai_service_provider_image_path import seed_ai_service_provider_image_paths_command; seed_ai_service_provider_image_paths_command()"
# Verify in database
```

## Troubleshooting

### Command not running on startup?
- Check that `run_startup_commands()` is called in application initialization
- Verify function is imported in `run_startup_commands.py`
- Check logs for error messages

### Image paths not updating?
- Verify providers exist in database (check after `seed_ai_models_data_command()`)
- Check that provider names match mappings exactly (case-sensitive)
- Verify `image_path` field is NULL for providers to update

### Database connection errors?
- Ensure database is available during startup
- Check database credentials
- Verify migrations have completed

## Best Practices

1. **Run in order:** Always run as part of full startup sequence
2. **Use consistent paths:** Keep image paths consistent with your file structure
3. **Add new providers:** Update `PROVIDER_IMAGE_PATHS` when adding new providers
4. **Monitor logs:** Check startup logs for image path seeding status
5. **Keep images:** Ensure image files exist in specified paths

## Future Enhancements

1. Load provider image mappings from configuration file
2. Support downloading images from remote URLs
3. Validate image files exist before updating
4. Support image caching
5. Automatic image resizing for consistency

## Related Documentation

- [AI Service Provider Management API](./AI_SERVICE_PROVIDER_MANAGEMENT_API.md)
- [AI Service Provider Quick Reference](./AI_SERVICE_PROVIDER_QUICK_REFERENCE.md)
- [Implementation Summary](./AI_SERVICE_PROVIDER_IMPLEMENTATION_SUMMARY.md)

## Summary

The AI Service Provider Image Path Seeding command is a crucial part of the application startup process that ensures all service providers have visual identifiers. It's:

- ✅ Automatic and hands-free
- ✅ Safe and idempotent
- ✅ Error-tolerant
- ✅ Fast and efficient
- ✅ Easily customizable
- ✅ Well-integrated with startup sequence

