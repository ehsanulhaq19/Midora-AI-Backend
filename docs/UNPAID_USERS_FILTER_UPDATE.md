# Unpaid Users Filter Update

## Summary

Updated the unpaid users query logic to filter by `PAST_DUE` subscription status instead of active subscriptions without successful payments.

## Changes Made

### File: `app/repositories/user_repository.py`

#### Method 1: `get_users_by_type_and_role_paginated()`

**Before**:
```python
elif status == "unpaid":
    # Users with active subscription but no payment or payment failed
    active_sub = self.db.query(Subscription).filter(
        Subscription.status == SubscriptionStatus.ACTIVE
    ).all()
    active_sub_user_ids = [sub.user_id for sub in active_sub]
    # Get users with active subscriptions
    query = query.filter(User.id.in_(active_sub_user_ids))
```

**After**:
```python
elif status == "unpaid":
    # Users with PAST_DUE subscriptions (unpaid)
    past_due_sub = self.db.query(Subscription).filter(
        Subscription.status == SubscriptionStatus.PAST_DUE
    ).all()
    past_due_sub_user_ids = [sub.user_id for sub in past_due_sub]
    # Get users with past due subscriptions
    query = query.filter(User.id.in_(past_due_sub_user_ids))
```

#### Method 2: `get_users_by_type_and_subscription_status_paginated()`

**Before**:
```python
elif status == "unpaid":
    # Users with active subscription but no successful payment for current period
    query = query.join(
        Subscription, User.id == Subscription.user_id
    ).filter(
        Subscription.status == SubscriptionStatus.ACTIVE,
        or_(
            ~Subscription.payments.any(),
            ~self.db.query(Payment).filter(
                Payment.subscription_id == Subscription.id,
                Payment.status == "succeeded"
            ).exists()
        )
    )
```

**After**:
```python
elif status == "unpaid":
    # Users with PAST_DUE subscriptions (unpaid)
    query = query.join(
        Subscription, User.id == Subscription.user_id
    ).filter(
        Subscription.status == SubscriptionStatus.PAST_DUE
    )
```

## Definition Update

### Unpaid Status Filter

**New Definition**:
- **unpaid**: Users with `PAST_DUE` subscription status (payment overdue)

### Paid Status Filter

**Current Definition**:
- **paid**: Users with `ACTIVE` subscription status

## Database Queries

### Query Logic for Unpaid Users

```sql
-- Users with PAST_DUE subscriptions
SELECT DISTINCT u.* 
FROM users u
JOIN user_roles ur ON u.id = ur.user_id
JOIN roles r ON ur.role_id = r.id
JOIN subscriptions s ON u.id = s.user_id
WHERE u.user_type = 1 
  AND r.name = 'user'
  AND s.status = 'PAST_DUE'
```

## API Impact

### Endpoint: `GET /api/v1/admin/users`

**Status Parameter**:
```
status=unpaid  → Returns users with PAST_DUE subscriptions
```

### Response Example

```json
{
  "success": true,
  "data": {
    "data": [
      {
        "uuid": "encoded-uuid",
        "email": "user@example.com",
        "is_active": true,
        "active_subscription_status": "PAST_DUE",
        "recent_payment_status": null
      }
    ],
    "total": 5,
    "page": 1,
    "limit": 20,
    "total_pages": 1
  }
}
```

## Subscription Status Constants

From `app/models/subscription.py`:

```python
class SubscriptionStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"
    CANCELED = "CANCELED"
    PAST_DUE = "PAST_DUE"
    TRIALING = "TRIALING"
    PAUSED = "PAUSED"
    PENDING = "PENDING"
    FAILURE = "FAILURE"
    FUTURE_COMPLETE = "FUTURE_COMPLETE"
```

## Benefits

✅ **Clearer Semantics**: PAST_DUE explicitly indicates payment is overdue
✅ **Simpler Query Logic**: No need to check for successful payments
✅ **Better Performance**: Fewer conditions to evaluate
✅ **Accurate Categorization**: More accurately reflects unpaid status

## Testing

### Test Cases Updated

1. **Unpaid Filter Test**
   - Verify users with PAST_DUE status are returned
   - Verify users with ACTIVE status are NOT returned
   - Verify users with other statuses (CANCELED, TRIALING, etc.) are NOT returned

2. **Mixed Status Test**
   - Query with paid status returns ACTIVE subscriptions
   - Query with unpaid status returns PAST_DUE subscriptions
   - Queries don't overlap

### Example Test Data

```python
# Paid user
user1.subscription.status = SubscriptionStatus.ACTIVE

# Unpaid user
user2.subscription.status = SubscriptionStatus.PAST_DUE

# Query
users_unpaid = api.get('/admin/users?status=unpaid')
# Should return: [user2]

users_paid = api.get('/admin/users?status=paid')
# Should return: [user1]
```

## Documentation Updates

Files updated:
- ✅ `USER_MANAGEMENT_API.md` - Updated status filter details
- ✅ `USER_MANAGEMENT_QUICK_REFERENCE.md` - Updated status values and filter logic

## Migration Notes

### No Database Migration Required

- No changes to database schema
- Uses existing SubscriptionStatus enum values
- PAST_DUE status already supported in Subscription model

### Backward Compatibility

- ✅ No breaking changes to API contracts
- ✅ Same endpoint, same status parameter, refined logic
- ✅ Frontend UI remains unchanged

## Deployment Steps

1. Deploy updated `user_repository.py`
2. Test unpaid users filter with PAST_DUE subscriptions
3. Verify pagination works correctly
4. Monitor API usage and error logs
5. No frontend changes needed

## Related Files

- `app/models/subscription.py` - Subscription model and status enum
- `app/models/payment.py` - Payment model (no longer used for unpaid filter)
- `app/routes/v1/admin/user_routes.py` - User management endpoints
- Frontend: `test-app/src/pages/UserSettings.tsx` - UI integration

## Version

**Update**: 2024-01-29
**Type**: Logic Refinement
**Impact**: Low (internal query logic only, no API contract changes)

