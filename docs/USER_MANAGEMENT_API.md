# User Management API - Users and Admins Endpoints

## Overview

The User Management API provides separate endpoints for managing regular users and admin users. Both endpoints support filtering, sorting, pagination, and return enriched user data including subscription and payment information.

## Key Features

- **Role-Based Filtering**: Automatically filters users by role (user or admin)
- **User Type Filtering**: Only returns USER_TYPE_USER (regular users, not bots)
- **Payment Status Filtering**: For users endpoint - filter by paid/unpaid status
- **Flexible Sorting**: Sort by created_at, email, first_name, or last_name
- **Email Search**: Search users by email address
- **Pagination**: Support for large datasets with configurable page size
- **Enriched Data**: Returns subscription, payment, and query usage information

## API Endpoints

### 1. Get All Users (Regular Users with 'user' Role)

**Endpoint**: `GET /api/v1/admin/users`

**Description**: Retrieve paginated list of regular users (USER_TYPE_USER with role='user') with optional filtering, searching, and sorting.

**Authentication**: Required (Admin only)

**Query Parameters**:

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| page | integer | 1 | Page number (1-based) |
| limit | integer | 20 | Records per page (1-100) |
| email_search | string | null | Search by email (case-insensitive partial match) |
| status | string | null | Filter by status: 'active', 'inactive', 'paid', 'unpaid' |
| order_by | string | -created_at | Sort field: 'created_at', 'email', 'first_name', 'last_name' (prefix with '-' for descending) |

**Status Filter Details**:

- **active**: Users with `is_active = true` and `deleted_at = null`
- **inactive**: Users with `is_active = false` and `deleted_at = null`
- **paid**: Users with ACTIVE subscription status
- **unpaid**: Users with PAST_DUE subscription status (payment overdue)

**Success Response** (200):

```json
{
  "success": true,
  "data": {
    "data": [
      {
        "uuid": "encoded-user-uuid",
        "email": "user@example.com",
        "username": "john_doe",
        "first_name": "John",
        "last_name": "Doe",
        "is_active": true,
        "is_verified": true,
        "deleted_at": null,
        "created_at": "2024-01-15T10:30:00Z",
        "updated_at": "2024-01-20T15:45:00Z",
        "active_plan": "Pro",
        "active_since": "2024-01-15T10:30:00Z",
        "total_queries_consumed": 150,
        "recent_payment_status": "succeeded",
        "active_subscription_status": "ACTIVE"
      }
    ],
    "total": 250,
    "page": 1,
    "limit": 20,
    "total_pages": 13
  }
}
```

**Error Response** (401):

```json
{
  "success": false,
  "error_type": "ERROR_INVALID_TOKEN",
  "error_message": "Admin access required",
  "error_id": "GET_USERS_002"
}
```

### 2. Get All Admins (Regular Users with 'admin' Role)

**Endpoint**: `GET /api/v1/admin/admins`

**Description**: Retrieve paginated list of admin users (USER_TYPE_USER with role='admin') with optional filtering, searching, and sorting.

**Authentication**: Required (Admin only)

**Query Parameters**:

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| page | integer | 1 | Page number (1-based) |
| limit | integer | 20 | Records per page (1-100) |
| email_search | string | null | Search by email (case-insensitive partial match) |
| status | string | null | Filter by status: 'active', 'inactive' |
| order_by | string | -created_at | Sort field: 'created_at', 'email', 'first_name', 'last_name' (prefix with '-' for descending) |

**Status Filter Details** (Admins):

- **active**: Admins with `is_active = true` and `deleted_at = null`
- **inactive**: Admins with `is_active = false` and `deleted_at = null`

**Success Response** (200):

```json
{
  "success": true,
  "data": {
    "data": [
      {
        "uuid": "encoded-admin-uuid",
        "email": "admin@example.com",
        "username": "admin_user",
        "first_name": "Admin",
        "last_name": "User",
        "is_active": true,
        "is_verified": true,
        "deleted_at": null,
        "created_at": "2024-01-01T10:00:00Z",
        "updated_at": "2024-01-20T15:45:00Z",
        "active_plan": null,
        "active_since": null,
        "total_queries_consumed": 0,
        "recent_payment_status": null,
        "active_subscription_status": null
      }
    ],
    "total": 5,
    "page": 1,
    "limit": 20,
    "total_pages": 1
  }
}
```

