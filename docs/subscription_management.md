# Subscription Management System

## Overview

The Subscription Management System is a comprehensive solution for managing AI app subscriptions with support for Standard Messages (SM), Ultra-Premium Messages (UPM), allowances (images, audio, documents), and custom plans with abuse-prevention rules.

## Features

- **Plan Management**: Create, update, and manage subscription plans
- **Allowance Tracking**: Monitor usage limits for different resource types
- **Custom Plans**: Dynamic per-unit pricing with abuse prevention
- **Usage Monitoring**: Track user consumption across different periods
- **Abuse Prevention**: Rules to prevent custom plan abuse and suggest upgrades

## Database Schema

### Core Tables

#### plans
Stores subscription plan information.

| Column | Type | Description |
|--------|------|-------------|
| id | Integer | Primary key |
| uuid | String(36) | Unique identifier |
| name | String | Plan name (unique) |
| price_monthly | Decimal(10,2) | Monthly price |
| price_yearly | Decimal(10,2) | Yearly price (optional) |
| is_custom | Boolean | Whether this is a custom plan |
| created_at | Timestamp | Creation timestamp |
| updated_at | Timestamp | Last update timestamp |

#### plan_allowances
Stores usage limits for each plan.

| Column | Type | Description |
|--------|------|-------------|
| id | Integer | Primary key |
| uuid | String(36) | Unique identifier |
| plan_id | Integer | Foreign key to plans |
| standard_messages | Integer | Number of standard messages |
| upm_messages | Integer | Number of UPM messages |
| images | Integer | Number of images |
| audio_minutes | Integer | Number of audio minutes |
| doc_pages | Integer | Number of document pages |
| created_at | Timestamp | Creation timestamp |
| updated_at | Timestamp | Last update timestamp |

#### custom_plan_pricing
Stores per-unit pricing for custom plans.

| Column | Type | Description |
|--------|------|-------------|
| id | Integer | Primary key |
| uuid | String(36) | Unique identifier |
| price_per_sm | Decimal(6,4) | Price per standard message |
| price_per_upm | Decimal(6,4) | Price per UPM message |
| price_per_image | Decimal(6,4) | Price per image |
| price_per_audio | Decimal(6,4) | Price per audio minute |
| price_per_doc | Decimal(6,4) | Price per document page |
| min_monthly_fee | Decimal(6,2) | Minimum monthly fee |
| created_at | Timestamp | Creation timestamp |
| updated_at | Timestamp | Last update timestamp |

#### custom_plan_rules
Stores abuse prevention rules for custom plans.

| Column | Type | Description |
|--------|------|-------------|
| id | Integer | Primary key |
| uuid | String(36) | Unique identifier |
| min_price | Decimal(6,2) | Minimum price for rule |
| max_price | Decimal(6,2) | Maximum price for rule |
| suggested_plan_id | Integer | Foreign key to suggested plan |
| created_at | Timestamp | Creation timestamp |
| updated_at | Timestamp | Last update timestamp |

#### user_subscriptions
Stores user subscription relationships.

| Column | Type | Description |
|--------|------|-------------|
| id | Integer | Primary key |
| uuid | String(36) | Unique identifier |
| user_id | Integer | Foreign key to users |
| plan_id | Integer | Foreign key to plans |
| custom_config | JSONB | Custom configuration (optional) |
| start_date | Date | Subscription start date |
| end_date | Date | Subscription end date (optional) |
| is_active | Boolean | Whether subscription is active |
| created_at | Timestamp | Creation timestamp |
| updated_at | Timestamp | Last update timestamp |

#### user_usage
Stores user usage tracking.

| Column | Type | Description |
|--------|------|-------------|
| id | Integer | Primary key |
| uuid | String(36) | Unique identifier |
| user_id | Integer | Foreign key to users |
| plan_id | Integer | Foreign key to plans |
| sm_used | Integer | Standard messages used |
| upm_used | Integer | UPM messages used |
| images_used | Integer | Images used |
| audio_used | Integer | Audio minutes used |
| docs_used | Integer | Document pages used |
| period_start | Date | Usage period start |
| period_end | Date | Usage period end |
| created_at | Timestamp | Creation timestamp |
| updated_at | Timestamp | Last update timestamp |

## Predefined Plans

The system comes with the following predefined plans:

### Lite Plan
- **Price**: $15/month, $150/year
- **Standard Messages**: 4,000 (hard cap)
- **UPM Messages**: 250 (hard cap)
- **Images**: 5
- **Audio Minutes**: 2
- **Document Pages**: 50

### Core Plan
- **Price**: $29/month, $290/year
- **Standard Messages**: 6,000 (hard cap)
- **UPM Messages**: 400 (hard cap)
- **Images**: 20
- **Audio Minutes**: 10
- **Document Pages**: 200

### Power Plan
- **Price**: $49/month, $490/year
- **Standard Messages**: 10,000 (hard cap)
- **UPM Messages**: 600 (hard cap)
- **Images**: 50
- **Audio Minutes**: 30
- **Document Pages**: 1,000

