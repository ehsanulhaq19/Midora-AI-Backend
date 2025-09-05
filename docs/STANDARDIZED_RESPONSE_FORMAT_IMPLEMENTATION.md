# Standardized Response Format Implementation

## Overview

This document describes the implementation of a standardized success/error response format for the midora-ai-backend API. The implementation ensures consistent response structures across all API endpoints, making it easier for frontend applications to handle responses uniformly.

## Response Format Standards

### Success Response Format

All successful API responses follow this structure:

```json
{
    "success": true,
    "data": {
        // actual response data
    }
}
```

### Error Response Format

All error responses follow this structure:

```json
{
    "success": false,
    "error_type": "RELATED_ERROR_TYPE",
    "error_message": "RELATED_SHORT_MESSAGE",
    "error_id": "optional_error_id",
    "details": {
        // optional additional error details
    }
}
```

### Paginated Response Format

For list endpoints with pagination:

```json
{
    "success": true,
    "data": {
        "items": [...],
        "total": 100,
        "page": 1,
        "per_page": 20,
        "total_pages": 5
    }
}
```

### Message Response Format

For operations that only return a message:

```json
{
    "success": true,
    "data": {
        "message": "Operation completed successfully"
    }
}
```

## Implementation Details

### 1. Response Schemas (`app/schemas/response.py`)

Created standardized Pydantic schemas for all response types:

- `SuccessResponse[T]`: Generic success response wrapper
- `ErrorResponse`: Standardized error response
- `PaginatedSuccessResponse[T]`: Paginated list response wrapper
- `PaginatedData[T]`: Pagination metadata structure
- `MessageResponse`: Simple message response
- `SimpleSuccessResponse`: Success response with message only

### 2. Response Handler Utilities (`app/utils/response_handler.py`)

Created utility functions for consistent response handling:

- `create_success_response(data)`: Create standardized success response
- `create_error_response(error_type, custom_message, additional_data, error_id)`: Create standardized error response
- `create_paginated_success_response(items, total, page, per_page)`: Create paginated response
- `create_message_response(message)`: Create message response
- `raise_http_exception(error_type, custom_message, additional_data, error_id)`: Raise HTTPException with standardized error
- `handle_service_response(service_result)`: Handle service layer responses consistently
- `wrap_success_response(data)`: Wrap data in success response format
- `wrap_paginated_response(items, total, page, per_page)`: Wrap paginated data

### 3. Updated API Routes

Updated the following route files to use standardized responses:

#### Authentication Routes (`app/routes/v1/auth_routes.py`)
- `/auth/register` - Returns `SuccessResponse[UserResponse]`
- `/auth/login` - Returns `SuccessResponse[Token]`
- `/auth/refresh` - Returns `SuccessResponse[Token]`
- `/auth/logout` - Returns `SimpleSuccessResponse`
- `/auth/me` - Returns `SuccessResponse[UserResponse]`
- `/auth/forgot-password` - Returns `SuccessResponse[ForgotPasswordResponse]`
- `/auth/reset-password` - Returns `SuccessResponse[PasswordResetResponse]`

#### User Routes (`app/routes/v1/user_routes.py`)
- `/users/profile` (GET) - Returns `SuccessResponse[UserResponse]`
- `/users/profile` (PUT) - Returns `SuccessResponse[UserResponse]`

#### AI Content Routes (`app/routes/v1/ai_content.py`)
- `/ai/generate` - Returns `SuccessResponse[ContentGenerationData]`

#### Marketing Email Routes (`app/routes/v1/marketing_email_routes.py`)
- `/marketing-emails/` (POST) - Returns `SuccessResponse[MarketingEmailResponse]`

#### Conversation Routes (`app/routes/v1/conversation_routes.py`)
- `/conversations` (GET) - Returns `PaginatedSuccessResponse[ConversationResponse]`
- `/conversations/{uuid}` (GET) - Returns `SuccessResponse[ConversationResponse]`
- `/conversations` (POST) - Returns `SuccessResponse[ConversationResponse]`

