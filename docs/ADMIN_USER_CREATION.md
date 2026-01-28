# Admin User Creation Command

## Overview

The Admin User Creation command provides a programmatic interface to create admin users in the Midora.ai application. This command ensures that new admin users are properly configured with active and verified status, and are assigned the admin role for full system access.

## Purpose

This command is designed to:
- Create new admin users with specified email and password
- Automatically set users as active and verified
- Assign the admin role to grant full system access
- Ensure data consistency and proper error handling
- Provide both CLI and programmatic interfaces

## Features

### Command Capabilities

1. **User Creation**: Creates a new user account with the provided email and password
2. **Email Normalization**: Automatically converts email to lowercase and trims whitespace
3. **Username Generation**: Generates unique username from email address (first part before @)
4. **Admin Role Management**: Automatically creates admin role if it doesn't exist
5. **User Activation**: Sets the user as active immediately upon creation
6. **Email Verification**: Marks the user as verified, bypassing email verification requirement
7. **Comprehensive Error Handling**: Provides detailed error responses for all failure scenarios
8. **Database Rollback**: Automatically rolls back database changes on any error

### Input Validation

- **Email**: Must be a non-empty string in valid email format
- **Password**: Must be a non-empty string

### Output Format

All responses follow the standardized response format:

**Success Response:**
```json
{
  "success": true,
  "data": {
    "uuid": "encoded-uuid-string",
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

**Error Response:**
```json
{
  "success": false,
  "error_type": "ERROR_TYPE_CODE",
  "error_message": "Descriptive error message",
  "error_id": "unique-error-id"
}
```

## Usage

### CLI Usage

To create an admin user from the command line:

```bash
python cli.py create_admin_user <email> <password>
```

**Examples:**

```bash
# Create admin user with standard credentials
python cli.py create_admin_user admin@midora.ai SecurePassword123

# Create admin user with custom email
python cli.py create_admin_user alice.admin@midora.ai MySecurePass456

# In production, use strong passwords
python cli.py create_admin_user production-admin@midora.ai "Str0ng!Secure@Password#2025"
```

### Programmatic Usage

To use the command programmatically in Python:

```python
from app.commands.create_admin_user import create_admin_user

# Create admin user
result = create_admin_user("admin@midora.ai", "SecurePassword123")

# Check result
if result["success"]:
    user_data = result["data"]
    print(f"Admin user created: {user_data['email']}")
    print(f"UUID: {user_data['uuid']}")
else:
    print(f"Error: {result['error_message']}")
    print(f"Error ID: {result['error_id']}")
```

### Usage in Startup Sequence

The command can be integrated into application startup:

```python
from app.commands.create_admin_user import create_admin_user

def initialize_application():
    """Initialize application and create admin user if needed."""
    result = create_admin_user(
        email=os.getenv("ADMIN_EMAIL", "admin@midora.ai"),
        password=os.getenv("ADMIN_PASSWORD", "default_secure_password")
    )
    
    if result["success"]:
        print("Admin user initialized successfully")
    else:
        print(f"Warning: {result['error_message']}")
