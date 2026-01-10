# Subscription Cancellation Feature - Quick Reference Guide

## What Changed?

### Before
- User cancels subscription → Subscription immediately becomes CANCELED
- User loses access immediately
- No option to complete current period

### After
- User cancels subscription → Subscription becomes **FUTURE_COMPLETE** (if period not ended)
- User can continue using service until period ends
- On period end → Cron job changes status to CANCELED automatically

## Status Lifecycle

```
User Cancels
    ↓
Is current_period_end <= now?
    ├─ YES → Status = CANCELED → Activate Free Plan → Send Email
    └─ NO  → Status = FUTURE_COMPLETE → Wait for Period End
                ↓
            (Cron Job Runs)
                ↓
            Status = CANCELED → Activate Free Plan
```

## Key Features

| Feature | Status |
|---------|--------|
| User can complete billing period after canceling | ✅ FUTURE_COMPLETE |
| No immediate cancellation emails | ✅ Only sent when period ends |
| No renewal reminders during FUTURE_COMPLETE | ✅ Cron jobs skip this status |
| Get active subscription returns FUTURE_COMPLETE | ✅ Included as "active" |
| Automatic transition to CANCELED | ✅ Via cron job finalizer |

## Code Examples

### Checking Subscription Status in Code

```python
from app.models.subscription import SubscriptionStatus

# Check if subscription is marked for cancellation
if subscription.status == SubscriptionStatus.FUTURE_COMPLETE.value:
    # User can still use service
    print("Subscription ending on", subscription.current_period_end)
```

### Getting User's Subscription (Include FUTURE_COMPLETE)

```python
from app.services.subscription_checkout_service import SubscriptionCheckoutService

service = SubscriptionCheckoutService(db)
result = service.get_active_subscription(user_id=user_id)

# Result can include:
# - ACTIVE subscription
# - FUTURE_COMPLETE subscription (if no ACTIVE)
# - Error if neither exists
```

### Skipping FUTURE_COMPLETE in Operations

```python
from app.models.subscription import SubscriptionStatus

subscriptions = get_subscriptions()

for subscription in subscriptions:
    if subscription.status == SubscriptionStatus.FUTURE_COMPLETE.value:
        logger.info(f"Skipping FUTURE_COMPLETE subscription {subscription.id}")
        continue
    
    # Process subscription
    send_email(subscription)
```

## Database Queries

### Find FUTURE_COMPLETE Subscriptions

```sql
SELECT * FROM subscriptions 
WHERE status = 'FUTURE_COMPLETE';
```

### Find FUTURE_COMPLETE Ready to Finalize

```sql
SELECT * FROM subscriptions 
WHERE status = 'FUTURE_COMPLETE' 
AND current_period_end <= NOW();
```

### Transition FUTURE_COMPLETE to CANCELED

```sql
UPDATE subscriptions 
SET status = 'CANCELED' 
WHERE status = 'FUTURE_COMPLETE' 
AND current_period_end <= NOW();
```

## API Endpoints

### Cancel Subscription

**Endpoint:** `POST /subscriptions/{subscription_uuid}/cancel`

**Request:**
```json
{}
```

**Response (Period Not Ended):**
```json
{
  "success": true,
  "data": {
    "uuid": "encoded-uuid",
    "status": "FUTURE_COMPLETE",
    "current_period_end": "2026-02-10T00:00:00Z",
    "cancel_at_period_end": true,
    "canceled_at": "2026-01-10T12:00:00Z"
  }
}
```

### Get Active Subscription

**Endpoint:** `GET /subscriptions/active`

**Response:**
```json
{
  "success": true,
  "data": {
    "uuid": "encoded-uuid",
    "status": "FUTURE_COMPLETE",
    "current_period_end": "2026-02-10T00:00:00Z",
    "plan": {...}
  }
}
```

## Cron Jobs

### New Cron Job: subscription_future_complete_finalizer

**Purpose:** Transition FUTURE_COMPLETE to CANCELED when period ends

**Schedule:** Recommended: Every hour or every 6 hours

**File:** `app/commands/cron/subscription_future_complete_finalizer.py`

**Logic:**
```python
1. Find all subscriptions where:
   - status = 'FUTURE_COMPLETE'
   - current_period_end <= NOW()

2. For each subscription:
   - Change status to 'CANCELED'
   - Log the transition
```

### Updated Cron Jobs

The following cron jobs now skip FUTURE_COMPLETE:

1. **subscription_payment_reminders** - No renewal reminders for FUTURE_COMPLETE
2. **subscription_overdue_reminders** - No overdue notices for FUTURE_COMPLETE
3. **subscription_past_due_updater** - Handled by dedicated finalizer

## Testing

### Quick Manual Test

