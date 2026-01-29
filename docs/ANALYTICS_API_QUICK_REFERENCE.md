# Analytics API Quick Reference

## Endpoints Summary

| Endpoint | Method | Purpose | Auth | Returns |
|----------|--------|---------|------|---------|
| `/api/v1/admin/analytics` | GET | Overall, query, and subscription metrics | Admin | Overall, query, subscription metrics with optional date filtering |
| `/api/v1/admin/analytics/user-metrics` | GET | User-specific metrics | Admin | Total users, active users, verified users, inactive users with optional date filtering |

## Request Parameters

Both endpoints accept the same optional query parameters:

```
GET /api/v1/admin/analytics?start_date=2024-01-01&end_date=2024-01-31
GET /api/v1/admin/analytics/user-metrics?start_date=2024-01-01&end_date=2024-01-31
```

### Parameter Format

- **start_date**: ISO 8601 format (YYYY-MM-DD or YYYY-MM-DDTHH:mm:ss)
- **end_date**: ISO 8601 format (YYYY-MM-DD or YYYY-MM-DDTHH:mm:ss)
- Both are optional; if omitted, returns all-time metrics

## Response Format

### Success (200 OK)

```json
{
  "success": true,
  "data": {
    // Metrics data specific to the endpoint
  }
}
```

### Authentication Error (401 Unauthorized)

```json
{
  "success": false,
  "error_type": "ERROR_INVALID_TOKEN",
  "error_message": "Admin access required",
  "error_id": "GET_ANALYTICS_002"
}
```

### Invalid Parameters (400 Bad Request)

```json
{
  "success": false,
  "error_type": "ERROR_INVALID_PARAMETER",
  "error_message": "Invalid date format: ...",
  "error_id": "GET_ANALYTICS_003"
}
```

### Server Error (500 Internal Server Error)

```json
{
  "success": false,
  "error_type": "ERROR_INTERNAL_SERVER_ERROR",
  "error_message": "Failed to fetch analytics metrics: ...",
  "error_id": "GET_ANALYTICS_001"
}
```

## cURL Examples

### Get All-Time Overall Analytics

```bash
curl -X GET "http://localhost:8000/api/v1/admin/analytics" \
  -H "Authorization: Bearer <admin_token>"
```

### Get Overall Analytics for January 2024

```bash
curl -X GET "http://localhost:8000/api/v1/admin/analytics?start_date=2024-01-01&end_date=2024-01-31" \
  -H "Authorization: Bearer <admin_token>"
```

### Get All-Time User Metrics

```bash
curl -X GET "http://localhost:8000/api/v1/admin/analytics/user-metrics" \
  -H "Authorization: Bearer <admin_token>"
```

### Get User Metrics for Specific Date Range

```bash
curl -X GET "http://localhost:8000/api/v1/admin/analytics/user-metrics?start_date=2024-01-01T00:00:00&end_date=2024-01-31T23:59:59" \
  -H "Authorization: Bearer <admin_token>"
```

## TypeScript Integration (Frontend)

### Import the API Client

```typescript
import { analyticsApi, AnalyticsData, UserMetricsData } from '../api/analytics'
```

### Fetch Overall Analytics

```typescript
try {
  const response = await analyticsApi.getAnalytics(startDate, endDate)
  if (response.success) {
    const data: AnalyticsData = response.data
    console.log(data.overall_metrics)
  }
} catch (error) {
  console.error('Error fetching analytics:', error)
}
```

### Fetch User Metrics

```typescript
try {
  const response = await analyticsApi.getUserMetrics(startDate, endDate)
  if (response.success) {
    const data: UserMetricsData = response.data
    console.log(data.total_users)
  }
} catch (error) {
  console.error('Error fetching user metrics:', error)
}
```

## Data Fields Explanation

### Overall Metrics
- **total_users**: Total number of registered users
- **active_users**: Users with is_active = true
- **total_queries**: Total AI queries made
- **active_subscriptions**: Count of active subscriptions

