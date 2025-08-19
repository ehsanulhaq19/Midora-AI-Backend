# Logging System API Documentation

## Overview

The Logging System provides comprehensive error logging functionality with daily file rotation, structured error logging, and automatic log directory management. It integrates seamlessly with the existing error handling system to capture and store all application errors for monitoring and debugging purposes.

## Features

- **Daily Log Rotation**: Automatic creation of new log files based on date
- **Structured Logging**: JSON-formatted log entries with comprehensive context
- **Error Categorization**: Specialized logging methods for different error types
- **Request Context**: Automatic capture of request information for debugging
- **Log Management**: Utilities for log retrieval and cleanup
- **Middleware Integration**: Automatic error capture for unhandled exceptions

## Architecture

### Core Components

1. **LogService**: Main logging service with daily file rotation
2. **LoggingMiddleware**: FastAPI middleware for request context capture
3. **Error Handler Integration**: Enhanced error handling with automatic logging
4. **Request Context Utilities**: Helper functions for extracting request information

### Directory Structure

```
logs/
├── error/
│   ├── error_2024-01-15.log
│   ├── error_2024-01-16.log
│   └── error_2024-01-17.log
```

## API Reference

### LogService

The main logging service that handles all error logging operations.

#### Initialization

```python
from app.services.log_service import log_service

# The service is automatically initialized as a singleton
```

#### Methods

##### log_error(error_data: Dict[str, Any]) -> bool

Log a generic error with structured data.

**Parameters:**
- `error_data`: Dictionary containing error information

**Returns:**
- `bool`: True if logging successful, False otherwise

**Example:**
```python
error_data = {
    "error_type": "DATABASE_ERROR",
    "message": "Connection failed",
    "error_id": "db-123",
    "user_id": "user-456",
    "details": {"operation": "SELECT", "table": "users"}
}

success = log_service.log_error(error_data)
```

##### log_api_error(error_response: Dict[str, Any], request_data: Optional[Dict[str, Any]] = None) -> bool

Log API errors with request context.

**Parameters:**
- `error_response`: Error response dictionary from error handler
- `request_data`: Optional request context data

**Returns:**
- `bool`: True if logging successful, False otherwise

**Example:**
```python
error_response = {
    "error": {
        "type": "VALIDATION_ERROR",
        "message": "Invalid input",
        "status_code": 400,
        "error_id": "val-123"
    }
}

request_data = {
    "user_id": "user-456",
    "endpoint": "/api/users",
    "method": "POST",
    "ip_address": "192.168.1.1"
}

success = log_service.log_api_error(error_response, request_data)
```

##### log_system_error(error_type: str, message: str, error_id: Optional[str] = None, context: Optional[Dict[str, Any]] = None) -> bool

Log system-level errors.

**Parameters:**
- `error_type`: Type of error
- `message`: Error message
- `error_id`: Optional error ID
- `context`: Optional context information

**Returns:**
- `bool`: True if logging successful, False otherwise

**Example:**
```python
success = log_service.log_system_error(
    error_type="DATABASE_CONNECTION_FAILED",
    message="Unable to connect to database",
    error_id="db-conn-123",
    context={"database": "postgres", "host": "localhost"}
)
```

##### log_authentication_error(error_type: str, user_id: Optional[str] = None, ip_address: Optional[str] = None, context: Optional[Dict[str, Any]] = None) -> bool

Log authentication-related errors.

**Parameters:**
- `error_type`: Type of authentication error
- `user_id`: Optional user ID
- `ip_address`: Optional IP address
- `context`: Optional context information

**Returns:**
- `bool`: True if logging successful, False otherwise

**Example:**
```python
success = log_service.log_authentication_error(
    error_type="INVALID_CREDENTIALS",
    user_id="user-123",
    ip_address="192.168.1.1",
    context={"attempts": 3, "email": "user@example.com"}
)
```

##### log_validation_error(error_type: str, field_errors: Optional[Dict[str, str]] = None, user_id: Optional[str] = None, context: Optional[Dict[str, Any]] = None) -> bool

