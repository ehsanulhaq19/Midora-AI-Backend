# Analytics API Documentation

## Overview

The Analytics API provides comprehensive system-wide metrics and analytics data for administrators. It tracks user activity, query usage, subscription status, and other key performance indicators. The API has been refactored to separate user-specific metrics into a dedicated endpoint for better organizational clarity and independent date range filtering.

## Features

- **Overall Metrics**: System-wide user count, active users, total queries, and active subscriptions
- **Query Metrics**: Detailed query usage analytics including success rates and failure tracking
- **Subscription Metrics**: Subscription status breakdown with trialing, canceled, and paused counts
- **User Metrics**: User-specific analytics including verified users, active users, and inactive user counts
- **Date Range Filtering**: Optional date range filtering for all metrics to analyze specific periods
- **Admin Only Access**: All endpoints require admin authentication and authorization

## API Endpoints

### 1. Get Overall Analytics

**Endpoint**: `GET /api/v1/admin/analytics`

**Description**: Retrieve overall, query, and subscription metrics. Does not include user-specific metrics.

**Authentication**: Required (Admin only)

**Parameters**:
- `start_date` (query, optional): Start date in ISO format (YYYY-MM-DD or ISO datetime)
- `end_date` (query, optional): End date in ISO format (YYYY-MM-DD or ISO datetime)

**Headers**:
```
Authorization: Bearer <admin_token>
```

**Success Response** (200):
```json
{
  "success": true,
  "data": {
    "overall_metrics": {
      "total_users": 150,
      "active_users": 120,
      "total_queries": 5000,
      "active_subscriptions": 85,
      "date_range": {
        "start_date": "2024-01-01T00:00:00+00:00",
        "end_date": "2024-01-31T23:59:59+00:00"
      }
    },
    "query_metrics": {
      "total_queries": 5000,
      "successful_queries": 4750,
      "failed_queries": 250,
      "success_rate": 95.0,
      "date_range": {
        "start_date": "2024-01-01T00:00:00+00:00",
        "end_date": "2024-01-31T23:59:59+00:00"
      }
    },
    "subscription_metrics": {
      "active_subscriptions": 85,
      "all_active_subscriptions": 90,
      "trialing_subscriptions": 20,
      "canceled_subscriptions": 15,
      "paused_subscriptions": 5,
      "date_range": {
        "start_date": "2024-01-01T00:00:00+00:00",
        "end_date": "2024-01-31T23:59:59+00:00"
      }
    }
  }
}
```

**Error Response** (401):
```json
{
  "success": false,
  "error_type": "ERROR_INVALID_TOKEN",
  "error_message": "Admin access required",
  "error_id": "GET_ANALYTICS_002"
}
```

**Error Response** (400):
```json
{
  "success": false,
  "error_type": "ERROR_INVALID_PARAMETER",
  "error_message": "Invalid date format: ...",
  "error_id": "GET_ANALYTICS_003"
}
```

### 2. Get User Metrics

**Endpoint**: `GET /api/v1/admin/analytics/user-metrics`

**Description**: Retrieve user-specific metrics including user counts, verified users, active users, and inactive users. This endpoint has independent date range filtering to analyze user metrics for specific periods.

**Authentication**: Required (Admin only)

**Parameters**:
- `start_date` (query, optional): Start date in ISO format (YYYY-MM-DD or ISO datetime)
- `end_date` (query, optional): End date in ISO format (YYYY-MM-DD or ISO datetime)

**Headers**:
```
Authorization: Bearer <admin_token>
```

**Success Response** (200):
```json
{
  "success": true,
  "data": {
    "total_users": 150,
    "active_users": 120,
    "verified_users": 100,
    "inactive_users": 30,
    "date_range": {
      "start_date": "2024-01-01T00:00:00+00:00",
      "end_date": "2024-01-31T23:59:59+00:00"
    }
  }
}
```

**Error Response** (401):
```json
{
  "success": false,
  "error_type": "ERROR_INVALID_TOKEN",
  "error_message": "Admin access required",
  "error_id": "GET_USER_METRICS_002"
}
```

**Error Response** (400):
```json
{
  "success": false,
  "error_type": "ERROR_INVALID_PARAMETER",
  "error_message": "Invalid date format: ...",
  "error_id": "GET_USER_METRICS_003"
}
```

## Metrics Definitions

### Overall Metrics

- **total_users**: Total count of all users in the system
- **active_users**: Count of users with `is_active = True` and not deleted
- **total_queries**: Count of all queries made by users
- **active_subscriptions**: Count of subscriptions with status = ACTIVE within the date range

### Query Metrics

- **total_queries**: Total count of queries
- **successful_queries**: Count of queries with status = SUCCESS
- **failed_queries**: Count of queries that failed (total - successful)
- **success_rate**: Percentage of successful queries (successful / total * 100)

### Subscription Metrics

- **active_subscriptions**: Count of subscriptions with status = ACTIVE within the date range
- **all_active_subscriptions**: Count of subscriptions with status = ACTIVE or FUTURE_COMPLETE
- **trialing_subscriptions**: Count of subscriptions with status = TRIALING
- **canceled_subscriptions**: Count of subscriptions with status = CANCELED
- **paused_subscriptions**: Count of subscriptions with status = PAUSED

### User Metrics

- **total_users**: Total count of users created within the date range
- **active_users**: Count of active users (is_active = True, not deleted) within the date range
- **verified_users**: Count of users with is_verified = True within the date range
- **inactive_users**: Count of inactive users (total_users - active_users)

