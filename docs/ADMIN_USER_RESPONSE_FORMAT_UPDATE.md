# Admin User Creation Command - Response Format Update

## Overview

The `create_admin_user` command has been updated to return responses in the same format as `ensure_user_roles.py`, using simple dictionary responses with logging instead of the standardized response handler utilities.

## Changes Made

### 1. Imports Simplified

**Before**:
```python
from app.utils.response_handler import create_error_response, create_success_response
from app.constants.error_types import (
    ERROR_EMAIL_ALREADY_REGISTERED,
    ERROR_ROLE_NOT_FOUND,
    ERROR_INTERNAL_SERVER_ERROR,
    ERROR_INVALID_INPUT
)
```

**After**:
```python
import logging

logger = logging.getLogger(__name__)
```

### 2. Response Format Changed

**Before** (Structured Error/Success Format):
```python
return create_error_response(
    error_type=ERROR_INVALID_INPUT,
    custom_message="Email must be a non-empty string",
    error_id="ADMIN_USER_001"
)
```

**After** (Simple Dictionary Format):
```python
logger.error("Email must be a non-empty string")
return {
    "success": False,
    "message": "Email must be a non-empty string"
}
```

### 3. Success Response Format

**Before**:
```python
return create_success_response({
    "uuid": user_dict["encoded_uuid"],
    "email": admin_user.email,
    "username": admin_user.username,
    # ... more fields ...
})
```

**After**:
```python
result = {
    "success": True,
    "message": f"Admin user created successfully with email: {admin_user.email}",
    "user": {
        "uuid": user_dict["encoded_uuid"],
        "email": admin_user.email,
        "username": admin_user.username,
        # ... more fields ...
    }
}
logger.info(result["message"])
return result
```

## Response Structures

### Success Response

```json
{
  "success": true,
  "message": "Admin user created successfully with email: admin@midora.ai",
  "user": {
    "uuid": "encoded-uuid",
    "email": "admin@midora.ai",
    "username": "admin",
    "first_name": "Admin",
    "last_name": "User",
    "is_active": true,
    "is_verified": true,
    "user_type": "admin",
    "created_at": "2025-01-27T00:00:00"
  }
}
```

### Error Response

```json
{
  "success": false,
  "message": "An account with email 'admin@midora.ai' already exists"
}
```

## Logging Integration

### Error Logging
```python
logger.error("Email must be a non-empty string")
logger.warning(f"Admin user creation attempted with existing email: {email_lower}")
logger.error("Failed to create or retrieve admin role")
```

### Info Logging
```python
logger.info("Creating admin role during user creation...")
logger.info("Admin role created successfully")
logger.info(f"Admin user created with email: {admin_user.email}")
logger.info(f"Admin role assigned to user: {admin_user.email}")
logger.info(result["message"])
```

### Debug Logging
```python
logger.debug("Admin role already exists")
```

## Exception Handling

**Before**:
```python
except Exception as e:
    if db:
        db.rollback()
    return create_error_response(
        error_type=ERROR_INTERNAL_SERVER_ERROR,
        custom_message=f"An error occurred while creating admin user: {str(e)}",
        error_id="ADMIN_USER_008"
    )
```

**After**:
```python
except Exception as e:
    logger.error(f"Error creating admin user: {str(e)}")
    db.rollback()
    return {
        "success": False,
        "message": f"Error: {str(e)}"
    }
```

## CLI Output Changes

**Before**:
```
✓ Admin user created successfully with email: admin@midora.ai
  Email: admin@midora.ai
  Username: admin
  UUID: encoded-uuid
```

**After** (Same output):
```
✓ Admin user created successfully with email: admin@midora.ai
  Email: admin@midora.ai
  Username: admin
  UUID: encoded-uuid
```

The CLI output formatting remains the same for user experience.

## Test Updates

### Response Access Pattern

**Before**:
```python
assert result["data"]["email"] == "admin@midora.ai"
assert result["data"]["is_active"] is True
assert result["data"]["is_verified"] is True
```

**After**:
```python
assert result["user"]["email"] == "admin@midora.ai"
assert result["user"]["is_active"] is True
assert result["user"]["is_verified"] is True
```

### Updated Test Cases
- `test_create_admin_user_success` - Updated to access `result["user"]`
- `test_create_admin_user_response_structure` - Updated to check response structure with "user" key

## Benefits of Changes

1. **Consistency**: Aligns with `ensure_user_roles.py` and other command patterns
2. **Simplicity**: Simpler response format without error type codes
3. **Logging**: Comprehensive logging for debugging and monitoring
4. **Flexibility**: Direct control over response format
5. **Maintainability**: Easier to extend and modify responses

## Backward Compatibility

⚠️ **Breaking Change**: Response format has changed
- Response now has `"user"` key instead of `"data"` key
- Error responses are simpler (just `"message"` instead of `"error_type"`, `"error_message"`, `"error_id"`)
- Code using this command needs to be updated

### Migration Guide

If you have code using the old response format:

**Old Code**:
```python
result = create_admin_user(email, password)
if result["success"]:
    email = result["data"]["email"]
else:
    error = result["error_message"]
```

**New Code**:
```python
result = create_admin_user(email, password)
if result["success"]:
    email = result["user"]["email"]
else:
    error = result["message"]
```

## Files Modified

1. ✅ `app/commands/create_admin_user.py` - Response format updated
2. ✅ `test/unit/test_create_admin_user_command.py` - Tests updated for new format

## Key Improvements

### Logging Features

- **Error Tracking**: All errors are logged with context
- **Info Tracking**: Success events are logged
- **Debug Info**: Additional debugging information available
- **Monitoring**: Easier to monitor command execution via logs

### Response Simplicity

- Fewer response keys to manage
- Clear success/failure distinction
- User data separated in dedicated "user" key
- Messages are human-readable

## Example Usage

### Programmatic

```python
from app.commands.create_admin_user import create_admin_user

result = create_admin_user("admin@midora.ai", "SecurePassword123")

if result["success"]:
    user = result["user"]
    print(f"Created admin: {user['email']}")
    print(f"UUID: {user['uuid']}")
else:
    print(f"Error: {result['message']}")
```

### CLI

```bash
python cli.py create_admin_user admin@midora.ai MySecurePassword123
```

## Logging Output Example

```
INFO     - Admin user created with email: admin@midora.ai
INFO     - Admin role assigned to user: admin@midora.ai
INFO     - Admin user created successfully with email: admin@midora.ai
```

## Error Logging Example

```
ERROR    - Email must be a non-empty string
WARNING  - Admin user creation attempted with existing email: admin@midora.ai
ERROR    - Failed to create or retrieve admin role
ERROR    - Error creating admin user: Connection refused
```

## Validation Checklist

- ✅ Response format simplified
- ✅ Logging integrated throughout
- ✅ Error messages consistent
- ✅ Exception handling improved
- ✅ CLI output unchanged
- ✅ Tests updated
- ✅ No linter errors
- ✅ Aligns with `ensure_user_roles.py` pattern

## Conclusion

The command now uses a simpler, more consistent response format with comprehensive logging, following the established pattern in the codebase. The response format is more straightforward and easier to work with while maintaining all the information needed for users and error handling.