```

## Error Handling

### Possible Error Types

| Error Type | HTTP Status | Meaning | Solution |
|---|---|---|---|
| `INVALID_INPUT` | 400 | Email or password is empty or invalid type | Provide non-empty string values for both email and password |
| `EMAIL_ALREADY_REGISTERED` | 400 | Email already exists in the system | Use a different, unique email address |
| `ROLE_NOT_FOUND` | 404 | Admin role creation failed | Check database connectivity and permissions |
| `INTERNAL_SERVER_ERROR` | 500 | Database operation failed | Check database connection and logs |

### Error Response Example

```json
{
  "success": false,
  "error_type": "EMAIL_ALREADY_REGISTERED",
  "error_message": "An account with email 'admin@midora.ai' already exists",
  "error_id": "ADMIN_USER_003"
}
```

## Database Changes

The command makes the following database operations:

1. **Query**: Check if user with email already exists
2. **Query/Create**: Get or create admin role
3. **Create**: Insert new user record with:
   - Email (normalized to lowercase)
   - Generated username
   - Hashed password
   - First name: "Admin"
   - Last name: "User"
4. **Update**: Set user as active and verified
5. **Create**: Assign admin role to user

### Database Rollback

If any step fails, all changes are automatically rolled back to maintain database consistency.

## Security Considerations

### Password Security

- Passwords are hashed using bcrypt before storage
- Plain text passwords are never logged or stored
- Passwords should meet your application's strength requirements

### Best Practices

1. **Use Strong Passwords**: Always use complex, unique passwords in production
2. **Environment Variables**: Store credentials in environment variables, not in code
3. **Audit Logging**: Consider logging admin user creation for audit trails
4. **Access Control**: Restrict who can run this command in production
5. **Email Verification**: This command bypasses email verification; consider sending verification emails separately if desired

**Example with Environment Variables:**

```bash
export ADMIN_EMAIL="admin@company.midora.ai"
export ADMIN_PASSWORD="SuperSecure!Passwd2025@"
python cli.py create_admin_user $ADMIN_EMAIL $ADMIN_PASSWORD
```

## API Response Codes

| Status Code | Scenario |
|---|---|
| 200 | Success (CLI returns with exit code 0) |
| 400 | Validation errors (invalid input, email already exists) |
| 404 | Role not found |
| 500 | Database or internal server error |

## Testing

Unit tests are provided in `test/unit/test_create_admin_user_command.py` and cover:

- Successful admin user creation
- Email duplicate prevention
- Input validation (empty and invalid types)
- Role creation and assignment
- Error handling and database rollback
- Email normalization and case-insensitivity
- Response structure validation

**Run tests:**

```bash
pytest test/unit/test_create_admin_user_command.py -v
```

## Related Documentation

- [User Management](./USER_MANAGEMENT.md)
- [Role Management](./ROLE_MANAGEMENT.md)
- [Authentication](./AUTHENTICATION.md)
- [Error Handling](./ERROR_HANDLING.md)

## Implementation Details

### File Locations

- **Command**: `app/commands/create_admin_user.py`
- **Tests**: `test/unit/test_create_admin_user_command.py`
- **Repository**: `app/repositories/user_repository.py`
- **Error Constants**: `app/constants/error_types.py`, `app/constants/error_messages.py`

### Dependencies

- **UserRepository**: Handles user database operations
- **RoleRepository**: Handles role database operations and assignments
- **UUID Service**: Manages UUID encoding/decoding
- **Response Handler**: Provides standardized response formatting

## Troubleshooting

### Command not found
**Problem**: `Error: Command 'create_admin_user' not found.`
**Solution**: Ensure the command file exists at `app/commands/create_admin_user.py` and is properly named.

### Email already registered
**Problem**: `An account with email 'admin@midora.ai' already exists.`
**Solution**: Use a different email address or delete the existing user if needed.

### Database connection failed
**Problem**: `An error occurred while creating admin user: Database connection error`
**Solution**: Check database connectivity, credentials, and ensure the database is running.

### Admin role not found
**Problem**: `Failed to create or retrieve admin role`
**Solution**: Check database permissions and ensure the role table exists.

## Maintenance

### Updating the Command

When modifying this command:

1. Update corresponding unit tests
2. Document any breaking changes
3. Test with various input scenarios
4. Verify error messages are user-friendly
5. Ensure database rollback works correctly

### Monitoring

Consider monitoring:
- Failed admin user creation attempts
- Successful admin user creation events
- Database operation duration
- Error frequency and types

## Changelog

### Version 1.0 (2025-01-27)
- Initial implementation
- CLI and programmatic interfaces
- Comprehensive error handling
- Unit test suite
- Complete documentation

## Support

For issues or questions regarding this command:

1. Check the error ID in the response for debugging
2. Review unit tests for usage examples
3. Check application logs for detailed error information
4. Verify database connectivity and permissions

