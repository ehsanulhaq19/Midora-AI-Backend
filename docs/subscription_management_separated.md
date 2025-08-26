# Separated Subscription Management System

## Overview

The Subscription Management System has been refactored following SOLID principles to separate concerns into individual route files and services. This modular approach provides better maintainability, testability, and follows the Single Responsibility Principle.

## Architecture

### Route Structure

The system is now organized into separate route files, each handling a specific domain:

1. **Plan Management** (`app/routes/v1/plan_routes.py`)
2. **Plan Allowance Management** (`app/routes/v1/plan_allowance_routes.py`)
3. **Custom Plan Pricing Management** (`app/routes/v1/custom_plan_pricing_routes.py`)
4. **Custom Plan Rule Management** (`app/routes/v1/custom_plan_rule_routes.py`)
5. **User Subscription Management** (`app/routes/v1/user_subscription_routes.py`)
6. **User Usage Management** (`app/routes/v1/user_usage_routes.py`)
7. **Subscription Business Logic** (`app/routes/v1/subscription_business_routes.py`)

### Service Structure

Each route file is backed by a dedicated service:

1. **PlanService** (`app/services/plan_service.py`)
2. **PlanAllowanceService** (`app/services/plan_allowance_service.py`)
3. **CustomPlanPricingService** (`app/services/custom_plan_pricing_service.py`)
4. **CustomPlanRuleService** (`app/services/custom_plan_rule_service.py`)
5. **UserSubscriptionService** (`app/services/user_subscription_service.py`)
6. **UserUsageService** (`app/services/user_usage_service.py`)
7. **SubscriptionBusinessService** (`app/services/subscription_business_service.py`)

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
POST /api/v1/subscription/plan-allowances
```

**Request Body:**
```json
{
  "plan_id": 1,
  "standard_messages": 10000,
  "upm_messages": 500,
  "images": 50,
  "audio_minutes": 30,
  "doc_pages": 1000
}
```

#### Get Plan Allowance by UUID
```http
GET /api/v1/subscription/plan-allowances/{allowance_uuid}
```

#### Get Allowance by Plan UUID
```http
GET /api/v1/subscription/plan-allowances/plan/{plan_uuid}
```

#### Update Plan Allowance
```http
PUT /api/v1/subscription/plan-allowances/{allowance_uuid}
```

#### Delete Plan Allowance
```http
DELETE /api/v1/subscription/plan-allowances/{allowance_uuid}
```

### Custom Plan Pricing Management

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

#### Get Custom Plan Pricing by UUID
```http
GET /api/v1/subscription/custom-plan-pricing/{pricing_uuid}
```

#### Update Custom Plan Pricing
```http
PUT /api/v1/subscription/custom-plan-pricing/{pricing_uuid}
```

#### Delete Custom Plan Pricing
```http
DELETE /api/v1/subscription/custom-plan-pricing/{pricing_uuid}
```

### Custom Plan Rule Management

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

#### Get Custom Plan Rule by UUID
```http
GET /api/v1/subscription/custom-plan-rules/{rule_uuid}
```

#### Check Custom Plan Rule by Price
```http
GET /api/v1/subscription/custom-plan-rules/check/price?price=25.50
```

#### Update Custom Plan Rule
```http
PUT /api/v1/subscription/custom-plan-rules/{rule_uuid}
```

#### Delete Custom Plan Rule
```http
DELETE /api/v1/subscription/custom-plan-rules/{rule_uuid}
```

### User Subscription Management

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

#### Get User Subscription by UUID
```http
GET /api/v1/subscription/user-subscriptions/{subscription_uuid}
```

#### Get User Active Subscription
```http
GET /api/v1/subscription/user-subscriptions/user/{user_id}/active
```

#### Update User Subscription
```http
PUT /api/v1/subscription/user-subscriptions/{subscription_uuid}
```

#### Delete User Subscription
```http
DELETE /api/v1/subscription/user-subscriptions/{subscription_uuid}
```

#### Deactivate User Subscription
```http
POST /api/v1/subscription/user-subscriptions/{subscription_uuid}/deactivate
```

### User Usage Management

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

#### Get User Usage by UUID
```http
GET /api/v1/subscription/user-usage/{usage_uuid}
```

#### Get User Current Usage
```http
GET /api/v1/subscription/user-usage/user/{user_id}/plan/{plan_id}/current
```

#### Update User Usage
```http
PUT /api/v1/subscription/user-usage/{usage_uuid}
```

#### Increment User Usage
```http
POST /api/v1/subscription/user-usage/{usage_uuid}/increment?sm_increment=10&upm_increment=2&images_increment=1&audio_increment=5&docs_increment=25
```

#### Delete User Usage
```http
DELETE /api/v1/subscription/user-usage/{usage_uuid}
```

### Subscription Business Logic

#### Check Usage Limits
```http
POST /api/v1/subscription/subscription-business/usage/check-limits?user_id=123&plan_id=1&sm_usage=50&upm_usage=2&images_usage=1&audio_usage=5&docs_usage=25
```

#### Calculate Custom Plan Cost
```http
POST /api/v1/subscription/subscription-business/custom-plan/calculate-cost?sm_count=1000&upm_count=50&images_count=20&audio_minutes=30&doc_pages=100
```

## Service Layer Architecture

### PlanService
- **Responsibility**: Manages subscription plan CRUD operations
- **Dependencies**: PlanRepository
- **Key Methods**: create_plan, get_plan_by_uuid, get_all_plans, update_plan, delete_plan

### PlanAllowanceService
- **Responsibility**: Manages plan allowance CRUD operations
- **Dependencies**: PlanAllowanceRepository, PlanRepository
- **Key Methods**: create_plan_allowance, get_plan_allowance_by_uuid, get_allowance_by_plan_uuid, update_plan_allowance, delete_plan_allowance

### CustomPlanPricingService
- **Responsibility**: Manages custom plan pricing configurations
- **Dependencies**: CustomPlanPricingRepository
- **Key Methods**: create_custom_plan_pricing, get_latest_custom_plan_pricing, get_custom_plan_pricing_by_uuid, update_custom_plan_pricing, delete_custom_plan_pricing

### CustomPlanRuleService
- **Responsibility**: Manages custom plan abuse prevention rules
- **Dependencies**: CustomPlanRuleRepository, PlanRepository
- **Key Methods**: create_custom_plan_rule, get_custom_plan_rule_by_uuid, get_custom_plan_rule_by_price, update_custom_plan_rule, delete_custom_plan_rule

### UserSubscriptionService
- **Responsibility**: Manages user subscription CRUD operations
- **Dependencies**: UserSubscriptionRepository, PlanRepository
- **Key Methods**: create_user_subscription, get_user_subscription_by_uuid, get_user_active_subscription, update_user_subscription, delete_user_subscription, deactivate_user_subscription

### UserUsageService
- **Responsibility**: Manages user usage tracking CRUD operations
- **Dependencies**: UserUsageRepository, PlanRepository
- **Key Methods**: create_user_usage, get_user_usage_by_uuid, get_user_current_usage, update_user_usage, increment_user_usage, delete_user_usage

### SubscriptionBusinessService
- **Responsibility**: Handles complex business logic operations
- **Dependencies**: UserUsageRepository, PlanAllowanceRepository, CustomPlanPricingRepository, CustomPlanRuleRepository, PlanRepository
- **Key Methods**: check_usage_limits, calculate_custom_plan_cost

## Benefits of Separation

### 1. Single Responsibility Principle
Each service and route file has a single, well-defined responsibility.

### 2. Improved Maintainability
- Easier to locate and fix issues
- Changes to one domain don't affect others
- Clear separation of concerns

### 3. Better Testability
- Each service can be tested in isolation
- Mocking dependencies is simpler
- Unit tests are more focused

### 4. Enhanced Scalability
- Services can be deployed independently
- Load balancing can be applied per service
- Resource allocation can be optimized

### 5. Team Development
- Multiple developers can work on different services simultaneously
- Reduced merge conflicts
- Clear ownership boundaries

## Error Handling

Each service follows a consistent error handling pattern:

```python
def some_method(self, data):
    try:
        # Business logic
        result = self.repository.some_operation(data)
        return {
            "success": True,
            "data": result,
            "message": "Operation completed successfully"
        }
    except Exception as e:
        return create_error_response(
            "ERROR_TYPE",
            f"Failed to perform operation: {str(e)}"
        )