## Response Data Fields

Each user object in the response includes:

| Field | Type | Description |
|-------|------|-------------|
| uuid | string | Encoded user UUID (for API requests) |
| email | string | User's email address |
| username | string | Unique username |
| first_name | string | User's first name |
| last_name | string | User's last name |
| is_active | boolean | Whether user account is active |
| is_verified | boolean | Whether user's email is verified |
| deleted_at | string \| null | Timestamp of soft deletion (if deleted) |
| created_at | string | User creation timestamp (ISO 8601) |
| updated_at | string | Last update timestamp (ISO 8601) |
| active_plan | string \| null | Name of active subscription plan |
| active_since | string \| null | When current subscription started (ISO 8601) |
| total_queries_consumed | number | Total AI queries made by user |
| recent_payment_status | string \| null | Latest payment status ('succeeded', 'failed', 'pending', 'refunded') |
| active_subscription_status | string \| null | Current subscription status ('ACTIVE', 'CANCELED', 'TRIALING', 'PAUSED', etc.) |

## Implementation Details

### Backend Architecture

#### Repository Method: `get_users_by_type_and_role_paginated()`

Located in: `app/repositories/user_repository.py`

```python
def get_users_by_type_and_role_paginated(
    self,
    user_type: int,
    role_name: str,
    skip: int = 0,
    limit: int = 20,
    email_search: Optional[str] = None,
    status: Optional[str] = None,
    order_by: str = "-created_at"
) -> tuple[List[User], int]
```

**Features**:
- Filters users by user_type and role through JOINs with UserRole and Role tables
- Supports email search with case-insensitive LIKE queries
- Handles payment status filtering for 'paid' and 'unpaid' statuses
- Applies ordering with support for ascending/descending
- Returns both filtered user list and total count for pagination

#### Route Handlers

**GET /api/v1/admin/users**: `get_all_users()` in `app/routes/v1/admin/user_routes.py`

- Validates admin access using AuthService
- Calls repository method with USER_TYPE_USER and role='user'
- Enriches user data with subscription, payment, and query information
- Returns paginated response

**GET /api/v1/admin/admins**: `get_all_admins()` in `app/routes/v1/admin/user_routes.py`

- Validates admin access using AuthService
- Calls repository method with USER_TYPE_USER and role='admin'
- Enriches user data with subscription, payment, and query information
- Returns paginated response

### Frontend Integration

#### API Client Method

Located in: `test-app/src/api/users.ts`

**Methods**:
- `getUsers()`: Fetch users with all filter options
- `getAdmins()`: Fetch admins with all filter options

Both methods support: pagination, email search, status filter, and sorting.

#### UI Component

Located in: `test-app/src/pages/UserSettings.tsx`

**Features**:
- Tabbed interface (Users tab / Admins tab)
- Email search input with search/clear buttons
- Status filter dropdown (different options for Users vs Admins tabs)
- Sort dropdown (created_at, email, first_name, last_name with ascending/descending)
- Data table with all relevant columns
- Pagination controls
- Action buttons (Activate/Delete)
- User details modal integration

## Usage Examples

### Example 1: Get Active Users Sorted by Email

```bash
curl -X GET "http://localhost:8000/api/v1/admin/users?page=1&limit=20&status=active&order_by=email" \
  -H "Authorization: Bearer <admin_token>"
```

### Example 2: Search for User by Email

```bash
curl -X GET "http://localhost:8000/api/v1/admin/users?email_search=john&page=1" \
  -H "Authorization: Bearer <admin_token>"
```

### Example 3: Get Paid Users Sorted by Creation Date (Newest First)

```bash
curl -X GET "http://localhost:8000/api/v1/admin/users?status=paid&order_by=-created_at&page=1" \
  -H "Authorization: Bearer <admin_token>"
```

### Example 4: Get All Admins

```bash
curl -X GET "http://localhost:8000/api/v1/admin/admins?page=1&limit=20" \
  -H "Authorization: Bearer <admin_token>"
```

### Frontend TypeScript Usage

```typescript
import { usersApi } from '../api/users'

// Fetch users with filters
const response = await usersApi.getUsers(
  1,                    // page
  20,                   // limit
  'john',               // emailSearch
  'active',             // status
  '-created_at'         // orderBy
)

if (response.success) {
  console.log(response.data.data)       // User list
  console.log(response.data.total_pages) // Total pages
}

// Fetch admins
const adminResponse = await usersApi.getAdmins(
  1,
  20,
  undefined,
  'active',
  'email'
)
```