### Power+ Plan
- **Price**: $69/month, $690/year
- **Standard Messages**: 15,000 (hard cap)
- **UPM Messages**: 800 (hard cap)
- **Images**: 100
- **Audio Minutes**: 60
- **Document Pages**: 5,000

### Custom Plan
- **Price**: Dynamic per-unit pricing
- **Standard Messages**: Unlimited
- **UPM Messages**: Unlimited
- **Images**: Unlimited
- **Audio Minutes**: Unlimited
- **Document Pages**: Unlimited

## Custom Plan Pricing

Custom plans use the following per-unit pricing:

- **Standard Messages**: $0.005 per message
- **UPM Messages**: $0.05 per message
- **Images**: $0.02 per image
- **Audio Minutes**: $0.01 per minute
- **Document Pages**: $0.002 per page
- **Minimum Monthly Fee**: $15.00

## Abuse Prevention Rules

The system includes rules to prevent custom plan abuse:

| Price Range | Suggested Plan |
|-------------|----------------|
| $15 - $29 | Lite |
| $29 - $49 | Core |
| $49 - $69 | Power |
| $69+ | Allowed freely |

## API Endpoints

### Plan Management

#### Create Plan
```http
POST /api/v1/subscription/plans
```

**Request Body:**
```json
{
  "name": "Premium Plan",
  "price_monthly": 99.99,
  "price_yearly": 999.99,
  "is_custom": false
}
```

#### Get All Plans
```http
GET /api/v1/subscription/plans?skip=0&limit=100
```

#### Get Plan by UUID
```http
GET /api/v1/subscription/plans/{plan_uuid}
```

#### Update Plan
```http
PUT /api/v1/subscription/plans/{plan_uuid}
```

#### Delete Plan
```http
DELETE /api/v1/subscription/plans/{plan_uuid}
```

### Plan Allowance Management

#### Create Plan Allowance
```http
POST /api/v1/subscription/plans/{plan_uuid}/allowance
```

**Request Body:**
```json
{
  "standard_messages": 10000,
  "upm_messages": 500,
  "images": 50,
  "audio_minutes": 30,
  "doc_pages": 1000
}
```

#### Get Plan Allowance
```http
GET /api/v1/subscription/plans/{plan_uuid}/allowance
```

### Custom Plan Pricing

#### Create Custom Plan Pricing
```http
POST /api/v1/subscription/custom-plan-pricing
```

**Request Body:**
```json
{
  "price_per_sm": 0.005,
  "price_per_upm": 0.05,
  "price_per_image": 0.02,
  "price_per_audio": 0.01,
  "price_per_doc": 0.002,
  "min_monthly_fee": 15.00
}
```

#### Get Latest Custom Plan Pricing
```http
GET /api/v1/subscription/custom-plan-pricing
```

### Custom Plan Rules

#### Create Custom Plan Rule
```http
POST /api/v1/subscription/custom-plan-rules
```

**Request Body:**
```json
{
  "min_price": 15.00,
  "max_price": 29.00,
  "suggested_plan_id": 1
}
```

#### Check Custom Plan Rule by Price
```http
GET /api/v1/subscription/custom-plan-rules/check?price=25.50
```

### User Subscriptions

#### Create User Subscription
```http
POST /api/v1/subscription/user-subscriptions
```

**Request Body:**
```json
{
  "user_id": 123,
  "plan_id": 1,
  "custom_config": null,
  "start_date": "2024-01-01",
  "end_date": "2024-12-31",
  "is_active": true
}
```

#### Get User Active Subscription
```http
GET /api/v1/subscription/users/{user_id}/subscription
```

### User Usage

#### Create User Usage Record
```http
POST /api/v1/subscription/user-usage
```

**Request Body:**
```json
{
  "user_id": 123,
  "plan_id": 1,
  "sm_used": 100,
  "upm_used": 5,
  "images_used": 2,
  "audio_used": 10,
  "docs_used": 50,
  "period_start": "2024-01-01",
  "period_end": "2024-01-31"
}
```

#### Get User Current Usage
```http
GET /api/v1/subscription/users/{user_id}/usage/{plan_id}
```

### Business Logic

#### Check Usage Limits
```http
POST /api/v1/subscription/usage/check-limits?user_id=123&plan_id=1&sm_usage=50&upm_usage=2&images_usage=1&audio_usage=5&docs_usage=25
```

**Response:**
```json
{
  "current_usage": {
    "user_id": 123,
    "plan_id": 1,
    "sm_used": 1000,
    "upm_used": 50,
    "images_used": 10,
    "audio_used": 20,
    "docs_used": 100,
    "period_start": "2024-01-01",
    "period_end": "2024-01-31"
  },
  "allowance": {
    "plan_id": 1,
    "standard_messages": 4000,
    "upm_messages": 250,
    "images": 5,
    "audio_minutes": 2,
    "doc_pages": 50
  },
  "remaining": {
    "standard_messages": 2950,
    "upm_messages": 200,
    "images": -5,
    "audio_minutes": -18,
    "doc_pages": -50
  }
}
```

