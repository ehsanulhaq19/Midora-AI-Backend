# Role Management API Documentation

## Overview

The Role Management API provides comprehensive functionality for managing user roles and permissions in the system. This implementation includes role creation, assignment, removal, and authorization checking capabilities.

## Features

- **Role Management**: Create, view, and manage system roles
- **User-Role Assignment**: Assign and remove roles from users
- **Authorization**: Enhanced authentication with role-based access control
- **Admin User Creation**: Automatic admin user creation during startup
- **Role-Based API Protection**: Protect APIs with role requirements

## Database Models

### Role Model
```python
class Role(BaseModel):
    __tablename__ = "roles"
    
    name = Column(String, unique=True, index=True, nullable=False)
    description = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)
    user_roles = relationship("UserRole", back_populates="role")
```

### UserRole Model
```python
class UserRole(BaseModel):
    __tablename__ = "user_roles"
    
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    role_id = Column(Integer, ForeignKey("roles.id"), nullable=False)
    
    user = relationship("User", back_populates="user_roles")
    role = relationship("Role", back_populates="user_roles")
```

## API Endpoints

### 1. Create Role
**POST** `/api/v1/roles/`

Creates a new role in the system. Only admin users can create roles.

**Request Body:**
```json
{
    "name": "moderator",
    "description": "Moderator role with limited administrative access"
}
```

**Response:**
```json
{
    "uuid": "encoded_uuid_here",
    "name": "moderator",
    "description": "Moderator role with limited administrative access",
    "is_active": true,
    "created_at": "2024-01-01T00:00:00",
    "updated_at": "2024-01-01T00:00:00"
}
```

**Error Responses:**
- `403 Forbidden`: Admin access required
- `400 Bad Request`: Role already exists or validation error

### 2. Get All Roles
**GET** `/api/v1/roles/`

Retrieves all active roles in the system. Only admin users can view all roles.

**Response:**
```json
{
    "roles": [
        {
            "uuid": "encoded_uuid_here",
            "name": "admin",
            "description": "Administrator role with full system access",
            "is_active": true,
            "created_at": "2024-01-01T00:00:00",
            "updated_at": "2024-01-01T00:00:00"
        }
    ]
}
```

**Error Responses:**
- `403 Forbidden`: Admin access required

### 3. Get Role by UUID
**GET** `/api/v1/roles/{role_uuid}`

Retrieves a specific role by its encoded UUID. Only admin users can view role details.

**Response:**
```json
{
    "uuid": "encoded_uuid_here",
    "name": "admin",
    "description": "Administrator role with full system access",
    "is_active": true,
    "created_at": "2024-01-01T00:00:00",
    "updated_at": "2024-01-01T00:00:00"
}
```

**Error Responses:**
- `403 Forbidden`: Admin access required
- `404 Not Found`: Role not found

### 4. Assign Role to User
**POST** `/api/v1/roles/assign`

Assigns a role to a user. Only admin users can assign roles.

**Request Body:**
```json
{
    "user_uuid": "encoded_user_uuid",
    "role_uuid": "encoded_role_uuid"
}
```

**Response:**
```json
{
    "message": "Role 'admin' assigned to user successfully",
    "user_uuid": "encoded_user_uuid",
    "role_uuid": "encoded_role_uuid"
}
```

**Error Responses:**
- `403 Forbidden`: Admin access required
- `400 Bad Request`: User already has role, user not found, or role not found

### 5. Remove Role from User
**DELETE** `/api/v1/roles/remove?user_uuid={user_uuid}&role_uuid={role_uuid}`

Removes a role from a user. Only admin users can remove roles.

**Response:**
```json
{
    "message": "Role 'admin' removed from user successfully",
    "user_uuid": "encoded_user_uuid",
    "role_uuid": "encoded_role_uuid"
}
```

**Error Responses:**
- `403 Forbidden`: Admin access required
- `400 Bad Request`: User does not have role, user not found, or role not found

### 6. Get User Roles
**GET** `/api/v1/roles/user/{user_uuid}`

Retrieves all roles assigned to a specific user. Only admin users can view user roles.

**Response:**
```json
{
    "user_uuid": "encoded_user_uuid",
    "roles": [
        {
            "uuid": "encoded_uuid_here",
            "name": "admin",
            "description": "Administrator role with full system access",
            "is_active": true,
            "created_at": "2024-01-01T00:00:00",
            "updated_at": "2024-01-01T00:00:00"
        }
    ]
}
```

**Error Responses:**
- `403 Forbidden`: Admin access required
- `404 Not Found`: User not found

## Enhanced Authentication

