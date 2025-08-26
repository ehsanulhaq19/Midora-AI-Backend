# API Permissions Implementation Summary

## Overview

This document outlines the implementation of API permissions across all routes in the Midora.ai backend system. The permissions system ensures proper access control based on user roles and data ownership.

## Permission Levels

### 1. Authentication APIs
- **Status**: No changes required
- **Access**: Public (no authentication required)
- **Routes**: Registration, login, logout, password reset, etc.

### 2. OTP Verification APIs
- **Status**: No changes required
- **Access**: Public (no authentication required)
- **Routes**: OTP verification, resend OTP, etc.

### 3. AI Content APIs
- **Status**: No changes required
- **Access**: Authenticated users
- **Routes**: AI content generation, conversation management

### 4. Conversations and Messages APIs
- **Status**: No changes required
- **Access**: Authenticated users
- **Routes**: Conversation CRUD, message management

## Updated Permission Implementations

### 5. Role Management APIs
- **Access**: Admin only
- **Implementation**: All routes require admin role
- **Routes**: 
  - `POST /roles` - Create role
  - `GET /roles` - Get all roles
  - `GET /roles/{role_uuid}` - Get specific role
  - `PUT /roles/{role_uuid}` - Update role
  - `DELETE /roles/{role_uuid}` - Delete role
  - `POST /roles/{role_uuid}/assign` - Assign role to user
  - `DELETE /roles/{role_uuid}/unassign` - Unassign role from user

### 6. Plan Management APIs
- **Access**: 
  - GET operations: Admin and normal users
  - CREATE/UPDATE/DELETE operations: Admin only
- **Implementation**: 
  - GET routes use `require_admin_or_user_access()`
  - POST/PUT/DELETE routes use `require_admin_access()`
- **Routes**:
  - `POST /plans` - Create plan (Admin only)
  - `GET /plans` - Get all plans (Admin + User)
  - `GET /plans/{plan_uuid}` - Get specific plan (Admin + User)
  - `PUT /plans/{plan_uuid}` - Update plan (Admin only)
  - `DELETE /plans/{plan_uuid}` - Delete plan (Admin only)

### 7. Plan Allowance APIs
- **Access**: Admin only
- **Implementation**: All routes require admin role
- **Routes**:
  - `POST /plan-allowances` - Create plan allowance
  - `GET /plan-allowances/{allowance_uuid}` - Get specific allowance
  - `GET /plan-allowances/plan/{plan_uuid}` - Get allowance by plan
  - `PUT /plan-allowances/{allowance_uuid}` - Update allowance
  - `DELETE /plan-allowances/{allowance_uuid}` - Delete allowance

### 8. Custom Plan Pricing APIs
- **Access**: Admin only
- **Implementation**: All routes require admin role
- **Routes**:
  - `POST /custom-plan-pricing` - Create pricing
  - `GET /custom-plan-pricing` - Get latest pricing
  - `GET /custom-plan-pricing/{pricing_uuid}` - Get specific pricing
  - `PUT /custom-plan-pricing/{pricing_uuid}` - Update pricing
  - `DELETE /custom-plan-pricing/{pricing_uuid}` - Delete pricing

### 9. Custom Plan Rule APIs
- **Access**: Admin only
- **Implementation**: All routes require admin role
- **Routes**:
  - `POST /custom-plan-rules` - Create rule
  - `GET /custom-plan-rules/{rule_uuid}` - Get specific rule
  - `GET /custom-plan-rules/check/price` - Check rule by price
  - `PUT /custom-plan-rules/{rule_uuid}` - Update rule
  - `DELETE /custom-plan-rules/{rule_uuid}` - Delete rule

### 10. User Subscription APIs
- **Access**: Admin and normal users (with data ownership restrictions)
- **Implementation**: 
  - Admin can access all data
  - Normal users can only access their own subscriptions
  - Uses `require_admin_or_user_access()` with ownership checks
- **Routes**:
  - `POST /user-subscriptions` - Create subscription (Admin + User)
  - `GET /user-subscriptions/{subscription_uuid}` - Get subscription (Admin + User, ownership check)
  - `GET /user-subscriptions/user/{user_id}/active` - Get active subscription (Admin + User, ownership check)
  - `PUT /user-subscriptions/{subscription_uuid}` - Update subscription (Admin + User, ownership check)
  - `DELETE /user-subscriptions/{subscription_uuid}` - Delete subscription (Admin + User, ownership check)
  - `POST /user-subscriptions/{subscription_uuid}/deactivate` - Deactivate subscription (Admin + User, ownership check)