Log validation errors.

**Parameters:**
- `error_type`: Type of validation error
- `field_errors`: Optional field-specific errors
- `user_id`: Optional user ID
- `context`: Optional context information

**Returns:**
- `bool`: True if logging successful, False otherwise

**Example:**
```python
field_errors = {
    "email": "Invalid email format",
    "password": "Password too short"
}

success = log_service.log_validation_error(
    error_type="VALIDATION_ERROR",
    field_errors=field_errors,
    user_id="user-123",
    context={"form": "registration"}
)
```

##### log_business_logic_error(error_type: str, business_context: Optional[Dict[str, Any]] = None, user_id: Optional[str] = None) -> bool

Log business logic errors.

**Parameters:**
- `error_type`: Type of business logic error
- `business_context`: Optional business context
- `user_id`: Optional user ID

**Returns:**
- `bool`: True if logging successful, False otherwise

**Example:**
```python
business_context = {
    "plan": "free",
    "limit": 100,
    "usage": 150,
    "feature": "ai_generation"
}

success = log_service.log_business_logic_error(
    error_type="QUOTA_EXCEEDED",
    business_context=business_context,
    user_id="user-123"
)
```

##### log_database_error(error_type: str, operation: Optional[str] = None, user_id: Optional[str] = None, context: Optional[Dict[str, Any]] = None) -> bool

Log database-related errors.

**Parameters:**
- `error_type`: Type of database error
- `operation`: Optional database operation
- `user_id`: Optional user ID
- `context`: Optional context information

**Returns:**
- `bool`: True if logging successful, False otherwise

**Example:**
```python
success = log_service.log_database_error(
    error_type="CONNECTION_FAILED",
    operation="SELECT",
    user_id="user-123",
    context={"table": "users", "query": "SELECT * FROM users"}
)
```

##### log_ai_service_error(error_type: str, provider: Optional[str] = None, model: Optional[str] = None, user_id: Optional[str] = None, context: Optional[Dict[str, Any]] = None) -> bool

Log AI service errors.

**Parameters:**
- `error_type`: Type of AI service error
- `provider`: Optional AI provider name
- `model`: Optional AI model name
- `user_id`: Optional user ID
- `context`: Optional context information

**Returns:**
- `bool`: True if logging successful, False otherwise

**Example:**
```python
success = log_service.log_ai_service_error(
    error_type="API_QUOTA_EXCEEDED",
    provider="openai",
    model="gpt-4",
    user_id="user-123",
    context={"tokens_used": 1000, "request_type": "completion"}
)
```

##### log_email_service_error(error_type: str, user_id: Optional[str] = None, context: Optional[Dict[str, Any]] = None) -> bool

Log email service errors.

**Parameters:**
- `error_type`: Type of email service error
- `user_id`: Optional user ID
- `context`: Optional context information

**Returns:**
- `bool`: True if logging successful, False otherwise

**Example:**
```python
success = log_service.log_email_service_error(
    error_type="SEND_FAILED",
    user_id="user-123",
    context={"email": "user@example.com", "template": "welcome", "provider": "sendgrid"}
)
```

##### log_verification_error(error_type: str, user_id: Optional[str] = None, context: Optional[Dict[str, Any]] = None) -> bool

Log verification errors.

**Parameters:**
- `error_type`: Type of verification error
- `user_id`: Optional user ID
- `context`: Optional context information

**Returns:**
- `bool`: True if logging successful, False otherwise

**Example:**
```python
success = log_service.log_verification_error(
    error_type="OTP_EXPIRED",
    user_id="user-123",
    context={"otp_type": "email_verification", "email": "user@example.com"}
)
```

##### get_error_logs(date: Optional[str] = None, limit: int = 100) -> list

Retrieve error logs for a specific date.

**Parameters:**
- `date`: Date in YYYY-MM-DD format (defaults to today)
- `limit`: Maximum number of log entries to return