```

## Testing Strategy

### Unit Tests
- Each service has dedicated unit tests
- Tests focus on business logic isolation
- Mocking of repository dependencies
- Error scenarios are thoroughly tested

### Integration Tests
- Test service-repository interactions
- Database operations are tested
- End-to-end workflows are validated

### API Tests
- Route handlers are tested
- Request/response validation
- Error handling at API level

## Migration from Monolithic Service

The system was refactored from a single `SubscriptionService` to multiple focused services:

1. **Extracted** business logic into domain-specific services
2. **Updated** route handlers to use new services
3. **Maintained** backward compatibility for existing functionality
4. **Added** comprehensive tests for each service
5. **Updated** documentation to reflect new structure

## Future Enhancements

### 1. Event-Driven Architecture
- Implement domain events for cross-service communication
- Use message queues for asynchronous operations

### 2. Caching Strategy
- Add Redis caching for frequently accessed data
- Implement cache invalidation strategies

### 3. Monitoring and Observability
- Add service-level metrics
- Implement distributed tracing
- Monitor service dependencies

### 4. API Versioning
- Implement proper API versioning strategy
- Maintain backward compatibility

### 5. Rate Limiting
- Add rate limiting per service
- Implement different limits for different user tiers

## Conclusion

The separated subscription management system provides a solid foundation for scalable, maintainable, and testable code. The modular architecture follows SOLID principles and enables teams to work efficiently on different parts of the system without conflicts.

Each service is focused, well-tested, and documented, making the system easier to understand, maintain, and extend as requirements evolve. 