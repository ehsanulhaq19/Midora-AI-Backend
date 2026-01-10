# Subscription Cancellation with Period Completion

## Overview

This document describes the subscription cancellation feature that allows users to cancel their paid subscriptions while allowing them to complete their current billing period before the cancellation becomes effective.

## Problem Statement

Previously, when a user canceled their subscription, the cancellation took effect immediately, and the user's plan was deactivated. The new feature ensures a better user experience by:

1. Allowing users to complete their current billing period after requesting cancellation
2. Only deactivating the subscription after the current period ends
3. Preventing unwanted email notifications for subscriptions marked for cancellation

## Solution Architecture

### Status Transitions

The subscription model now includes a new status: **FUTURE_COMPLETE**

**Status Flow:**
```
ACTIVE 
  ↓ (user cancels & period not ended)
FUTURE_COMPLETE
  ↓ (period ends via cron job)
CANCELED
```

### Key Components

#### 1. Model Changes

**File:** `app/models/subscription.py`

Added new status to `SubscriptionStatus` enum:
```python
FUTURE_COMPLETE = "FUTURE_COMPLETE"
```

This status indicates a subscription is marked for cancellation but still active until the current period ends.

#### 2. Service Changes

**File:** `app/services/subscription_checkout_service.py`

##### `cancel_subscription()` Method
- Checks if `current_period_end` has already passed
- If period NOT ended: sets status to `FUTURE_COMPLETE`
- If period ALREADY ended: sets status to `CANCELED` and activates free plan
- No email is sent when status is `FUTURE_COMPLETE` (user completes their plan)
- Email is sent when status is immediately `CANCELED` (period already ended)

##### `get_active_subscription()` Method
- Now returns both `ACTIVE` and `FUTURE_COMPLETE` subscriptions
- Returns `ACTIVE` subscription first if available
- Falls back to `FUTURE_COMPLETE` if no active subscription exists

#### 3. Repository Methods

**File:** `app/repositories/subscription_repository.py`

New methods added:

```python
get_future_complete_subscription_by_user_id(user_id)
```
- Returns a user's FUTURE_COMPLETE subscription

```python
get_subscriptions_with_future_complete(user_id=None)
```
- Returns all FUTURE_COMPLETE subscriptions
- Optionally filtered by user_id

```python
get_future_complete_subscriptions_ready_to_cancel()
```
- Returns FUTURE_COMPLETE subscriptions whose period has ended
- Used by the finalizer cron job

#### 4. Cron Jobs

##### New Cron Job: `subscription_future_complete_finalizer`

**File:** `app/commands/cron/subscription_future_complete_finalizer.py`

Runs periodically to:
1. Find all FUTURE_COMPLETE subscriptions where `current_period_end <= now`
2. Change their status from `FUTURE_COMPLETE` to `CANCELED`
3. Log all transitions

##### Updated Cron Jobs

The following cron jobs now skip FUTURE_COMPLETE subscriptions:

1. **subscription_payment_reminders.py**
   - Skips sending renewal reminders to FUTURE_COMPLETE subscriptions
   - User won't receive "renew in 7 days" emails for canceled subscriptions

2. **subscription_overdue_reminders.py**
   - Skips sending overdue payment reminders to FUTURE_COMPLETE subscriptions
   - User won't receive payment overdue notices for subscriptions they're already canceling

3. **subscription_past_due_updater.py**
   - Skips processing FUTURE_COMPLETE subscriptions
   - FUTURE_COMPLETE subscriptions are handled by the dedicated finalizer job

## API Changes

### Cancel Subscription Endpoint

**Endpoint:** `POST /subscriptions/{subscription_uuid}/cancel`

**Behavior Change:**
- Previously: Immediately deactivated subscription
- Now: Marks subscription as `FUTURE_COMPLETE` if period not ended
- Response includes the updated subscription with new status

**Response Example (Period Not Ended):**
```json
{
  "success": true,
  "data": {
    "uuid": "encoded_uuid",
    "user_id": 123,
    "plan_id": 1,
    "status": "FUTURE_COMPLETE",
    "billing_cycle": "MONTHLY",
    "current_period_start": "2026-01-10T00:00:00Z",
    "current_period_end": "2026-02-10T00:00:00Z",
    "cancel_at_period_end": true,
    "canceled_at": "2026-01-10T12:00:00Z"
  }
}
```

### Get Active Subscription Endpoint

**Endpoint:** `GET /subscriptions/active`

