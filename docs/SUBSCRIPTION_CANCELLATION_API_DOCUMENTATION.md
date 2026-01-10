# Subscription Cancellation API Documentation

## Overview

This document describes the API changes and behavior for subscription cancellation with period completion feature.

## API Endpoints

### 1. Cancel Subscription Endpoint

#### Request

```http
POST /subscriptions/{subscription_uuid}/cancel
Authorization: Bearer {token}
Content-Type: application/json
```

**Parameters:**
- `subscription_uuid` (path): Encoded subscription UUID (required)
- `Authorization` (header): Bearer token of authenticated user (required)

**Request Body:**
```json
{}
```

#### Response - Period Not Ended (Status 200)

When user cancels before the current billing period ends:

```json
{
  "success": true,
  "data": {
    "uuid": "eyJpZCI6IDEsICJ0eXBlIjogInN1YnNjcmlwdGlvbiJ9",
    "user_id": 123,
    "plan_id": 1,
    "status": "FUTURE_COMPLETE",
    "billing_cycle": "MONTHLY",
    "current_period_start": "2026-01-10T00:00:00Z",
    "current_period_end": "2026-02-10T00:00:00Z",
    "cancel_at_period_end": true,
    "canceled_at": "2026-01-10T12:30:45Z",
    "stripe_subscription_id": "sub_1234567890",
    "stripe_customer_id": "cus_0987654321",
    "created_at": "2026-01-10T00:00:00Z",
    "updated_at": "2026-01-10T12:30:45Z"
  }
}
```

**Response Fields:**
- `uuid`: Encoded subscription UUID for API calls
- `user_id`: User ID who owns the subscription
- `plan_id`: Subscription plan ID
- **`status`**: **`FUTURE_COMPLETE`** - Subscription marked for cancellation at period end
- `billing_cycle`: MONTHLY or ANNUAL
- `current_period_start`: ISO 8601 datetime when current period started
- `current_period_end`: ISO 8601 datetime when current period ends
- `cancel_at_period_end`: true - Cancellation scheduled for period end
- `canceled_at`: ISO 8601 datetime when cancellation was requested
- `stripe_subscription_id`: Stripe subscription identifier
- `stripe_customer_id`: Stripe customer identifier
- `created_at`: ISO 8601 datetime when subscription was created
- `updated_at`: ISO 8601 datetime when subscription was last updated

#### Response - Period Already Ended (Status 200)

When user cancels after the billing period has already ended:

```json
{
  "success": true,
  "data": {
    "uuid": "eyJpZCI6IDEsICJ0eXBlIjogInN1YnNjcmlwdGlvbiJ9",
    "user_id": 123,
    "plan_id": 1,
    "status": "CANCELED",
    "billing_cycle": "MONTHLY",
    "current_period_start": "2025-12-10T00:00:00Z",
    "current_period_end": "2026-01-10T00:00:00Z",
    "cancel_at_period_end": true,
    "canceled_at": "2026-01-10T12:30:45Z",
    "stripe_subscription_id": "sub_1234567890",
    "stripe_customer_id": "cus_0987654321",
    "created_at": "2025-12-10T00:00:00Z",
    "updated_at": "2026-01-10T12:30:45Z"
  }
}
```

**Response Fields:**
- `status`: **`CANCELED`** - Subscription immediately canceled (period already ended)
- Other fields same as above

#### Error Response - Unauthorized (Status 401)

```json
{
  "success": false,
  "error_type": "UNAUTHORIZED",
  "error_message": "Authentication required"
}
```

#### Error Response - Subscription Not Found (Status 404)

```json
{
  "success": false,
  "error_type": "SUBSCRIPTION_NOT_FOUND",
  "error_message": "Subscription not found"
}
```

#### Error Response - Invalid Status (Status 400)

```json
{
  "success": false,
  "error_type": "INVALID_SUBSCRIPTION_STATUS",
  "error_message": "Cannot cancel subscription with status: CANCELED",
  "data": {
    "subscription": {
      "uuid": "...",
      "status": "CANCELED"
    }
  }
}
```

#### Error Response - Access Denied (Status 403)

```json
{
  "success": false,
  "error_type": "DATA_ACCESS_DENIED",
  "error_message": "Access denied: You can only cancel your own subscription"
}
```

#### Behavior Notes

1. **FUTURE_COMPLETE Status:**
   - User can continue using service until `current_period_end`
   - No cancellation email is sent
   - Free plan is NOT activated immediately
   - User receives notification about period end date
   - Subscription appears as "active" in `get_active_subscription` endpoint

2. **CANCELED Status (Immediate):**
   - User's plan access may be immediately affected (depends on plan logic)
   - Cancellation email IS sent
   - Free plan IS activated immediately
   - Subscription no longer appears in `get_active_subscription`

3. **Invalid Status Transitions:**
   - Cannot cancel already CANCELED subscription
   - Cannot cancel PAUSED subscription (must resume first)
   - Cannot cancel TRIALING subscription