#### Calculate Custom Plan Cost
```http
POST /api/v1/subscription/custom-plan/calculate-cost?sm_count=1000&upm_count=50&images_count=20&audio_minutes=30&doc_pages=100
```

**Response:**
```json
{
  "cost_breakdown": {
    "standard_messages": 5.00,
    "upm_messages": 2.50,
    "images": 0.40,
    "audio_minutes": 0.30,
    "doc_pages": 0.20
  },
  "total_cost": 8.40,
  "final_cost": 15.00,
  "min_monthly_fee": 15.00,
  "suggested_plan": {
    "name": "Lite",
    "price_monthly": 15.00,
    "is_custom": false
  },
  "abuse_detected": true
}
```

## Error Handling

The system uses standardized error responses with the following structure:

```json
{
  "success": false,
  "error": {
    "type": "ERROR_TYPE",
    "message": "Human-readable error message",
    "status_code": 400,
    "error_id": "unique-error-id"
  }
}
```

### Common Error Types

- `PLAN_NOT_FOUND`: Plan with specified UUID not found
- `PLAN_ALREADY_EXISTS`: Plan with specified name already exists
- `PLAN_ALLOWANCE_NOT_FOUND`: Plan allowance not found
- `CUSTOM_PLAN_PRICING_NOT_FOUND`: Custom plan pricing not found
- `CUSTOM_PLAN_RULE_NOT_FOUND`: Custom plan rule not found
- `USER_SUBSCRIPTION_NOT_FOUND`: User subscription not found
- `USER_USAGE_NOT_FOUND`: User usage record not found
- `INSUFFICIENT_ALLOWANCE`: User has insufficient allowance for requested usage
- `CUSTOM_PLAN_ABUSE_DETECTED`: Custom plan usage suggests upgrading to a higher tier

## Startup Process

On application startup, the system automatically:

1. **Creates Predefined Plans**: Lite, Core, Power, Power+, and Custom plans
2. **Creates Plan Allowances**: Sets up usage limits for each plan
3. **Creates Custom Plan Pricing**: Establishes per-unit pricing for custom plans
4. **Creates Abuse Prevention Rules**: Sets up rules to prevent custom plan abuse

## Usage Examples

### Creating a New Plan
```python
from app.services.subscription_service import SubscriptionService
from app.schemas.plan import PlanCreate

# Create service instance
subscription_service = SubscriptionService(db)

# Create new plan
plan_data = PlanCreate(
    name="Enterprise Plan",
    price_monthly=Decimal("199.99"),
    price_yearly=Decimal("1999.99"),
    is_custom=False
)

result = subscription_service.create_plan(plan_data)
if result["success"]:
    print(f"Plan created: {result['data'].name}")
else:
    print(f"Error: {result['error']['message']}")
```

### Checking Usage Limits
```python
# Check if user has sufficient allowance
result = subscription_service.check_usage_limits(
    user_id=123,
    plan_id=1,
    sm_usage=100,
    upm_usage=5,
    images_usage=2,
    audio_usage=10,
    docs_usage=50
)

if result["success"]:
    remaining = result["data"]["remaining"]
    print(f"Remaining SM: {remaining['standard_messages']}")
else:
    print(f"Insufficient allowance: {result['error']['message']}")
```

### Calculating Custom Plan Cost
```python
# Calculate cost for custom plan usage
result = subscription_service.calculate_custom_plan_cost(
    sm_count=1000,
    upm_count=50,
    images_count=20,
    audio_minutes=30,
    doc_pages=100
)

if result["success"]:
    cost_data = result["data"]
    print(f"Total cost: ${cost_data['final_cost']}")
    if cost_data["abuse_detected"]:
        print(f"Suggested plan: {cost_data['suggested_plan'].name}")
```

## Security Considerations

1. **UUID Encoding**: All UUIDs are encoded for security in API responses
2. **Input Validation**: All inputs are validated using Pydantic schemas
3. **Error Handling**: Comprehensive error handling with standardized responses
4. **Database Transactions**: All database operations use transactions for consistency
5. **Access Control**: API endpoints should be protected with appropriate authentication

## Performance Considerations

1. **Database Indexing**: UUIDs and foreign keys are indexed for fast lookups
2. **Pagination**: List endpoints support pagination to handle large datasets
3. **Caching**: Consider caching frequently accessed data like plan allowances
4. **Batch Operations**: For bulk operations, consider implementing batch processing

## Monitoring and Logging

1. **Usage Tracking**: Monitor user usage patterns and plan adoption
2. **Error Logging**: Log all errors with appropriate context
3. **Performance Metrics**: Track API response times and database query performance
4. **Business Metrics**: Monitor plan conversions and revenue impact

## Future Enhancements

1. **Usage Analytics**: Advanced analytics and reporting
2. **Plan Recommendations**: AI-powered plan recommendations
3. **Usage Forecasting**: Predict usage patterns and suggest optimizations
4. **Integration**: Integration with payment processors and billing systems
5. **Webhooks**: Real-time notifications for usage events
6. **Multi-tenancy**: Support for multiple organizations with different pricing 