## Error Handling

### Common Error Responses

**Unauthorized (401)**:
```json
{
  "success": false,
  "error_type": "ERROR_INVALID_TOKEN",
  "error_message": "Admin access required",
  "error_id": "GET_USERS_002"
}
```

**Server Error (500)**:
```json
{
  "success": false,
  "error_type": "ERROR_INTERNAL_SERVER_ERROR",
  "error_message": "Failed to fetch users: [error details]",
  "error_id": "GET_USERS_003"
}
```

## Database Query Optimization

The implementation uses:
- **DISTINCT**: To avoid duplicate rows from JOIN operations
- **joinedload()**: Eager loading of relationships to reduce N+1 queries
- **Index filtering**: on frequently filtered columns (user_type, email, is_active)

## Role and User Type Constants

```python
# User Types (from app/models/user.py)
USER_TYPE_USER = 1    # Regular users
USER_TYPE_BOT = 2     # Bot users

# Roles (from app/commands/ensure_user_roles.py)
'admin'               # Administrator role
'user'                # Standard user role
```

## Subscription and Payment Status Constants

```python
# Subscription Status (from app/models/subscription.py)
ACTIVE, CANCELED, PAST_DUE, TRIALING, PAUSED, PENDING, FAILURE, FUTURE_COMPLETE

# Payment Status (from app/models/payment.py)
PaymentStatus.SUCCEEDED  # Payment succeeded
PaymentStatus.FAILED     # Payment failed
PaymentStatus.PENDING    # Payment pending
PaymentStatus.REFUNDED   # Payment refunded
```

## Related Documentation

- User Model: `docs/models/USER_MODEL.md`
- Role Management: `docs/ROLE_MANAGEMENT_API.md`
- Subscription API: `docs/SUBSCRIPTION_MANAGEMENT.md`
- Payment System: `docs/PAYMENT_SYSTEM.md`

## Testing

### Unit Tests

Location: `test/unit/test_user_repository.py`

- Test filtering by user type and role
- Test payment status filtering
- Test email search
- Test ordering/sorting
- Test pagination

### Feature Tests

Location: `test/feature/test_user_management_api.py`

- Test GET /users endpoint authentication
- Test GET /users endpoint filtering
- Test GET /admins endpoint authentication
- Test GET /admins endpoint filtering
- Test response structure and data

### Example Test Command

```bash
pytest test/unit/test_user_repository.py -v
pytest test/feature/test_user_management_api.py -v
```

## Troubleshooting

### Issue: Empty User List Despite Users Existing

**Solution**: Ensure users have the correct user_type (USER_TYPE_USER = 1) and assigned role. Run:

```bash
python app/commands/ensure_user_roles.py
```

### Issue: Payment Status Filter Not Working

**Solution**: Verify that subscriptions are properly linked to payments with status field populated.

### Issue: Sorting Not Applied

**Solution**: Check that order_by value matches one of the supported fields: 'created_at', 'email', 'first_name', 'last_name'. Prefix with '-' for descending order.

## Security Considerations

- ✅ Admin-only access enforced via AuthService
- ✅ Email search uses parameterized queries (protection against SQL injection)
- ✅ UUID encoding prevents direct ID exposure
- ✅ Soft deletes maintain data integrity
- ✅ Role-based access ensures proper authorization

## Performance Notes

- Pagination limit capped at 100 to prevent large dataset transfers
- Database indexes on frequently queried columns (user_type, is_active, email)
- JOIN operations optimized with proper relationship loading
- DISTINCT clause used to eliminate duplicate rows from JOINs

## Files Modified/Created

**Backend**:
- ✅ `app/repositories/user_repository.py` - Added filtering methods
- ✅ `app/routes/v1/admin/user_routes.py` - Updated /users endpoint, added /admins endpoint

**Frontend**:
- ✅ `test-app/src/api/users.ts` - Added getAdmins method
- ✅ `test-app/src/pages/UserSettings.tsx` - Refactored to tabbed interface

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2024-01-29 | Initial implementation with role-based filtering, payment status filtering, and tabbed UI |