### New AuthService Methods

#### 1. get_current_user_with_roles()
```python
def get_current_user_with_roles(self, access_token: str) -> Optional[dict]:
    """
    Get current user from access token with role information.
    """
```

**Returns:**
```json
{
    "id": 1,
    "uuid": "encoded_uuid",
    "email": "user@example.com",
    "username": "username",
    "first_name": "John",
    "last_name": "Doe",
    "is_active": true,
    "is_verified": true,
    "roles": ["admin", "moderator"]
}
```

#### 2. authenticate_and_authorize()
```python
def authenticate_and_authorize(self, access_token: str, required_roles: list = None) -> Optional[dict]:
    """
    Authenticate user and check authorization for specific roles.
    """
```

**Usage:**
```python
# Check for admin role
user_info = auth_service.authenticate_and_authorize(token, required_roles=["admin"])

# Check for multiple roles
user_info = auth_service.authenticate_and_authorize(token, required_roles=["admin", "moderator"])
```

#### 3. require_admin_access()
```python
def require_admin_access(self, access_token: str) -> Optional[dict]:
    """
    Authenticate user and require admin role access.
    """
```

## Usage in API Routes

### Basic Authentication (with roles)
```python
@router.get("/messages")
async def get_messages(credentials: HTTPAuthorizationCredentials = Depends(security)):
    auth_service = AuthService(db)
    user_info = auth_service.get_current_user_with_roles(credentials.credentials)
    
    if not user_info:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    # user_info now includes roles
    user_roles = user_info.get("roles", [])
```

### Role-Based Authorization
```python
@router.post("/admin-only")
async def admin_only_endpoint(credentials: HTTPAuthorizationCredentials = Depends(security)):
    auth_service = AuthService(db)
    user_info = auth_service.require_admin_access(credentials.credentials)
    
    if not user_info:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Only admin users can access this endpoint
```

### Custom Role Requirements
```python
@router.post("/moderator-or-admin")
async def moderator_endpoint(credentials: HTTPAuthorizationCredentials = Depends(security)):
    auth_service = AuthService(db)
    user_info = auth_service.authenticate_and_authorize(
        credentials.credentials, 
        required_roles=["admin", "moderator"]
    )
    
    if not user_info:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    
    # Only users with admin or moderator roles can access this endpoint
```

## Commands

### Create Admin User Command
```bash
python -m app.commands.create_admin_user
```

**Default Admin Credentials:**
- Email: admin@midora.ai
- Username: admin
- Password: Admin@123
- First Name: Admin
- Last Name: User

### Startup Command
The admin user is automatically created during application startup via the startup command system.

## Error Handling

### Error Types
- `ERROR_INSUFFICIENT_PERMISSIONS`: User lacks required permissions
- `ERROR_ROLE_NOT_FOUND`: Role does not exist
- `ERROR_USER_ROLE_NOT_FOUND`: User-role relationship not found
- `ERROR_ROLE_ALREADY_ASSIGNED`: Role already assigned to user
- `ERROR_ROLE_ASSIGNMENT_FAILED`: Failed to assign role
- `ERROR_ROLE_REMOVAL_FAILED`: Failed to remove role
- `ERROR_ADMIN_ACCESS_REQUIRED`: Admin access required for operation

### Error Response Format
```json
{
    "success": false,
    "error": {
        "type": "ADMIN_ACCESS_REQUIRED",
        "message": "Admin access required to create roles",
        "status_code": 403,
        "error_id": "ROLE_CREATE_001"
    }
}
```

## Security Considerations

1. **Role-Based Access Control**: All role management operations require admin privileges
2. **Token Validation**: All endpoints validate JWT tokens
3. **UUID Encoding**: All UUIDs are encoded for security
4. **Input Validation**: All inputs are validated using Pydantic schemas
5. **Error Handling**: Comprehensive error handling with specific error codes

## Database Migrations

The role management system requires the following database tables:
- `roles`: Stores role information
- `user_roles`: Many-to-many relationship between users and roles

Ensure these tables are created before using the role management features.

## Testing

### Unit Tests
- Role creation and management
- User-role assignment and removal
- Authentication and authorization
- Error handling

### Integration Tests
- API endpoint functionality
- Role-based access control
- Database operations

## Best Practices

1. **Always check roles**: Use the enhanced authentication methods for role-based access
2. **Validate permissions**: Check user roles before performing sensitive operations
3. **Use encoded UUIDs**: Always use encoded UUIDs in API responses
4. **Handle errors gracefully**: Implement proper error handling for authorization failures
5. **Log access attempts**: Log authentication and authorization attempts for security monitoring 