---

### 2. Get Active Subscription Endpoint

#### Request

```http
GET /subscriptions/active
Authorization: Bearer {token}
Content-Type: application/json
```

**Parameters:**
- `Authorization` (header): Bearer token of authenticated user (required)

#### Response - ACTIVE Subscription (Status 200)

```json
{
  "success": true,
  "data": {
    "uuid": "eyJpZCI6IDEsICJ0eXBlIjogInN1YnNjcmlwdGlvbiJ9",
    "user_id": 123,
    "plan_id": 1,
    "status": "ACTIVE",
    "billing_cycle": "MONTHLY",
    "current_period_start": "2026-01-10T00:00:00Z",
    "current_period_end": "2026-02-10T00:00:00Z",
    "cancel_at_period_end": false,
    "canceled_at": null,
    "stripe_subscription_id": "sub_1234567890",
    "stripe_customer_id": "cus_0987654321",
    "created_at": "2026-01-10T00:00:00Z",
    "updated_at": "2026-01-10T00:00:00Z",
    "plan": {
      "uuid": "eyJpZCI6IDEsICJ0eXBlIjogInBsYW4ifQ",
      "name": "Professional",
      "description": "Professional plan with advanced features",
      "monthly_price": 29.99,
      "annual_price": 299.99,
      "credits_per_month": 1000,
      "status": "ACTIVE",
      "created_at": "2025-01-01T00:00:00Z",
      "updated_at": "2025-01-01T00:00:00Z"
    }
  }
}
```

#### Response - FUTURE_COMPLETE Subscription (Status 200)

When user has canceled their subscription but period hasn't ended yet:

```json
{
  "success": true,
  "data": {
    "uuid": "eyJpZCI6IDEsICJ0eXBlIjogInN1YnNjcmlwdGlvbiJ9",
    "user_id": 123,
    "plan_id": 1,
    "status": "FUTURE_COMPLETE",
    "billing_cycle": "MONTHLY",
    "current_period_start": "2026-01-10T00:00:00Z",
    "current_period_end": "2026-02-10T00:00:00Z",
    "cancel_at_period_end": true,
    "canceled_at": "2026-01-10T12:30:45Z",
    "stripe_subscription_id": "sub_1234567890",
    "stripe_customer_id": "cus_0987654321",
    "created_at": "2026-01-10T00:00:00Z",
    "updated_at": "2026-01-10T12:30:45Z",
    "plan": {
      "uuid": "eyJpZCI6IDEsICJ0eXBlIjogInBsYW4ifQ",
      "name": "Professional",
      "description": "Professional plan with advanced features",
      "monthly_price": 29.99,
      "annual_price": 299.99,
      "credits_per_month": 1000,
      "status": "ACTIVE",
      "created_at": "2025-01-01T00:00:00Z",
      "updated_at": "2025-01-01T00:00:00Z"
    }
  }
}
```

**Key Difference:** `status` is **`FUTURE_COMPLETE`** instead of `ACTIVE`

#### Response - No Subscription (Status 404)

```json
{
  "success": false,
  "error_type": "SUBSCRIPTION_NOT_FOUND",
  "error_message": "No active subscription found"
}
```

#### Behavior Notes

1. **Subscription Preference Order:**
   - First: Returns ACTIVE subscription if exists
   - Second: Returns FUTURE_COMPLETE subscription if exists
   - Third: Returns error if neither exists

2. **FUTURE_COMPLETE Behavior:**
   - Included as "active" subscription
   - User can view their subscription details
   - Can be used to display cancellation countdown
   - Period end date indicates when free plan takes effect

3. **User Experience:**
   - User sees they still have an active subscription
   - They see the end date when their plan expires
   - They can continue using the service until that date

---

## API Usage Examples

### Example 1: Cancel Subscription with Remaining Period

```bash
curl -X POST \
  https://api.example.com/subscriptions/eyJpZCI6IDEsICJ0eXBlIjogInN1YnNjcmlwdGlvbiJ9/cancel \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..." \
  -H "Content-Type: application/json" \
  -d '{}'
```

**Response:**
```json
{
  "success": true,
  "data": {
    "status": "FUTURE_COMPLETE",
    "current_period_end": "2026-02-10T00:00:00Z",
    "canceled_at": "2026-01-10T12:30:45Z"
  }
}
```

### Example 2: Get Subscription After Cancellation

```bash
curl -X GET \
  https://api.example.com/subscriptions/active \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
```

**Response:**
```json
{
  "success": true,
  "data": {
    "status": "FUTURE_COMPLETE",
    "current_period_end": "2026-02-10T00:00:00Z"
  }
}
```

### Example 3: JavaScript Frontend Integration