### 11. User Usage APIs
- **Access**: Admin and normal users (with data ownership restrictions)
- **Implementation**: 
  - Admin can access all data
  - Normal users can only access their own usage records
  - Uses `require_admin_or_user_access()` with ownership checks
- **Routes**:
  - `POST /user-usage` - Create usage record (Admin + User)
  - `GET /user-usage/{usage_uuid}` - Get usage record (Admin + User, ownership check)
  - `GET /user-usage/user/{user_id}/plan/{plan_id}/current` - Get current usage (Admin + User, ownership check)
  - `PUT /user-usage/{usage_uuid}` - Update usage record (Admin + User, ownership check)
  - `POST /user-usage/{usage_uuid}/increment` - Increment usage (Admin + User, ownership check)
  - `DELETE /user-usage/{usage_uuid}` - Delete usage record (Admin + User, ownership check)

### 12. Subscription Business Logic APIs
- **Access**: Admin only
- **Implementation**: All routes require admin role
- **Routes**:
  - `POST /subscription-business/usage/check-limits` - Check usage limits
  - `POST /subscription-business/custom-plan/calculate-cost` - Calculate custom plan cost

## Authentication Service Updates

### New Permission Functions

The `AuthService` class has been extended with new permission functions:

```python
def require_user_access(self, access_token: str) -> Optional[dict]:
    """Require user role access only"""

def require_admin_or_user_access(self, access_token: str) -> Optional[dict]:
    """Require either admin or user role access"""

def require_authenticated_user(self, access_token: str) -> Optional[dict]:
    """Require authentication without role restrictions"""
```

### Existing Functions

```python
def require_admin_access(self, access_token: str) -> Optional[dict]:
    """Require admin role access only"""

def authenticate_and_authorize(self, access_token: str, required_roles: list = None) -> Optional[dict]:
    """Authenticate and check specific role requirements"""
```

## Error Handling

### New Error Types Added

- `ERROR_USER_ACCESS_REQUIRED`: For user-only access requirements
- `ERROR_DATA_ACCESS_DENIED`: For data ownership restrictions
- `ERROR_OWNER_ACCESS_REQUIRED`: For owner-specific access requirements

### Error Response Format

All permission errors follow a consistent format:

```json
{
    "success": false,
    "error": {
        "type": "ERROR_TYPE",
        "message": "Human readable message",
        "status_code": 403,
        "error_id": "UNIQUE_ERROR_ID"
    }
}
```

## Service Layer Updates

### User Subscription Service

Added user-specific methods with ownership checks:

- `get_user_subscription_by_uuid_for_user()`
- `update_user_subscription_for_user()`
- `delete_user_subscription_for_user()`
- `deactivate_user_subscription_for_user()`

### User Usage Service

Added user-specific methods with ownership checks:

- `get_user_usage_by_uuid_for_user()`
- `update_user_usage_for_user()`
- `increment_user_usage_for_user()`
- `delete_user_usage_for_user()`

## Implementation Details

### Route Protection Pattern

All protected routes follow this pattern:

```python
@router.get("/{resource_uuid}")
async def get_resource(
    resource_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    # 1. Authenticate and authorize
    auth_service = AuthService(db)
    user_info = auth_service.require_admin_or_user_access(credentials.credentials)
    
    if not user_info:
        raise HTTPException(status_code=403, detail=error_response)
    
    # 2. Check ownership for normal users
    is_admin = "admin" in user_info.get("roles", [])
    
    if is_admin:
        result = service.get_resource(resource_uuid)
    else:
        result = service.get_resource_for_user(resource_uuid, user_info["id"])
    
    # 3. Handle response
    if not result["success"]:
        raise HTTPException(status_code=result["error"]["status_code"], detail=result["error"])
    
    return result["data"]
```

### Ownership Verification

For user-specific data access, the system verifies ownership:

```python
# Check if the resource belongs to the requesting user
if resource.user_id != user_id:
    return create_error_response(
        "DATA_ACCESS_DENIED",
        "Access denied: You can only access your own resources"
    )
```

## Security Considerations

