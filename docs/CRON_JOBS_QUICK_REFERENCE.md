# Cron Jobs Quick Reference

## API Endpoint

```
POST /api/v1/admin/trigger-cron-jobs
```

## Authentication

```javascript
Authorization: Bearer {jwt_token}
```

## Success Response

```json
{
  "success": true,
  "data": {
    "message": "All cron jobs have been triggered successfully."
  }
}
```

## Error Responses

### 401 Unauthorized
```json
{
  "success": false,
  "error_type": "UNAUTHENTICATED",
  "error_message": "Authentication required. Please log in to continue.",
  "error_id": "..."
}
```

### 403 Forbidden
```json
{
  "success": false,
  "error_type": "ADMIN_ACCESS_REQUIRED",
  "error_message": "Admin access is required to trigger cron jobs.",
  "error_id": "..."
}
```

### 500 Server Error
```json
{
  "success": false,
  "error_type": "INTERNAL_SERVER_ERROR",
  "error_message": "Failed to trigger cron jobs. Please try again later.",
  "error_id": "..."
}
```

## Code Examples

### cURL
```bash
curl -X POST https://api.example.com/api/v1/admin/trigger-cron-jobs \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json"
```

### Python
```python
import requests

url = "https://api.example.com/api/v1/admin/trigger-cron-jobs"
headers = {"Authorization": f"Bearer {token}"}

response = requests.post(url, headers=headers)
print(response.json())
```

### TypeScript
```typescript
import { cronJobsApi } from '@/api/cron-jobs'

try {
  const response = await cronJobsApi.triggerCronJobs()
  if (response.success) {
    console.log(response.data.message)
  }
} catch (error) {
  console.error(error)
}
```

### JavaScript (Fetch)
```javascript
fetch('/api/v1/admin/trigger-cron-jobs', {
  method: 'POST',
  headers: {
    'Authorization': `Bearer ${token}`,
    'Content-Type': 'application/json'
  }
})
  .then(res => res.json())
  .then(data => console.log(data))
```

## Included Cron Jobs

1. **Subscription Payment Reminders** - Notify users of upcoming payments
2. **Subscription Past Due Updater** - Mark expired subscriptions
3. **Subscription Overdue Reminders** - Follow-up on unpaid invoices
4. **Subscription Future Complete Finalizer** - Finalize scheduled completions
5. **WebSocket Message Sender** - Broadcast real-time messages

## File Locations

| Component | File |
|-----------|------|
| Backend API | `app/routes/v1/admin/app_routes.py` |
| Frontend API | `test-app/src/api/cron-jobs.ts` |
| UI Component | `test-app/src/pages/CronJobs.tsx` |
| Unit Tests | `test/unit/test_cron_jobs_api.py` |
| Documentation | `docs/CRON_JOBS_API.md` |
| Implementation Summary | `docs/CRON_JOBS_IMPLEMENTATION_SUMMARY.md` |

## Testing

```bash
pytest test/unit/test_cron_jobs_api.py -v
```

## Frontend Access

Navigate to `/dashboard/cron-jobs` in the admin dashboard.

## Admin Dashboard URL

```
/dashboard/cron-jobs
```

## Requirements

- Admin role/privileges
- Valid JWT authentication token
- Network connectivity to backend API
- Modern web browser (for UI)

## Troubleshooting

| Issue | Solution |
|-------|----------|
| 401 Unauthorized | Check JWT token validity |
| 403 Forbidden | Verify admin role assignment |
| 500 Error | Check backend logs |
| UI Not Responding | Check network tab in DevTools |

## Security Notes

- ✅ Admin-only access enforced
- ✅ JWT token required
- ✅ All errors include tracking ID
- ✅ Execution logged with admin email
- ✅ Rate limiting recommended

## Performance

- Execution time depends on job complexity
- Jobs run sequentially with error isolation
- No blocking of other API operations
- Frontend shows real-time status

## Documentation

- **Full API Reference**: `docs/CRON_JOBS_API.md`
- **Implementation Details**: `docs/CRON_JOBS_IMPLEMENTATION_SUMMARY.md`
- **This Reference**: `docs/CRON_JOBS_QUICK_REFERENCE.md`

## Support

For detailed information, refer to the full API documentation at `docs/CRON_JOBS_API.md`.