```python
# 1. Create subscription with future period end
subscription = create_subscription(
    user_id=123,
    current_period_end=datetime.utcnow() + timedelta(days=30)
)

# 2. Cancel it
result = subscription_service.cancel_subscription(subscription_uuid)

# Assert status is FUTURE_COMPLETE
assert result["data"]["status"] == "FUTURE_COMPLETE"

# 3. Verify get_active returns it
active = subscription_service.get_active_subscription(user_id=123)
assert active["data"]["status"] == "FUTURE_COMPLETE"
```

### Run Tests

```bash
# Unit tests
pytest test/unit/test_subscription_cancellation.py -v

# Feature tests
pytest test/feature/test_subscription_cancellation_flow.py -v

# All subscription tests
pytest test/ -k "subscription" -v
```

## Migration

### Apply Migration

```bash
cd midora.ai-backend
python run_migrations.py
```

### Verify Migration

```bash
# Check enum value exists
psql dbname -c "SELECT enum_range(NULL::subscriptionstatus);"
```

## Monitoring

### Check FUTURE_COMPLETE Count

```sql
SELECT COUNT(*) as future_complete_count 
FROM subscriptions 
WHERE status = 'FUTURE_COMPLETE';
```

### Check Cron Job Success

```bash
# Look for log entries
grep "Subscription.*finalized" logs/error/app.log

# Count finalized subscriptions
grep -c "finalized from FUTURE_COMPLETE to CANCELED" logs/error/app.log
```

## Troubleshooting

### Issue: User cancels but status stays ACTIVE

**Cause:** Period already ended, should be CANCELED instead

**Solution:** Check `current_period_end` timestamp. System working as designed.

### Issue: FUTURE_COMPLETE subscriptions not transitioning

**Cause:** Finalizer cron job not running

**Solution:** 
1. Verify cron job is scheduled
2. Check cron logs
3. Manually run: `python cli.py run-cron-job finalizer`

### Issue: User still getting renewal reminders for FUTURE_COMPLETE

**Cause:** Cron job not skipping FUTURE_COMPLETE

**Solution:** Verify the skip logic is in place in:
- `subscription_payment_reminders.py`
- `subscription_overdue_reminders.py`

## Related Files

| Purpose | File |
|---------|------|
| Model Definition | `app/models/subscription.py` |
| Service Logic | `app/services/subscription_checkout_service.py` |
| Database Operations | `app/repositories/subscription_repository.py` |
| New Cron Job | `app/commands/cron/subscription_future_complete_finalizer.py` |
| Database Migration | `alembic/versions/2026_01_10_1500-*.py` |
| Unit Tests | `test/unit/test_subscription_cancellation.py` |
| Feature Tests | `test/feature/test_subscription_cancellation_flow.py` |
| Full Documentation | `docs/SUBSCRIPTION_CANCELLATION_WITH_COMPLETION.md` |
| Implementation Summary | `SUBSCRIPTION_CANCELLATION_IMPLEMENTATION.md` |

## Key Constants

```python
# In app/models/subscription.py
SubscriptionStatus.FUTURE_COMPLETE = "FUTURE_COMPLETE"

# In app/constants/error_types.py
ERROR_SUBSCRIPTION_FUTURE_COMPLETE = "SUBSCRIPTION_FUTURE_COMPLETE"
```

## Common Patterns

### Pattern 1: Skip FUTURE_COMPLETE in Loop

```python
for subscription in subscriptions:
    if subscription.status == SubscriptionStatus.FUTURE_COMPLETE.value:
        continue
    # process subscription
```

### Pattern 2: Get User's Active or Future Complete Subscription

```python
# Service handles this automatically
result = service.get_active_subscription(user_id=123)
# Gets ACTIVE if exists, else FUTURE_COMPLETE
```

### Pattern 3: Find Subscriptions Ready for Finalizing

```python
subscriptions = repository.get_future_complete_subscriptions_ready_to_cancel()
for subscription in subscriptions:
    # Transition to CANCELED
```

## FAQ

**Q: What happens to user access when status is FUTURE_COMPLETE?**
A: User retains full access until `current_period_end` is reached, then finalizer changes status to CANCELED.

**Q: When is free plan activated?**
A: Only when status changes to CANCELED (either immediately or via finalizer).

**Q: Can user re-activate a FUTURE_COMPLETE subscription?**
A: Not in current implementation. Possible future enhancement.

**Q: Are FUTURE_COMPLETE subscriptions included in billing?**
A: Yes, they continue to be "active" for the remaining period.

**Q: What if cron job fails?**
A: Subscription stays in FUTURE_COMPLETE until next cron run. Admin can manually trigger finalizer.

## Support

For more detailed information:
1. See `docs/SUBSCRIPTION_CANCELLATION_WITH_COMPLETION.md`
2. Check `SUBSCRIPTION_CANCELLATION_IMPLEMENTATION.md`
3. Review test files for code examples
4. Check inline code comments

