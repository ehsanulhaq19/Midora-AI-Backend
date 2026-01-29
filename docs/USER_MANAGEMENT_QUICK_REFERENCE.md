# User Management - Quick Reference

## API Endpoints Summary

| Endpoint | Method | Purpose | Role Filter | Status Filters |
|----------|--------|---------|-------------|----------------|
| `/api/v1/admin/users` | GET | Get regular users | user | active, inactive, paid, unpaid |
| `/api/v1/admin/admins` | GET | Get admin users | admin | active, inactive |

## Query Parameters

### Common Parameters (Both Endpoints)

```
page=1                              # Page number (default: 1)
limit=20                            # Records per page (default: 20, max: 100)
email_search=john                   # Search by email (optional)
status=active|inactive              # Status filter (optional)
order_by=-created_at                # Sort field with direction (optional)
```

### Status Values

**For /users (Regular Users)**:
- `active` - User is active and not deleted
- `inactive` - User is inactive and not deleted
- `paid` - User has ACTIVE subscription status
- `unpaid` - User has PAST_DUE subscription status (payment overdue)

**For /admins (Admin Users)**:
- `active` - Admin is active and not deleted
- `inactive` - Admin is inactive and not deleted

### Order By Values

All endpoints support:
- `created_at` - Creation date ascending
- `-created_at` - Creation date descending (default)
- `email` - Email ascending
- `-email` - Email descending
- `first_name` - First name ascending
- `-first_name` - First name descending
- `last_name` - Last name ascending
- `-last_name` - Last name descending

## cURL Examples

### Get Active Users Page 1

```bash
curl -X GET "http://localhost:8000/api/v1/admin/users?page=1&limit=20&status=active" \
  -H "Authorization: Bearer <token>"
```

### Search Users by Email

```bash
curl -X GET "http://localhost:8000/api/v1/admin/users?email_search=john&page=1" \
  -H "Authorization: Bearer <token>"
```

### Get Paid Users Sorted by Email

```bash
curl -X GET "http://localhost:8000/api/v1/admin/users?status=paid&order_by=email&page=1" \
  -H "Authorization: Bearer <token>"
```

### Get All Admins Sorted by Last Name (Descending)

```bash
curl -X GET "http://localhost:8000/api/v1/admin/admins?order_by=-last_name&page=1" \
  -H "Authorization: Bearer <token>"
```

## Frontend API Usage

### TypeScript

```typescript
import { usersApi } from '../api/users'

// Get users
const response = await usersApi.getUsers(
  page,           // number
  limit,          // number (optional, default 20)
  emailSearch,    // string (optional)
  status,         // string (optional)
  orderBy         // string (optional)
)

// Get admins
const adminResponse = await usersApi.getAdmins(
  page,           // number
  limit,          // number (optional, default 20)
  emailSearch,    // string (optional)
  status,         // string (optional)
  orderBy         // string (optional)
)

// Handle response
if (response.success) {
  const users = response.data.data
  const total = response.data.total
  const totalPages = response.data.total_pages
}
```

## Response Structure

### Success Response

```json
{
  "success": true,
  "data": {
    "data": [
      {
        "uuid": "encoded-uuid",
        "email": "user@example.com",
        "username": "user123",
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

### Error Response

```json
{
  "success": false,
  "error_type": "ERROR_INVALID_TOKEN",
  "error_message": "Admin access required",
  "error_id": "GET_USERS_002"
}
```

## User Settings UI

### Tab 1: Users Tab

- **Filters**: Email search, Status (active/inactive/paid/unpaid), Sort by
- **Columns**: Email, Name, Plan, Queries, Payment, Status, Actions
- **Status Colors**: Green (Active), Red (Deleted), Gray (Inactive)

### Tab 2: Admins Tab

- **Filters**: Email search, Status (active/inactive), Sort by
- **Columns**: Email, Name, Plan, Queries, Status, Actions
- **Status Colors**: Green (Active), Red (Deleted), Gray (Inactive)

## Implementation Files

### Backend

```
app/repositories/user_repository.py
  └─ get_users_by_type_and_role_paginated()

app/routes/v1/admin/user_routes.py
  ├─ GET /users (updated)
  └─ GET /admins (new)
```

### Frontend

```
test-app/src/api/users.ts
  ├─ getUsers()  (updated with filters)
  └─ getAdmins() (new)

test-app/src/pages/UserSettings.tsx
  └─ Tabbed interface with both endpoints
```

## Status Filter Logic

### Active Filter
```python
User.is_active == True AND User.deleted_at == None
```

### Inactive Filter
```python
User.is_active == False AND User.deleted_at == None
```

### Paid Filter (Users Only)
```python
Subscription.status == ACTIVE AND 
Payment.status == SUCCEEDED
```

### Unpaid Filter (Users Only)
```python
Subscription.status == PAST_DUE
```

## Database Queries

### User Type Constants
```python
USER_TYPE_USER = 1    # Regular users
USER_TYPE_BOT = 2     # Bot users
```

### Role Names
```python
'user'      # Regular user role
'admin'     # Administrator role
```

### Subscription Status Values
```python
ACTIVE, CANCELED, PAST_DUE, TRIALING, PAUSED, 
PENDING, FAILURE, FUTURE_COMPLETE
```

### Payment Status Values
```python
succeeded   # Payment succeeded
failed      # Payment failed
pending     # Payment pending
refunded    # Payment refunded
```

## Common Issues & Solutions

| Issue | Solution |
|-------|----------|
| Empty user list | Run `ensure_user_roles.py` to assign roles |
| Paid/Unpaid not working | Check subscription and payment records exist |
| Sorting not working | Verify order_by value matches allowed fields |
| Email search not working | Check email field has correct data |
| Pagination not working | Verify page and limit parameters are integers |

## Performance Tips

- ✅ Limit results to 20-50 per page for best performance
- ✅ Use email_search for large datasets instead of fetching all
- ✅ Use status filters to reduce result sets
- ✅ Cache responses client-side when possible

## Security

- ✅ Admin authentication required on all endpoints
- ✅ UUID encoding prevents direct ID exposure
- ✅ Email search uses parameterized queries
- ✅ Soft deletes maintain data integrity
- ✅ Role-based access control enforced

## Related Documentation

- Full API Docs: `USER_MANAGEMENT_API.md`
- Role Management: `ROLE_MANAGEMENT_API.md`
- Subscription API: `SUBSCRIPTION_MANAGEMENT.md`
- Payment System: `PAYMENT_SYSTEM.md`