### Query Metrics
- **total_queries**: Total queries executed
- **successful_queries**: Queries with success status
- **failed_queries**: Queries that failed
- **success_rate**: Percentage of successful queries (0-100)

### Subscription Metrics
- **active_subscriptions**: Active subscriptions in date range
- **all_active_subscriptions**: Active + future-complete subscriptions
- **trialing_subscriptions**: Trial subscriptions
- **canceled_subscriptions**: Canceled subscriptions
- **paused_subscriptions**: Paused subscriptions

### User Metrics
- **total_users**: Total users created in date range
- **active_users**: Active users in date range
- **verified_users**: Email-verified users in date range
- **inactive_users**: Inactive users (total - active)

## Authentication

All endpoints require a valid JWT token with admin role:

```
Authorization: Bearer <your_jwt_token>
```

The token must contain admin role claim for authorization to succeed.

## Date Range Behavior

| Scenario | Behavior |
|----------|----------|
| No dates provided | Returns all-time metrics |
| start_date only | Error - both required |
| end_date only | Error - both required |
| Both dates provided | Returns metrics for that period (inclusive) |
| Invalid format | 400 error with format explanation |

## Common Integration Patterns

### Pattern 1: Dashboard with Separate Filters

```typescript
const [analyticsData, setAnalyticsData] = useState(null)
const [userMetricsData, setUserMetricsData] = useState(null)
const [analyticsDateRange, setAnalyticsDateRange] = useState({ start: '', end: '' })
const [userMetricsDateRange, setUserMetricsDateRange] = useState({ start: '', end: '' })

// Fetch analytics
const fetchAnalytics = async () => {
  const response = await analyticsApi.getAnalytics(
    analyticsDateRange.start,
    analyticsDateRange.end
  )
  setAnalyticsData(response.data)
}

// Fetch user metrics separately
const fetchUserMetrics = async () => {
  const response = await analyticsApi.getUserMetrics(
    userMetricsDateRange.start,
    userMetricsDateRange.end
  )
  setUserMetricsData(response.data)
}
```

### Pattern 2: Combined Loading State

```typescript
const [loading, setLoading] = useState(false)

const fetchAllMetrics = async () => {
  setLoading(true)
  try {
    const [analyticsRes, userMetricsRes] = await Promise.all([
      analyticsApi.getAnalytics(startDate, endDate),
      analyticsApi.getUserMetrics(userStartDate, userEndDate)
    ])
    setAnalyticsData(analyticsRes.data)
    setUserMetricsData(userMetricsRes.data)
  } finally {
    setLoading(false)
  }
}
```

## Error Handling Best Practices

```typescript
const handleFetchAnalytics = async () => {
  try {
    const response = await analyticsApi.getAnalytics(startDate, endDate)
    
    if (!response.success) {
      // Handle API error
      console.error(`Error: ${response.error_message}`)
      setError(response.error_message)
      return
    }
    
    // Process successful response
    setAnalyticsData(response.data)
    setError(null)
  } catch (error) {
    // Handle network error
    console.error('Network error:', error)
    setError('Failed to fetch analytics. Please try again.')
  }
}
```

## Files to Review

- **Backend API**: `/app/routes/v1/admin/analytics_routes.py`
- **API Client**: `/test-app/src/api/analytics.ts`
- **UI Component**: `/test-app/src/pages/Analytics.tsx`
- **Documentation**: `/docs/ANALYTICS_API.md`
- **Tests**: `/test/unit/test_analytics_service.py`, `/test/feature/test_analytics_api.py`

## Support & Documentation

For detailed information:
- Full API docs: `docs/ANALYTICS_API.md`
- Implementation summary: `docs/ANALYTICS_API_REFACTORING_SUMMARY.md`
- Unit tests: `test/unit/test_analytics_service.py`
- Feature tests: `test/feature/test_analytics_api.py`

