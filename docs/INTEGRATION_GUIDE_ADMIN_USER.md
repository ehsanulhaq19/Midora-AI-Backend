# Integration Guide: Admin User Creation Command

## Quick Start

### 1. Using from Command Line

```bash
cd /path/to/midora.ai-backend
python cli.py create_admin_user admin@midora.ai "SecurePassword123"
```

### 2. Using Programmatically

```python
from app.commands.create_admin_user import create_admin_user

result = create_admin_user("admin@midora.ai", "SecurePassword123")
if result["success"]:
    print(f"Created admin: {result['data']['email']}")
```

### 3. Using in Startup Script

Add to your application initialization:

```python
# In app/main.py or startup sequence
from app.commands.create_admin_user import create_admin_user
import os

async def lifespan(app: FastAPI):
    """Application lifespan with initialization."""
    # Startup
    admin_email = os.getenv("INITIAL_ADMIN_EMAIL", "admin@midora.ai")
    admin_password = os.getenv("INITIAL_ADMIN_PASSWORD")
    
    if admin_password:
        result = create_admin_user(admin_email, admin_password)
        if result["success"]:
            print(f"✓ Initial admin user created: {admin_email}")
        elif result["error_type"] == "EMAIL_ALREADY_REGISTERED":
            print(f"✓ Admin user already exists: {admin_email}")
        else:
            print(f"✗ Failed to create admin user: {result['error_message']}")
    
    yield
    # Shutdown
    
app = FastAPI(lifespan=lifespan)
```

## Step-by-Step Integration

### Step 1: Verify Command File

Ensure the command file exists:

```bash
ls -la app/commands/create_admin_user.py
# Expected output: -rw-r--r-- ... create_admin_user.py
```

### Step 2: Verify Dependencies

The command uses these components, ensure they exist:

```python
# Verify imports work
python -c "from app.commands.create_admin_user import create_admin_user; print('✓ Import successful')"
```

### Step 3: Update User Repository (Already Done)

The `update_user_profile` method has been updated to support `is_active` and `is_verified` parameters.

**Verify the update:**

```bash
grep -A 5 "def update_user_profile" app/repositories/user_repository.py | grep -E "(is_active|is_verified)"
# Should show the parameters exist
```

### Step 4: Run Tests

```bash
# Run only admin user creation tests
pytest test/unit/test_create_admin_user_command.py -v

# Run with coverage
pytest test/unit/test_create_admin_user_command.py -v --cov=app.commands.create_admin_user
```

### Step 5: Integration Testing

Create a test script:

```python
# test_admin_creation_integration.py
import os
import sys
sys.path.insert(0, os.path.dirname(__file__))

from app.commands.create_admin_user import create_admin_user

def test_admin_creation():
    """Integration test for admin user creation."""
    test_email = "integration-test-admin@midora.ai"
    test_password = "IntegrationTest123"
    
    result = create_admin_user(test_email, test_password)
    
    print(f"Test Result: {result['success']}")
    if result["success"]:
        print(f"✓ Admin user created successfully")
        print(f"  Email: {result['data']['email']}")
        print(f"  UUID: {result['data']['uuid']}")
        print(f"  Is Active: {result['data']['is_active']}")
        print(f"  Is Verified: {result['data']['is_verified']}")
    else:
        print(f"✗ Error: {result['error_message']}")
    
    return result["success"]

if __name__ == "__main__":
    success = test_admin_creation()
    sys.exit(0 if success else 1)
```

Run the integration test:

```bash
python test_admin_creation_integration.py
```

## Environment Configuration

### Development Environment

Create `.env.local`:

```bash
# Optional: Specify initial admin credentials
INITIAL_ADMIN_EMAIL=admin@localhost.midora.ai
INITIAL_ADMIN_PASSWORD=DevelopmentPassword123

# Database configuration
DATABASE_URL=postgresql://user:password@localhost:5432/midora_dev
```

### Production Environment

Set environment variables:

```bash
export INITIAL_ADMIN_EMAIL=admin@midora.ai
export INITIAL_ADMIN_PASSWORD=$(openssl rand -base64 24)  # Generate strong password
```

## Docker Integration

### Adding to Dockerfile

If using Docker, add to your entrypoint script:

```dockerfile
# In Dockerfile
RUN echo '#!/bin/bash\n\
set -e\n\
# Run migrations\n\
python run_migrations.py\n\
# Create initial admin if configured\n\
if [ -n "$INITIAL_ADMIN_EMAIL" ] && [ -n "$INITIAL_ADMIN_PASSWORD" ]; then\n\
    python cli.py create_admin_user "$INITIAL_ADMIN_EMAIL" "$INITIAL_ADMIN_PASSWORD"\n\
fi\n\
# Start application\n\
uvicorn app.main:app --host 0.0.0.0 --port 8000\n\
' > /entrypoint.sh && chmod +x /entrypoint.sh

ENTRYPOINT ["/entrypoint.sh"]
```