#### Message Routes (`app/routes/v1/message_routes.py`)
- `/messages/conversations/{uuid}` (GET) - Returns `PaginatedSuccessResponse[MessageResponse]`
- `/messages/conversations/{uuid}` (POST) - Returns `SuccessResponse[MessageResponse]`
- `/messages/{uuid}` (PUT) - Returns `SuccessResponse[MessageResponse]`

#### OTP Routes (`app/routes/v1/otp_routes.py`)
- `/otp/registration/verify` - Returns `SuccessResponse[OTPVerificationResponse]`
- `/otp/registration/regenerate` - Returns `SuccessResponse[OTPRegenerationResponse]`

## Error Handling Improvements

### Standardized Error Types

All error responses now use consistent error types from `app/constants/error_types.py`:

- Authentication errors: `ERROR_INVALID_TOKEN`, `ERROR_UNAUTHORIZED`, etc.
- Validation errors: `ERROR_INVALID_INPUT`, `ERROR_MISSING_REQUIRED_FIELD`, etc.
- Business logic errors: `ERROR_DAILY_QUOTA_EXCEEDED`, `ERROR_PLAN_LIMIT_EXCEEDED`, etc.
- System errors: `ERROR_INTERNAL_SERVER_ERROR`, `ERROR_SERVICE_UNAVAILABLE`, etc.

### Error Response Structure

Each error response includes:
- `success`: Always `false`
- `error_type`: Specific error type constant
- `error_message`: Human-readable error message
- `error_id`: Optional unique identifier for tracking
- `details`: Optional additional error context

## Usage Examples

### Creating Success Responses

```python
from app.utils.response_handler import create_success_response, handle_service_response

# In route handler
result = some_service.create_item(data)
item_data = handle_service_response(result)

return {
    "success": True,
    "data": item_data
}
```

### Creating Error Responses

```python
from app.utils.response_handler import raise_http_exception
from app.constants.error_types import ERROR_INVALID_TOKEN

# In route handler
if not user_info:
    raise_http_exception(
        error_type=ERROR_INVALID_TOKEN,
        custom_message="Invalid or expired token",
        error_id="AUTH_001"
    )
```

### Creating Paginated Responses

```python
from app.utils.response_handler import create_paginated_success_response

# In route handler
return create_paginated_success_response(
    items=conversations,
    total=total_count,
    page=page,
    per_page=per_page
)
```

## Testing

### Response Format Tests (`test/test_response_format.py`)

Created comprehensive tests to validate:
- Success response format compliance
- Error response format compliance
- Paginated response format compliance
- Schema validation
- Endpoint-specific response formats

### Example Responses (`app/examples/response_format_examples.py`)

Created detailed examples showing:
- All response format variations
- Real-world usage scenarios
- Error handling examples
- Pagination examples

## Benefits

1. **Consistency**: All API responses follow the same structure
2. **Predictability**: Frontend applications can handle responses uniformly
3. **Error Handling**: Standardized error responses with proper error types
4. **Maintainability**: Centralized response handling utilities
5. **Documentation**: Clear examples and schemas for all response types
6. **Testing**: Comprehensive test coverage for response formats

## Migration Notes

### Breaking Changes

This implementation introduces breaking changes to existing API responses:

1. **Success responses** now wrap data in a `data` field
2. **Error responses** now use `error_type` and `error_message` instead of nested error objects
3. **Response models** have been updated to reflect the new structure

### Frontend Updates Required

Frontend applications will need to update their response handling:

```javascript
// Old format
const user = response.data;

// New format
const user = response.data.data; // or response.data if response is already parsed
```

```javascript
// Old error handling
if (response.data.error) {
    console.error(response.data.error.message);
}

// New error handling
if (!response.data.success) {
    console.error(response.data.error_message);
}
```

## Future Enhancements

1. **Response Caching**: Add caching headers to success responses
2. **Rate Limiting**: Include rate limit information in responses
3. **Request ID**: Add request ID tracking to all responses
4. **Versioning**: Add API version information to responses
5. **Metadata**: Include response metadata (processing time, etc.)

## Conclusion

The standardized response format implementation provides a solid foundation for consistent API responses across the midora-ai-backend. The implementation includes comprehensive error handling, pagination support, and extensive testing to ensure reliability and maintainability.

All major API endpoints have been updated to use the new format, and the system is ready for frontend integration with the standardized response structure.