## Date Range Filtering

### Format

Dates should be provided in ISO 8601 format:
- `YYYY-MM-DD` (e.g., `2024-01-01`)
- `YYYY-MM-DDTHH:mm:ss` (e.g., `2024-01-01T12:30:00`)
- `YYYY-MM-DDTHH:mm:ss+HH:mm` (e.g., `2024-01-01T12:30:00+00:00`)

### Behavior

- If both `start_date` and `end_date` are provided, metrics are filtered for records created between these dates (inclusive)
- If only one date is provided, both are required (validation will fail)
- If neither date is provided, all-time metrics are returned
- The API automatically handles timezone conversion using ISO 8601 format

## Implementation Details

### Service Layer

The `AnalyticsService` handles all business logic:

```python
class AnalyticsService:
    def get_analytics_metrics(self, start_date: Optional[datetime] = None, end_date: Optional[datetime] = None) -> Dict[str, Any]
    def get_user_metrics(self, start_date: Optional[datetime] = None, end_date: Optional[datetime] = None) -> Dict[str, Any]
    def get_query_metrics(self, start_date: Optional[datetime] = None, end_date: Optional[datetime] = None) -> Dict[str, Any]
    def get_subscription_metrics(self, start_date: Optional[datetime] = None, end_date: Optional[datetime] = None) -> Dict[str, Any]
```

### Repository Layer

The `AnalyticsRepository` handles all database operations and aggregations:

```python
class AnalyticsRepository:
    # Overall metrics methods
    def get_total_users(self) -> int
    def get_active_users(self) -> int
    def get_total_queries(self) -> int
    def get_total_active_subscriptions(self) -> int
    
    # Date range filtered methods
    def get_total_users_by_date_range(self, start_date: datetime, end_date: datetime) -> int
    def get_active_users_by_date_range(self, start_date: datetime, end_date: datetime) -> int
    def get_verified_users_by_date_range(self, start_date: datetime, end_date: datetime) -> int
    # ... and more
```

### Route Handler

Routes are defined in `app/routes/v1/admin/analytics_routes.py`:

```python
@router.get("/analytics", response_model=SuccessResponse)
async def get_analytics(start_date: str = Query(None), end_date: str = Query(None), ...)

@router.get("/analytics/user-metrics", response_model=SuccessResponse)
async def get_user_metrics(start_date: str = Query(None), end_date: str = Query(None), ...)
```

## Usage Examples

### Example 1: Get Overall Analytics for January 2024

```bash
curl -X GET "http://localhost:8000/api/v1/admin/analytics?start_date=2024-01-01&end_date=2024-01-31" \
  -H "Authorization: Bearer <admin_token>"
```

### Example 2: Get User Metrics for a Specific Date Range

```bash
curl -X GET "http://localhost:8000/api/v1/admin/analytics/user-metrics?start_date=2024-01-01T00:00:00&end_date=2024-01-31T23:59:59" \
  -H "Authorization: Bearer <admin_token>"
```

### Example 3: Get All-Time Analytics

```bash
curl -X GET "http://localhost:8000/api/v1/admin/analytics" \
  -H "Authorization: Bearer <admin_token>"
```

## Error Handling

All API errors follow the standardized error response format:

```json
{
  "success": false,
  "error_type": "ERROR_TYPE",
  "error_message": "Human readable error message",
  "error_id": "UNIQUE_ERROR_ID"
}
```

### Common Error Types

- **ERROR_INVALID_TOKEN**: Missing or invalid authentication token
- **ERROR_INVALID_PARAMETER**: Invalid date format or other parameter issues
- **ERROR_INTERNAL_SERVER_ERROR**: Server-side error during metric calculation

## Integration with Frontend

The test-app includes Analytics dashboard components that consume these APIs:

- `Analytics.tsx`: Main analytics dashboard component
- `api/analytics.ts`: API client for both endpoints

### Frontend Features

- Separate date range filters for overall metrics and user metrics
- Real-time metric cards with calculated percentages
- Responsive grid layout for different screen sizes
- Error handling and loading states

## Separation of Concerns

The refactoring separates user metrics into a dedicated endpoint to:

1. **Improve Organization**: User-specific analytics are isolated from overall system metrics
2. **Enable Independent Filtering**: User metrics can have different date ranges than other metrics
3. **Enhance Scalability**: Each endpoint can be independently scaled or cached
4. **Simplify Maintenance**: Changes to user metrics don't affect other analytics endpoints
5. **Better Documentation**: Each endpoint has focused documentation and clear purpose

## Related Files

- `app/routes/v1/admin/analytics_routes.py`: API route handlers
- `app/services/analytics_service.py`: Business logic
- `app/repositories/analytics_repository.py`: Database operations
- `test-app/src/pages/Analytics.tsx`: Frontend dashboard
- `test-app/src/api/analytics.ts`: Frontend API client
- `test/feature/test_analytics.py`: Feature tests
- `test/unit/test_analytics_repository.py`: Unit tests

## Testing

Comprehensive test coverage includes:

- Feature tests for API endpoint integration
- Unit tests for service layer business logic
- Unit tests for repository layer database operations
- Frontend component tests for UI rendering and interactions

## Authentication & Authorization

All endpoints require:

1. **Authentication**: Valid JWT token in Authorization header with format `Bearer <token>`
2. **Authorization**: Admin role (enforced by `auth_service.require_admin_access()`)

The system uses role-based access control (RBAC) to ensure only administrators can access analytics data.

