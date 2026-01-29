# Cron Jobs API Documentation

## Overview

The Cron Jobs API provides administrative endpoints for managing and triggering scheduled background tasks in the Midora system. This feature allows administrators to manually execute cron jobs on-demand without waiting for their scheduled intervals.

## Table of Contents

1. [Introduction](#introduction)
2. [Architecture](#architecture)
3. [API Endpoints](#api-endpoints)
4. [Authentication & Authorization](#authentication--authorization)
5. [Request/Response Examples](#requestresponse-examples)
6. [Error Handling](#error-handling)
7. [Implementation Details](#implementation-details)
8. [Frontend Integration](#frontend-integration)
9. [Testing](#testing)
10. [Best Practices](#best-practices)

## Introduction

### Purpose

Cron jobs are scheduled tasks that run automatically at specified intervals to maintain system health and perform essential operations. The Cron Jobs API allows administrators to:

- Manually trigger all scheduled cron jobs immediately
- Monitor execution status and logs
- Test cron job functionality without waiting for scheduled times
- Ensure critical background tasks execute during maintenance windows

### Key Features

- **Admin-only Access**: Restricted to users with admin privileges
- **Real-time Execution**: Immediate job trigger without waiting for scheduler
- **Comprehensive Logging**: Execution status and results tracking
- **Error Handling**: Proper error responses with detailed error information
- **RESTful Design**: Follows REST principles for consistency

## Architecture

### System Components

```
Frontend (CronJobs Screen)
        ↓
API Client (cronJobsApi)
        ↓
Backend Route (POST /api/v1/admin/trigger-cron-jobs)
        ↓
Authentication Service (Admin verification)
        ↓
Cron Jobs Runner (run_all_cron_jobs)
        ↓
Individual Cron Job Commands
        ↓
Database & External Services
```

### Cron Jobs Included

The system includes the following background tasks:

1. **Subscription Payment Reminders** (`subscription_payment_reminders_command`)
   - Sends payment due notifications to users
   - Executes before payment deadline

2. **Subscription Past Due Updater** (`subscription_past_due_updater_command`)
   - Updates subscription status to past due
   - Marks expired subscriptions

3. **Subscription Overdue Reminders** (`subscription_overdue_reminders_command`)
   - Sends reminder emails for overdue payments
   - Escalates payment follow-ups

4. **Subscription Future Complete Finalizer** (`subscription_future_complete_finalizer_command`)
   - Finalizes subscriptions scheduled for completion
   - Transitions subscription states

5. **WebSocket Message Sender** (`websocket_message_sender_command`)
   - Broadcasts real-time messages to connected clients
   - Manages pending message queue

## API Endpoints

### Trigger Cron Jobs

Manually execute all scheduled cron jobs.

**Endpoint:**
```
POST /api/v1/admin/trigger-cron-jobs
```

**Authentication:**
- Required: Yes
- Type: Bearer Token (JWT)
- Scope: Admin privileges required

**Request Headers:**
```
Authorization: Bearer {access_token}
Content-Type: application/json
```

**Request Body:**
```json
{}
```

**Success Response (200 OK):**
```json
{
  "success": true,
  "data": {
    "message": "All cron jobs have been triggered successfully."
  }
}
```

**Error Responses:**

*Unauthorized (401):*
```json
{
  "success": false,
  "error_type": "UNAUTHENTICATED",
  "error_message": "Authentication required. Please log in to continue.",
  "error_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

*Forbidden (403):*
```json
{
  "success": false,
  "error_type": "ADMIN_ACCESS_REQUIRED",
  "error_message": "Admin access is required to trigger cron jobs.",
  "error_id": "550e8400-e29b-41d4-a716-446655440001"
}
```

*Server Error (500):*
```json
{
  "success": false,
  "error_type": "INTERNAL_SERVER_ERROR",
  "error_message": "Failed to trigger cron jobs. Please try again later.",
  "error_id": "550e8400-e29b-41d4-a716-446655440002"
}
```

## Authentication & Authorization

### Required Roles

- **Admin**: Full access to trigger cron jobs

### Auth Flow

1. User authenticates and receives JWT access token
2. Token is included in `Authorization` header
3. Backend validates token using `AuthService.require_admin_access()`
4. If user lacks admin privileges, endpoint returns 403 Forbidden
5. If token is invalid/expired, endpoint returns 401 Unauthorized

### Implementation

```python
auth_service = AuthService(db)
user_info = auth_service.require_admin_access(access_token)

if not user_info:
    raise_http_exception(
        error_type=ERROR_ADMIN_ACCESS_REQUIRED,
        custom_message="Admin access is required to trigger cron jobs."
    )
```

## Request/Response Examples

### cURL Example

```bash
curl -X POST https://api.example.com/api/v1/admin/trigger-cron-jobs \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..." \
  -H "Content-Type: application/json"
```

### Python Example

```python
import requests

url = "https://api.example.com/api/v1/admin/trigger-cron-jobs"
headers = {
    "Authorization": "Bearer {access_token}",
    "Content-Type": "application/json"
}

response = requests.post(url, headers=headers)

if response.status_code == 200:
    data = response.json()
    print(f"Success: {data['data']['message']}")
else:
    error = response.json()
    print(f"Error: {error['error_message']}")
```

### JavaScript/TypeScript Example

```typescript
import { cronJobsApi } from './api/cron-jobs'

try {
  const response = await cronJobsApi.triggerCronJobs()
  
  if (response.success && response.data) {
    console.log(response.data.message)
  } else {
    console.error(response.error_message)
  }
} catch (error) {
  console.error('Failed to trigger cron jobs:', error)
}
```

## Error Handling

### Error Codes Reference

| Error Type | HTTP Status | Description |
|---|---|---|
| `UNAUTHENTICATED` | 401 | User is not authenticated |
| `ADMIN_ACCESS_REQUIRED` | 403 | User lacks admin privileges |
| `INVALID_TOKEN` | 401 | JWT token is invalid or malformed |
| `TOKEN_EXPIRED` | 401 | JWT token has expired |
| `INTERNAL_SERVER_ERROR` | 500 | Server error during execution |

### Error Response Structure

```json
{
  "success": false,
  "error_type": "ERROR_TYPE_CONSTANT",
  "error_message": "Human-readable error message",
  "error_id": "unique-error-id-for-tracking"
}
```

### Best Practices for Error Handling

1. **Check `success` field** before accessing `data`
2. **Log `error_id`** for debugging and support
3. **Display `error_message`** to end users
4. **Retry logic**: Implement exponential backoff for 500 errors
5. **Handle auth errors**: Refresh token or redirect to login for 401/403

## Implementation Details

### Backend Implementation

**File:** `app/routes/v1/admin/app_routes.py`

```python
from fastapi import APIRouter, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.auth_service import AuthService
from app.commands.cron.run_cron_jobs import run_all_cron_jobs

router = APIRouter()
security = HTTPBearer()

@router.post("/trigger-cron-jobs")
def trigger_cron_jobs(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    auth_service = AuthService(db)
    user_info = auth_service.require_admin_access(credentials.credentials)
    
    if not user_info:
        raise_http_exception(ERROR_ADMIN_ACCESS_REQUIRED)
    
    run_all_cron_jobs()
    return create_message_response("All cron jobs have been triggered successfully.")
```

### Route Registration

Routes are registered in `app/routes/routes.py`:

```python
from app.routes.v1.admin.app_routes import router as admin_app_router

router.include_router(admin_app_router, prefix="/admin", tags=["Admin - App Management"])
```

### Cron Jobs Runner

**File:** `app/commands/cron/run_cron_jobs.py`

Executes all cron jobs with error isolation:

```python
def run_all_cron_jobs():
    try:
        subscription_payment_reminders_command()
    except Exception as e:
        logger.error(f"Error in payment reminders cron job: {str(e)}")
    
    # ... other jobs ...
```

## Frontend Integration

### API Client

**File:** `test-app/src/api/cron-jobs.ts`

```typescript
class CronJobsApi {
  async triggerCronJobs(): Promise<ApiResponse<CronJobsResponse>> {
    return apiClient.post<CronJobsResponse>('/api/v1/admin/trigger-cron-jobs', {})
  }
}

export const cronJobsApi = new CronJobsApi()
```

### UI Component

**File:** `test-app/src/pages/CronJobs.tsx`

Features:
- Trigger button with loading state
- Success/error message display
- Execution log history
- Real-time feedback
- Admin-only access

### Integration in App

**File:** `test-app/src/App.tsx`

```typescript
import CronJobs from './pages/CronJobs'

// Route configuration
<Route path="cron-jobs" element={<CronJobs />} />
```

**Navigation:** `test-app/src/pages/Dashboard.tsx`

Added to navigation menu with icon and styling.

## Testing

### Unit Test Example

**File:** `test/unit/test_cron_jobs_api.py`

```python
import pytest
from fastapi.testclient import TestClient
from app.main import app
from unittest.mock import patch, MagicMock

client = TestClient(app)

def test_trigger_cron_jobs_success():
    """Test successful cron jobs trigger with admin user"""
    with patch('app.routes.v1.admin.app_routes.AuthService') as mock_auth:
        mock_auth.return_value.require_admin_access.return_value = {
            'email': 'admin@example.com',
            'id': 1
        }
        
        response = client.post(
            '/api/v1/admin/trigger-cron-jobs',
            headers={'Authorization': f'Bearer {valid_token}'}
        )
        
        assert response.status_code == 200
        assert response.json()['success'] is True
        assert 'message' in response.json()['data']

def test_trigger_cron_jobs_unauthorized():
    """Test cron jobs trigger with invalid token"""
    response = client.post(
        '/api/v1/admin/trigger-cron-jobs',
        headers={'Authorization': 'Bearer invalid_token'}
    )
    
    assert response.status_code == 401
    assert response.json()['success'] is False
    assert 'UNAUTHENTICATED' in response.json()['error_type']

def test_trigger_cron_jobs_forbidden():
    """Test cron jobs trigger without admin privileges"""
    with patch('app.routes.v1.admin.app_routes.AuthService') as mock_auth:
        mock_auth.return_value.require_admin_access.return_value = None
        
        response = client.post(
            '/api/v1/admin/trigger-cron-jobs',
            headers={'Authorization': f'Bearer {user_token}'}
        )
        
        assert response.status_code == 403
        assert response.json()['success'] is False
        assert 'ADMIN_ACCESS_REQUIRED' in response.json()['error_type']
```

### Running Tests

```bash
pytest test/unit/test_cron_jobs_api.py -v
pytest test/unit/test_cron_jobs_api.py::test_trigger_cron_jobs_success -v
```

## Best Practices

### For Administrators

1. **Monitor Logs**: Check logs after manual trigger to ensure all jobs completed
2. **Scheduled Execution**: Don't rely solely on manual triggers; ensure automatic scheduling is active
3. **Error Investigation**: Review error logs if cron jobs fail
4. **Access Control**: Limit admin accounts; audit admin access regularly
5. **Testing**: Use this API to test cron jobs during development

### For Developers

1. **Error Isolation**: Each cron job is wrapped in try-catch to prevent cascading failures
2. **Logging**: Always log job execution start and completion
3. **Idempotency**: Design cron jobs to be safe to run multiple times
4. **Performance**: Monitor job execution time, especially for large datasets
5. **Documentation**: Keep job documentation up-to-date with any changes

### Security Considerations

1. **Admin-Only Access**: This endpoint is restricted to admin users
2. **Token Validation**: Always validate JWT tokens before allowing access
3. **Rate Limiting**: Consider adding rate limiting for this endpoint
4. **Audit Logging**: Log all cron job triggers with admin user information
5. **HTTPS Only**: Ensure all API calls use HTTPS in production

### Performance Tips

1. **Job Execution Time**: Monitor execution time to identify bottlenecks
2. **Database Queries**: Optimize queries in cron jobs
3. **Batch Processing**: Process large datasets in batches when possible
4. **Resource Management**: Monitor CPU and memory usage during execution
5. **Error Handling**: Implement proper error handling to prevent resource leaks

## Troubleshooting

### Common Issues

**Issue: 401 Unauthorized Error**
- Verify JWT token is valid and not expired
- Check token is passed in Authorization header
- Ensure token includes admin role claims

**Issue: 403 Forbidden Error**
- Verify user account has admin role
- Check role assignment in database
- Ensure auth service is correctly configured

**Issue: 500 Internal Server Error**
- Check backend logs for detailed error messages
- Verify database connectivity
- Ensure cron job commands are properly imported
- Review error_id in response for tracking

**Issue: Cron Jobs Not Executing**
- Verify no exceptions in cron job code
- Check database constraints and permissions
- Ensure external services (email, webhooks) are accessible
- Review job logic for potential infinite loops

## Related Documentation

- [Authentication & Authorization Guide](./ADMIN_USER_CREATION.md)
- [System Logs API](./SYSTEM_LOGS_API.md) (if available)
- [Admin Routes Overview](./ADMIN_USER_CREATION_SUMMARY.md)
- [Error Handling Guide](./ERROR_HANDLING.md) (if available)

## Version History

| Version | Date | Changes |
|---|---|---|
| 1.0 | 2026-01-28 | Initial implementation with cron job trigger endpoint |

## Support & Contact

For issues or questions:
1. Check logs: `logs/error/error.log`
2. Review error_id from API response
3. Contact development team with error_id and user information
4. Check application documentation and guides