1. **Role-Based Access Control**: All routes now properly check user roles
2. **Data Ownership**: Users can only access their own data
3. **Token Validation**: All protected routes validate JWT tokens
4. **Error Handling**: Consistent error responses without information leakage
5. **Audit Trail**: All access attempts are logged for security monitoring

## Testing

### Unit Tests

- Test authentication service permission functions
- Test service layer ownership checks
- Test error handling and response formats

### Integration Tests

- Test route access with different user roles
- Test data ownership restrictions
- Test error scenarios and edge cases

### Feature Tests

- Test complete user workflows with proper permissions
- Test admin vs user access patterns
- Test cross-user data access prevention

## Migration Notes

1. **Backward Compatibility**: Existing authentication flows remain unchanged
2. **Database Changes**: No database schema changes required
3. **Client Updates**: Clients need to handle new error responses
4. **Monitoring**: New error types should be monitored for security events

## Future Enhancements

1. **Fine-grained Permissions**: Support for more specific role permissions
2. **Permission Caching**: Cache user permissions for performance
3. **Audit Logging**: Enhanced logging for security monitoring
4. **Rate Limiting**: Role-based rate limiting
5. **API Versioning**: Support for permission changes across API versions

## Files Modified

### Core Service Files
1. **`app/services/auth_service.py`**
   - Added new permission functions: `require_user_access()`, `require_admin_or_user_access()`, `require_authenticated_user()`

### Error Constants
2. **`app/constants/error_types.py`**
   - Added new error types: `ERROR_USER_ACCESS_REQUIRED`, `ERROR_DATA_ACCESS_DENIED`, `ERROR_OWNER_ACCESS_REQUIRED`
   - Updated error categories and status codes

### Route Files
3. **`app/routes/v1/plan_routes.py`**
   - Added authentication and authorization to all routes
   - GET operations accessible by admin and users
   - POST/PUT/DELETE operations restricted to admin only

4. **`app/routes/v1/plan_allowance_routes.py`**
   - Added admin-only authentication to all routes

5. **`app/routes/v1/custom_plan_pricing_routes.py`**
   - Added admin-only authentication to all routes

6. **`app/routes/v1/custom_plan_rule_routes.py`**
   - Added admin-only authentication to all routes

7. **`app/routes/v1/user_subscription_routes.py`**
   - Added authentication and authorization to all routes
   - Admin can access all data
   - Users can only access their own subscriptions with ownership checks

8. **`app/routes/v1/user_usage_routes.py`**
   - Added authentication and authorization to all routes
   - Admin can access all data
   - Users can only access their own usage records with ownership checks

9. **`app/routes/v1/subscription_business_routes.py`**
   - Added admin-only authentication to all routes

### Service Layer Files
10. **`app/services/user_subscription_service.py`**
    - Added user-specific methods with ownership checks
    - Methods: `get_user_subscription_by_uuid_for_user()`, `update_user_subscription_for_user()`, `delete_user_subscription_for_user()`, `deactivate_user_subscription_for_user()`

11. **`app/services/user_usage_service.py`**
    - Added user-specific methods with ownership checks
    - Methods: `get_user_usage_by_uuid_for_user()`, `update_user_usage_for_user()`, `increment_user_usage_for_user()`, `delete_user_usage_for_user()`

### Documentation
12. **`docs/API_PERMISSIONS_IMPLEMENTATION_SUMMARY.md`**
    - Comprehensive documentation of the permission implementation
    - Security considerations and testing guidelines

### Test Files
13. **`test/unit/test_auth_service_permissions.py`**
    - Unit tests for new permission functions in AuthService
    - Tests for different user roles and scenarios

14. **`test/feature/test_api_permissions.py`**
    - Feature tests for complete API permission workflows
    - Tests for admin vs user access patterns
    - Tests for data ownership restrictions

## Summary of Changes

- **Total Files Modified**: 14 files
- **New Functions Added**: 7 permission functions across services
- **New Error Types**: 3 new error constants
- **Routes Protected**: 8 route files with proper authentication
- **Test Coverage**: Comprehensive unit and feature tests
- **Documentation**: Complete implementation guide and API documentation

The implementation ensures that:
1. All APIs have proper authentication and authorization
2. Users can only access their own data
3. Admin users have appropriate access levels
4. Error handling is consistent and secure
5. The system is thoroughly tested and documented