**Returns:**
- `list`: List of error log entries

**Example:**
```python
# Get today's logs
logs = log_service.get_error_logs()

# Get logs for specific date
logs = log_service.get_error_logs(date="2024-01-15")

# Get logs with limit
logs = log_service.get_error_logs(limit=50)
```

##### cleanup_old_logs(days_to_keep: int = 30) -> bool

Clean up old log files beyond the specified retention period.

**Parameters:**
- `days_to_keep`: Number of days to keep log files

**Returns:**
- `bool`: True if cleanup successful, False otherwise

**Example:**
```python
success = log_service.cleanup_old_logs(days_to_keep=30)
```

### LoggingMiddleware

FastAPI middleware for automatic request context capture and error logging.

#### Usage

```python
from fastapi import FastAPI
from app.middleware.logging_middleware import LoggingMiddleware

app = FastAPI()
app.add_middleware(LoggingMiddleware)
```

#### Features

- **Request ID Generation**: Automatically generates unique request IDs
- **Context Capture**: Captures request information for error logging
- **Exception Handling**: Logs unhandled exceptions with full context
- **IP Address Detection**: Supports various IP address detection methods

### Request Context Utilities

Helper functions for extracting request context information.

#### extract_request_context(request: Request) -> Dict[str, Any]

Extract request context information for logging purposes.

**Parameters:**
- `request`: FastAPI request object

**Returns:**
- `Dict[str, Any]`: Request context information

**Example:**
```python
from app.utils.request_context import extract_request_context

context = extract_request_context(request)
```

#### get_request_context_for_logging(request: Request, additional_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]

Get complete request context for logging with optional additional data.

**Parameters:**
- `request`: FastAPI request object
- `additional_data`: Optional additional data to include

**Returns:**
- `Dict[str, Any]`: Complete request context

**Example:**
```python
from app.utils.request_context import get_request_context_for_logging

additional_data = {"operation": "user_registration"}
context = get_request_context_for_logging(request, additional_data)
```

## Log Format

Each log entry is stored as a JSON object with the following structure:

```json
{
  "timestamp": "2024-01-15T10:30:45.123456",
  "level": "ERROR",
  "error_id": "error-123",
  "error_type": "VALIDATION_ERROR",
  "message": "Validation error: Invalid email format",
  "status_code": 400,
  "details": {
    "field_errors": {
      "email": "Invalid email format"
    },
    "form": "registration"
  },
  "user_id": "user-123",
  "request_id": "req-456",
  "endpoint": "/api/users",
  "method": "POST",
  "ip_address": "192.168.1.1",
  "user_agent": "Mozilla/5.0..."
}
```

## Error Types

The logging system supports all error types defined in `app/constants/error_types.py`:

### Authentication Errors
- `ERROR_UNAUTHENTICATED`
- `ERROR_UNAUTHORIZED`
- `ERROR_INVALID_TOKEN`
- `ERROR_TOKEN_EXPIRED`
- `ERROR_INVALID_CREDENTIALS`
- `ERROR_ACCOUNT_DISABLED`
- `ERROR_ACCOUNT_LOCKED`

### Validation Errors
- `ERROR_INVALID_INPUT`
- `ERROR_MISSING_REQUIRED_FIELD`
- `ERROR_INVALID_EMAIL_FORMAT`
- `ERROR_INVALID_PASSWORD_FORMAT`
- `ERROR_PASSWORD_TOO_WEAK`
- `ERROR_INVALID_USERNAME_FORMAT`
- `ERROR_QUERY_TOO_LONG`
- `ERROR_INVALID_MODEL`

### Business Logic Errors
- `ERROR_PLAN_LIMIT_EXCEEDED`
- `ERROR_DAILY_QUOTA_EXCEEDED`
- `ERROR_MONTHLY_QUOTA_EXCEEDED`
- `ERROR_INSUFFICIENT_TOKENS`
- `ERROR_UNETHICAL_QUERY`
- `ERROR_CONTENT_GENERATION_FAILED`

