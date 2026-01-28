# Quick Reference: Admin User Creation

## One-Liners

### Create Admin via CLI
```bash
python cli.py create_admin_user admin@midora.ai MyPassword123
```

### Create Admin Programmatically
```python
from app.commands.create_admin_user import create_admin_user
result = create_admin_user("admin@midora.ai", "MyPassword123")
print(result['data']['uuid'] if result['success'] else result['error_message'])
```

### Create Admin with Environment Variables
```bash
export EMAIL="admin@company.ai"
export PASSWORD="MyPassword123"
python cli.py create_admin_user $EMAIL $PASSWORD
```

## Response Examples

### ✅ Success
```json
{
  "success": true,
  "data": {
    "uuid": "encoded-uuid",
    "email": "admin@midora.ai",
    "username": "admin",
    "first_name": "Admin",
    "last_name": "User",
    "is_active": true,
    "is_verified": true,
    "user_type": "admin",
    "created_at": "2025-01-27T10:30:00",
    "message": "Admin user created successfully with email: admin@midora.ai"
  }
}
```

### ❌ Error: Email Already Exists
```json
{
  "success": false,
  "error_type": "EMAIL_ALREADY_REGISTERED",
  "error_message": "An account with email 'admin@midora.ai' already exists",
  "error_id": "ADMIN_USER_003"
}
```

### ❌ Error: Invalid Input
```json
{
  "success": false,
  "error_type": "INVALID_INPUT",
  "error_message": "Email must be a non-empty string",
  "error_id": "ADMIN_USER_001"
}
```

## Common Scenarios

### Scenario 1: Initial Setup
```bash
# Create initial admin user
python cli.py create_admin_user admin@midora.ai "InitialPassword123"

# Output
# ✓ Admin user created successfully with email: admin@midora.ai
# Email: admin@midora.ai
# Username: admin
# UUID: encoded-uuid-here
```

### Scenario 2: Programmatic Creation in Startup
```python
from app.commands.create_admin_user import create_admin_user

# Attempt to create admin
result = create_admin_user("admin@midora.ai", os.getenv("ADMIN_PASSWORD"))

# Handle result
if result["success"]:
    print(f"✓ Admin created: {result['data']['email']}")
elif result["error_type"] == "EMAIL_ALREADY_REGISTERED":
    print(f"✓ Admin already exists: {result['data']['email'] if 'data' in result else 'admin@midora.ai'}")
else:
    print(f"✗ Error: {result['error_message']}")
```

### Scenario 3: Docker Deployment
```dockerfile
# Create admin during container initialization
RUN python cli.py create_admin_user ${ADMIN_EMAIL} ${ADMIN_PASSWORD}
```

### Scenario 4: Manual Database Recovery
```bash
# If admin is accidentally deleted, recreate
python cli.py create_admin_user admin@midora.ai "RecoveryPassword123"

# Then use admin to manage other users via API
```

## Troubleshooting Quick Guide

| Issue | Solution |
|-------|----------|
| `Command not found` | Ensure file at `app/commands/create_admin_user.py` exists |
| `Email already exists` | Use different email or delete existing user |
| `Database connection error` | Check DATABASE_URL and DB is running |
| `Module import error` | Run from project root, ensure PYTHONPATH includes project |
| `Role not found` | Check admin role exists in database or DB has proper permissions |

## Email Format

### Valid
- `admin@midora.ai`
- `admin+test@midora.ai`
- `first.last@midora.ai`
- `ADMIN@MIDORA.AI` (will be converted to lowercase)

### Invalid
- `admin` (no domain)
- `admin@` (no domain extension)
- `@midora.ai` (no local part)
- (empty string)

## Password Requirements

- Minimum 1 character (enforced by application)
- Should be strong in production
- Examples:
  - ❌ `123` (weak, but technically valid)
  - ✅ `SecurePassword123!` (strong)
  - ✅ `Myp@ssw0rd2025` (strong)

## File Locations

- **Command**: `app/commands/create_admin_user.py`
- **Tests**: `test/unit/test_create_admin_user_command.py`
- **Documentation**: `docs/ADMIN_USER_CREATION.md`
- **Integration Guide**: `docs/INTEGRATION_GUIDE_ADMIN_USER.md`
- **Summary**: `ADMIN_USER_CREATION_SUMMARY.md`

## CLI Arguments

```
python cli.py create_admin_user <email> <password>
```

### Required Arguments
1. **email**: Valid email address
2. **password**: Non-empty string

### Exit Codes
- `0`: Success
- `1`: Failure

## Environment Variables (Optional)

```bash
# For startup automation
INITIAL_ADMIN_EMAIL=admin@midora.ai
INITIAL_ADMIN_PASSWORD=SecurePassword123

# Or in programmatic code
import os
os.getenv("INITIAL_ADMIN_EMAIL", "admin@midora.ai")
os.getenv("INITIAL_ADMIN_PASSWORD", "default_password")
```

## Python Import

```python
# Import the command function
from app.commands.create_admin_user import create_admin_user

# Call with email and password
result = create_admin_user(email, password)

# Check success
if result.get("success"):
    user_uuid = result["data"]["uuid"]
    user_email = result["data"]["email"]
else:
    error_message = result["error_message"]
```

## Integration Examples

### Flask Integration
```python
from flask import Flask
from app.commands.create_admin_user import create_admin_user

app = Flask(__name__)

@app.before_first_request
def initialize():
    result = create_admin_user("admin@midora.ai", "password")
    if result["success"]:
        print("Admin initialized")
```

### FastAPI Integration
```python
from fastapi import FastAPI
from contextlib import asynccontextmanager
from app.commands.create_admin_user import create_admin_user

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    result = create_admin_user("admin@midora.ai", "password")
    yield
    # Shutdown

app = FastAPI(lifespan=lifespan)
```

### Celery Task
```python
from celery import shared_task
from app.commands.create_admin_user import create_admin_user

@shared_task
def create_admin():
    return create_admin_user("admin@midora.ai", "password")

# Call: create_admin.delay()
```

## Testing

### Run Tests
```bash
pytest test/unit/test_create_admin_user_command.py -v
```

### Run Specific Test
```bash
pytest test/unit/test_create_admin_user_command.py::TestCreateAdminUser::test_create_admin_user_success -v
```

### With Coverage
```bash
pytest test/unit/test_create_admin_user_command.py --cov=app.commands.create_admin_user
```

## Response Structure

### Success Response Keys
- `success`: `true`
- `data`:
  - `uuid`: Encoded UUID
  - `email`: Email address
  - `username`: Generated username
  - `first_name`: "Admin"
  - `last_name`: "User"
  - `is_active`: `true`
  - `is_verified`: `true`
  - `user_type`: "admin"
  - `created_at`: ISO timestamp
  - `message`: Success message

### Error Response Keys
- `success`: `false`
- `error_type`: Error code
- `error_message`: Human-readable error
- `error_id`: Unique error identifier

## Support

For detailed documentation:
- Main documentation: `docs/ADMIN_USER_CREATION.md`
- Integration guide: `docs/INTEGRATION_GUIDE_ADMIN_USER.md`
- Implementation summary: `ADMIN_USER_CREATION_SUMMARY.md`