**Behavior Change:**
- Previously: Only returned `ACTIVE` subscriptions
- Now: Returns both `ACTIVE` and `FUTURE_COMPLETE` subscriptions
- Prioritizes `ACTIVE` if both exist (shouldn't happen normally)

## Database Considerations

### Migration Required

A database migration is required to update the subscription status enum type to include `FUTURE_COMPLETE`.

**Alembic Migration Template:**
```python
from alembic import op
import sqlalchemy as sa

def upgrade():
    # PostgreSQL example
    op.execute("ALTER TYPE subscriptionstatus ADD VALUE 'FUTURE_COMPLETE'")

def downgrade():
    # Note: PostgreSQL doesn't support removing enum values
    # This is a breaking change
    pass
```

## User Experience Flow

### Scenario 1: User Cancels Mid-Period

1. User cancels subscription on current date
2. Current period ends on the 10th
3. System marks subscription as `FUTURE_COMPLETE`
4. User can continue using the service until the 10th
5. Cron job runs and changes status to `CANCELED` on/after the 10th
6. Free plan is activated
7. User sees notification that their plan ends on the 10th

### Scenario 2: User Cancels on Last Day

1. User cancels subscription on the 10th
2. Current period also ends on the 10th (period_end <= current_time)
3. System immediately marks subscription as `CANCELED`
4. Free plan is activated immediately
5. Cancellation email is sent

## Monitoring and Logging

### Log Messages

```
# When subscription marked as FUTURE_COMPLETE
Subscription {subscription.id} marked as FUTURE_COMPLETE. User can complete current plan duration.

# When subscription immediately CANCELED
Subscription {subscription.id} marked as CANCELED. Current period has ended.

# When finalizer processes subscription
Subscription {subscription.id} finalized from FUTURE_COMPLETE to CANCELED
```

### Metrics to Track

1. Number of FUTURE_COMPLETE subscriptions active
2. Time from FUTURE_COMPLETE to CANCELED (should match period end date)
3. Email send counts by status (ensure FUTURE_COMPLETE skipped)
4. Finalizer job execution and completion rate

## Testing

### Unit Tests

Test cases should cover:

1. Cancel subscription before period ends → Status = FUTURE_COMPLETE
2. Cancel subscription after period ends → Status = CANCELED
3. Get active subscription returns FUTURE_COMPLETE
4. FUTURE_COMPLETE subscriptions excluded from reminder emails
5. Finalizer transitions FUTURE_COMPLETE to CANCELED correctly

### Integration Tests

1. End-to-end cancellation flow
2. Cron job execution and state transitions
3. Email suppression for FUTURE_COMPLETE
4. Free plan activation timing

## Error Handling

### Error Codes

New error constant added:
- `ERROR_SUBSCRIPTION_FUTURE_COMPLETE` (400 status code)

This error can be used if needed to indicate operations invalid on FUTURE_COMPLETE subscriptions.

## Backward Compatibility

- Existing `ACTIVE` subscriptions are unaffected
- Existing `CANCELED` subscriptions remain unchanged
- The API response schema includes the new status value
- All existing endpoints continue to work

## Future Enhancements

1. **Immediate Cancellation Option:** Allow users to cancel immediately and activate free plan
2. **Cancel Reason Tracking:** Capture why user canceled (data for analytics)
3. **Reactivation:** Allow users to reactivate FUTURE_COMPLETE subscriptions
4. **Subscription Change:** Allow users to change plan during FUTURE_COMPLETE period
5. **Discount Incentives:** Offer discounts to users with FUTURE_COMPLETE status

## Related Documentation

- Subscription Model: See `app/models/subscription.py`
- Subscription Service: See `app/services/subscription_checkout_service.py`
- Subscription Repository: See `app/repositories/subscription_repository.py`
- Subscription Routes: See `app/routes/v1/user_subscription_checkout_routes.py`

## Implementation Checklist

- [x] Add FUTURE_COMPLETE status to SubscriptionStatus enum
- [x] Update cancel_subscription service method
- [x] Update get_active_subscription service method
- [x] Add repository query methods
- [x] Create subscription_future_complete_finalizer cron job
- [x] Update run_cron_jobs to include new finalizer
- [x] Update subscription_payment_reminders to skip FUTURE_COMPLETE
- [x] Update subscription_overdue_reminders to skip FUTURE_COMPLETE
- [x] Update subscription_past_due_updater to skip FUTURE_COMPLETE
- [x] Add error constants
- [x] Create this documentation
- [ ] Create database migration
- [ ] Write unit tests
- [ ] Write integration tests
- [ ] Update API documentation

## Questions and Support

For questions about this feature implementation, refer to:
- The commit message for detailed changes
- Test files for usage examples
- Code comments in the implementation files