### AI Service Errors
- `ERROR_AI_SERVICE_UNAVAILABLE`
- `ERROR_AI_PROVIDER_ERROR`
- `ERROR_AI_MODEL_NOT_AVAILABLE`
- `ERROR_AI_RATE_LIMIT_EXCEEDED`
- `ERROR_AI_API_KEY_INVALID`
- `ERROR_AI_API_QUOTA_EXCEEDED`

### System Errors
- `ERROR_INTERNAL_SERVER_ERROR`
- `ERROR_SERVICE_UNAVAILABLE`
- `ERROR_GATEWAY_TIMEOUT`
- `ERROR_REQUEST_TIMEOUT`
- `ERROR_TOO_MANY_REQUESTS`

### Logging System Errors
- `ERROR_LOG_WRITE_FAILED`
- `ERROR_LOG_DIRECTORY_CREATION_FAILED`
- `ERROR_LOG_FILE_CREATION_FAILED`
- `ERROR_LOG_ROTATION_FAILED`
- `ERROR_LOG_FORMAT_INVALID`
- `ERROR_LOG_LEVEL_INVALID`

## Integration with Error Handler

The logging system is automatically integrated with the error handler. When an error response is created using the error handler functions, it is automatically logged:

```python
from app.utils.error_handler import handle_validation_error
from app.utils.request_context import get_request_context_for_logging

# This automatically logs the error
error_response = handle_validation_error(
    error_type="INVALID_EMAIL_FORMAT",
    error_id="val-123",
    request_data=get_request_context_for_logging(request)
)
```

## Configuration

The logging system uses the following configuration from `app/core/config.py`:

- Log directory: `logs/`
- Error log subdirectory: `logs/error/`
- Daily log file format: `error_YYYY-MM-DD.log`
- Default log retention: 30 days

## Best Practices

1. **Use Appropriate Error Types**: Always use the predefined error types from constants
2. **Include Context**: Provide relevant context information for better debugging
3. **User Identification**: Include user_id when available for user-specific errors
4. **Request Context**: Use request context utilities for API errors
5. **Regular Cleanup**: Schedule regular log cleanup to manage disk space
6. **Monitor Log Files**: Regularly monitor log files for error patterns

## Monitoring and Maintenance

### Log Analysis

Use the `get_error_logs()` method to analyze error patterns:

```python
# Get recent errors
logs = log_service.get_error_logs(limit=100)

# Analyze error types
error_types = {}
for log in logs:
    error_type = log.get("error_type")
    error_types[error_type] = error_types.get(error_type, 0) + 1

print("Error distribution:", error_types)
```

### Log Cleanup

Schedule regular log cleanup to prevent disk space issues:

```python
# Clean up logs older than 30 days
success = log_service.cleanup_old_logs(days_to_keep=30)
```

### Health Monitoring

Monitor the logging system health:

```python
# Check if log directory exists and is writable
import os
log_dir = Path("logs/error")
is_healthy = log_dir.exists() and os.access(log_dir, os.W_OK)
```

## Troubleshooting

### Common Issues

1. **Permission Errors**: Ensure the application has write permissions to the logs directory
2. **Disk Space**: Monitor disk space and implement log rotation
3. **File Locking**: Ensure only one process writes to log files
4. **Encoding Issues**: All log files use UTF-8 encoding

### Debug Mode

Enable debug logging for troubleshooting:

```python
# Add debug information to error logs
error_data = {
    "error_type": "DEBUG_ERROR",
    "message": "Debug information",
    "details": {"debug": True, "traceback": traceback.format_exc()}
}
log_service.log_error(error_data)
```

## Security Considerations

1. **Sensitive Data**: Never log sensitive information like passwords or API keys
2. **PII Protection**: Be careful with personally identifiable information
3. **Access Control**: Restrict access to log files
4. **Log Encryption**: Consider encrypting log files for sensitive environments
5. **Audit Trail**: Maintain audit trails for log access and modifications 