### Docker Compose

Update `docker-compose.yml`:

```yaml
services:
  backend:
    image: midora-backend:latest
    environment:
      - DATABASE_URL=postgresql://postgres:password@db:5432/midora
      - INITIAL_ADMIN_EMAIL=admin@midora.ai
      - INITIAL_ADMIN_PASSWORD=GeneratedPassword123
    depends_on:
      - db
    command: >
      sh -c "python run_migrations.py && 
             python cli.py create_admin_user ${INITIAL_ADMIN_EMAIL} ${INITIAL_ADMIN_PASSWORD} && 
             uvicorn app.main:app --host 0.0.0.0 --port 8000"
```

## API Endpoint Integration (Optional)

If you want to expose this as an API endpoint (restricted to authenticated admin users):

```python
# In app/routes/v1/admin.py (create if doesn't exist)
from fastapi import APIRouter, Depends
from app.dependencies import get_admin_user
from app.schemas.user import UserCreate, UserResponse
from app.commands.create_admin_user import create_admin_user
from app.utils.response_handler import handle_service_response

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])

@router.post("/users/admin", response_model=dict)
async def create_admin_user_endpoint(
    user_data: UserCreate,
    current_user: dict = Depends(get_admin_user)
):
    """
    Create a new admin user (admin only).
    
    Requires:
    - Current user must be an admin
    - Valid email and password
    """
    result = create_admin_user(user_data.email, user_data.password)
    return handle_service_response(result)
```

## Error Handling Integration

### Logging

Add logging to track admin user creation:

```python
# In app/commands/create_admin_user.py, before return statements
import logging

logger = logging.getLogger(__name__)

# In create_admin_user function:
if result["success"]:
    logger.info(f"Admin user created: {result['data']['email']}", 
                extra={"user_uuid": result['data']['uuid']})
else:
    logger.error(f"Admin user creation failed: {result['error_message']}", 
                 extra={"error_id": result['error_id']})
```

### Exception Handling

The command handles exceptions internally and returns error responses. No additional error handling needed at call site unless custom handling is required.

## Monitoring and Metrics

### Success Metrics

Track successful admin user creations:

```python
# Add to your monitoring system
successful_creation = result["success"]
creation_timestamp = result["data"].get("created_at")
user_uuid = result["data"].get("uuid")
```

### Error Metrics

Track failure reasons:

```python
if not result["success"]:
    error_type = result["error_type"]
    error_id = result["error_id"]
    # Report to your error tracking service (e.g., Sentry)
    track_error(error_type=error_type, error_id=error_id)
```

## Deployment Checklist

- [ ] Command file is in `app/commands/create_admin_user.py`
- [ ] Tests pass: `pytest test/unit/test_create_admin_user_command.py -v`
- [ ] Repository updated to support `is_active` and `is_verified` parameters
- [ ] Documentation files created/updated
- [ ] Environment variables configured
- [ ] Database migrations applied
- [ ] Admin role exists in database
- [ ] Initial admin user created successfully
- [ ] Integration tests pass
- [ ] Error logging configured
- [ ] Monitoring/metrics configured (optional)

## FAQ

### Q: Can I use this to update an existing admin user?
**A**: No, this command creates new users only. To update existing users, use the user update endpoint or repository methods directly.

### Q: What if the admin role doesn't exist?
**A**: The command automatically creates the admin role if it doesn't exist. This ensures consistency.

### Q: Can I create multiple admin users?
**A**: Yes, you can call this command multiple times with different email addresses. Each call creates a new admin user.

### Q: Is the email case-sensitive?
**A**: No, emails are normalized to lowercase. `Admin@MIDORA.AI` and `admin@midora.ai` are treated as the same.

### Q: What if I forget the initial admin password?
**A**: You'll need to either:
1. Create a new admin user with this command
2. Use database direct access to reset the password
3. Implement a password reset endpoint

### Q: Can this command be used in production?
**A**: Yes, this is designed for production use. Use strong passwords and proper access control.

## Support and Troubleshooting

### Command Not Found

```bash
# Verify file exists
test -f app/commands/create_admin_user.py && echo "✓ File exists" || echo "✗ File missing"

# Verify imports
python -c "from app.commands.create_admin_user import create_admin_user" && echo "✓ Imports work" || echo "✗ Import error"
```

### Database Connection Issues

```bash
# Test database connection
python -c "from app.core.database import get_db; db = next(get_db()); print('✓ DB connected')"
```

### Role Not Found

```bash
# Check if admin role exists in database
sqlite3 database.db "SELECT * FROM roles WHERE name='admin';"
# or for PostgreSQL
psql -c "SELECT * FROM roles WHERE name='admin';"
```

## Related Integration Guides

- [User Management Integration](./INTEGRATION_USER_MANAGEMENT.md)
- [Role Management Integration](./INTEGRATION_ROLE_MANAGEMENT.md)
- [Authentication Integration](./INTEGRATION_AUTHENTICATION.md)