```javascript
// Cancel subscription
async function cancelSubscription(subscriptionUuid) {
  const response = await fetch(
    `/subscriptions/${subscriptionUuid}/cancel`,
    {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${token}`,
        'Content-Type': 'application/json'
      },
      body: '{}'
    }
  );
  
  const result = await response.json();
  
  if (result.success) {
    if (result.data.status === 'FUTURE_COMPLETE') {
      // Show message: "Your subscription will end on {date}"
      const endDate = new Date(result.data.current_period_end);
      alert(`Your subscription will end on ${endDate.toLocaleDateString()}`);
    } else {
      // Show: "Your subscription has been canceled"
      alert('Your subscription has been canceled');
    }
  } else {
    // Handle error
    alert(`Error: ${result.error_message}`);
  }
}

// Get active subscription
async function getActiveSubscription() {
  const response = await fetch('/subscriptions/active', {
    headers: {
      'Authorization': `Bearer ${token}`
    }
  });
  
  const result = await response.json();
  
  if (result.success) {
    const subscription = result.data;
    
    if (subscription.status === 'FUTURE_COMPLETE') {
      // Show: "Plan ending on {date}"
      const endDate = new Date(subscription.current_period_end);
      console.log(`Plan ending on ${endDate.toLocaleDateString()}`);
    } else if (subscription.status === 'ACTIVE') {
      // Show: "Active subscription"
      console.log('Subscription is active');
    }
  }
}
```

---

## Status Code Reference

| Status Code | Meaning | Example |
|---|---|---|
| 200 | Success | Subscription canceled or retrieved |
| 400 | Bad Request | Invalid status for cancellation |
| 401 | Unauthorized | Missing or invalid token |
| 403 | Forbidden | User trying to cancel another user's subscription |
| 404 | Not Found | Subscription or user doesn't exist |
| 500 | Server Error | Internal server error |

---

## Response Schema

### SubscriptionResponse Schema

```typescript
{
  uuid: string;              // Encoded UUID
  user_id: number;           // User who owns subscription
  plan_id: number;           // Subscription plan ID
  status: string;            // ACTIVE | FUTURE_COMPLETE | CANCELED | etc
  billing_cycle: string;     // MONTHLY | ANNUAL
  current_period_start: string;  // ISO 8601 datetime
  current_period_end: string;    // ISO 8601 datetime
  cancel_at_period_end: boolean; // true if marked for cancellation
  canceled_at: string | null;    // ISO 8601 datetime when canceled
  stripe_subscription_id: string | null;
  stripe_customer_id: string | null;
  created_at: string;        // ISO 8601 datetime
  updated_at: string;        // ISO 8601 datetime
}
```

### ErrorResponse Schema

```typescript
{
  success: false;
  error_type: string;        // e.g., "SUBSCRIPTION_NOT_FOUND"
  error_message: string;     // User-friendly error message
  data?: object;             // Optional additional data
}
```

### SuccessResponse Schema

```typescript
{
  success: true;
  data: SubscriptionResponse | SubscriptionResponse[];
  message?: string;          // Optional success message
}
```

---

## Migration Guide

### For Developers

1. **No Breaking Changes:** Existing code continues to work
2. **New Status Handling:** Update code to handle `FUTURE_COMPLETE` status
3. **Email Logic:** Verify cancellation emails not sent for `FUTURE_COMPLETE`
4. **UI Updates:** Show period end date when status is `FUTURE_COMPLETE`

### For Frontend

1. **Cancel Button Response:**
   - If `status === 'FUTURE_COMPLETE'`: Show "Plan ends on {date}"
   - If `status === 'CANCELED'`: Show "Plan canceled"

2. **Active Subscription Display:**
   - Show subscription even if `status === 'FUTURE_COMPLETE'`
   - Display period end date prominently

3. **Example UI Update:**
```javascript
if (subscription.status === 'FUTURE_COMPLETE') {
  return <div className="warning">
    Your subscription will end on {
      new Date(subscription.current_period_end).toLocaleDateString()
    }
  </div>;
}
```

---

## Backwards Compatibility

✅ **100% Backwards Compatible**

- Existing endpoints unchanged
- Response structure unchanged
- New status added to enum (additive)
- Old status values still valid
- No required parameter changes

---

## Troubleshooting

### Q: Cancel returns 400 "Invalid status"
**A:** Cannot cancel subscription with status other than ACTIVE. Check current status.

### Q: Get active returns 404 even after cancel
**A:** If `FUTURE_COMPLETE` converted to `CANCELED`, no active subscription exists. User should have free plan.

### Q: Cancellation email not sent
**A:** By design! FUTURE_COMPLETE subscriptions don't send cancellation emails until period ends.

---

## See Also

- [Subscription Cancellation Feature Documentation](SUBSCRIPTION_CANCELLATION_WITH_COMPLETION.md)
- [Quick Reference Guide](SUBSCRIPTION_CANCELLATION_QUICK_REFERENCE.md)
- [Implementation Summary](../SUBSCRIPTION_CANCELLATION_IMPLEMENTATION.md)

