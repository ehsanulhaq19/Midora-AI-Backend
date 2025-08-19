# Email Service Documentation

This document describes the email service implementation using SendGrid for the Midora.ai backend.

## Overview

The email service provides functionality to send emails using SendGrid API. It includes both HTML and plain text email support.

## Configuration

The service uses the `SENDGRID_API_KEY` from the application configuration (`app/core/config.py`). Make sure this environment variable is set in your `.env` file:

```env
SENDGRID_API_KEY=your_sendgrid_api_key_here
```

## API Endpoint

### Send Email

**Endpoint:** `POST /api/v1/email/send`

**Request Body:**
```json
{
  "to_email": "recipient@example.com",
  "subject": "Email Subject",
  "message": "Email message content (HTML or plain text)",
  "from_email": "sender@example.com",  // Optional, defaults to noreply@midora.ai
  "is_plain_text": false  // Optional, defaults to false (HTML)
}
```

**Response:**
```json
{
  "success": true,
  "message": "Email sent successfully",
  "to_email": "recipient@example.com",
  "subject": "Email Subject"
}
```

## Usage Examples

### HTML Email
```bash
curl -X POST "http://localhost:8000/api/v1/email/send" \
  -H "Content-Type: application/json" \
  -d '{
    "to_email": "user@example.com",
    "subject": "Welcome to Midora.ai",
    "message": "<h1>Welcome!</h1><p>Thank you for joining our platform.</p>"
  }'
```

### Plain Text Email
```bash
curl -X POST "http://localhost:8000/api/v1/email/send" \
  -H "Content-Type: application/json" \
  -d '{
    "to_email": "user@example.com",
    "subject": "Password Reset",
    "message": "Your password has been reset successfully.",
    "is_plain_text": true
  }'
```

## Service Methods

### EmailService Class

The `EmailService` class provides two main methods:

1. **`send_email(to_email, subject, message, from_email=None)`**
   - Sends HTML email
   - Returns `True` if successful, `False` otherwise

2. **`send_plain_text_email(to_email, subject, message, from_email=None)`**
   - Sends plain text email
   - Returns `True` if successful, `False` otherwise

## Error Handling

The service includes comprehensive error handling:
- Invalid email addresses are validated by Pydantic
- SendGrid API errors are caught and logged
- HTTP status codes are checked for success (200, 201, 202)
- All errors are logged for debugging

## Testing

Run the email service tests:

```bash
pytest test/unit/test_email_service.py -v
```

## Files Created

1. **`app/services/email_service.py`** - Main email service implementation
2. **`app/schemas/email.py`** - Pydantic models for request/response validation
3. **`app/routes/v1/email_routes.py`** - FastAPI route handlers
4. **`test/unit/test_email_service.py`** - Unit tests for the email service

## Notes

- The default sender email is set to `noreply@midora.ai`
- You can customize the sender email by modifying the `from_email` property in the `EmailService` class
- The service supports both HTML and plain text email formats
- All email sending operations are logged for monitoring and debugging 