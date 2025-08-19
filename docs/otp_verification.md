# OTP Verification Module Documentation

## Overview

The OTP (One-Time Password) Verification Module provides secure email verification functionality for user registration. This module implements a complete OTP verification flow with email notifications, token management, and user verification status updates.

## Architecture

The module follows SOLID principles and is organized into the following components:

- **Models**: Database entities for OTP tokens
- **Schemas**: Pydantic models for request/response validation
- **Repository**: Data access layer for OTP operations
- **Service**: Business logic layer for OTP functionality
- **Routes**: API endpoints for OTP operations
- **Templates**: Email templates for OTP notifications

## Database Schema

### VerifyToken Model

```sql
CREATE TABLE verify_tokens (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    otp_code VARCHAR NOT NULL,
    expiry_datetime TIMESTAMP WITH TIME ZONE NOT NULL,
    is_valid BOOLEAN DEFAULT TRUE,
    type INTEGER NOT NULL, -- 1: Registration, 2: Forgot Password
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

**Fields:**
- `id`: Primary key
- `user_id`: Foreign key reference to users table
- `otp_code`: 6-digit verification code
- `expiry_datetime`: Token expiration time (1 hour from creation)
- `is_valid`: Whether the token is still valid
- `type`: Token type (1 for registration, 2 for forgot password)
- `created_at`: Token creation timestamp

## API Endpoints

### 1. Verify OTP Code

**Endpoint:** `POST /api/v1/otp/verify`

**Description:** Verifies the OTP code sent to user's email during registration.

**Request Body:**
```json
{
    "email": "user@example.com",
    "otp_code": "123456"
}
```

**Response:**
```json
{
    "message": "Email verified successfully",
    "user_id": 1,
    "email": "user@example.com"
}
```

**Error Responses:**
- `404 Not Found`: User not found
- `400 Bad Request`: Invalid or expired OTP code

### 2. Regenerate OTP Code

**Endpoint:** `POST /api/v1/otp/regenerate`

**Description:** Regenerates and sends a new OTP code to the user's email.

**Request Body:**
```json
{
    "email": "user@example.com"
}
```

**Response:**
```json
{
    "message": "OTP code regenerated and sent successfully",
    "email": "user@example.com"
}
```

**Error Responses:**
- `404 Not Found`: User not found
- `400 Bad Request`: User is already verified
- `500 Internal Server Error`: Failed to send OTP email

## Email Template

The module includes a professional HTML email template (`app/templates/emails/otp_verification.html`) with:

- Responsive design
- Brand styling
- Clear OTP code display
- Expiry information
- Security notices

**Template Variables:**
- `{{ full_name }}`: User's full name
- `{{ otp_code }}`: 6-digit verification code

## Business Logic

### OTP Generation
- Generates 6-digit random numeric codes
- Sets 1-hour expiration time
- Invalidates previous tokens of the same type

### Verification Process
1. Validates user email exists
2. Checks OTP code matches stored token
3. Verifies token is valid and not expired
4. Invalidates used token
5. Updates user verification status

### Security Features
- Token expiration (1 hour)
- Single-use tokens
- Type-based token management
- Email validation
- User verification status tracking

## Integration with Authentication

### Registration Flow
1. User registers with email/password
2. System creates user account (unverified)
3. OTP code generated and sent via email
4. User verifies email with OTP code
5. User account marked as verified
6. User can now login

### Login Restrictions
- Unverified users cannot login
- Clear error messages guide users to verification

## Error Handling

The module provides comprehensive error handling:

- **User not found**: 404 Not Found
- **Invalid OTP**: 400 Bad Request
- **Expired OTP**: 400 Bad Request
- **Already verified**: 400 Bad Request
- **Email sending failure**: 500 Internal Server Error

## Configuration

### Environment Variables
- `SENDGRID_API_KEY`: SendGrid API key for email sending
- `DATABASE_URL`: Database connection string

### Dependencies
- `jinja2`: Template rendering
- `sendgrid`: Email service
- `sqlalchemy`: Database ORM

## Testing

The module includes comprehensive unit tests covering:

- OTP generation and validation
- Email sending functionality
- Token management
- Error scenarios
- API endpoint behavior

## Usage Examples

### Python Service Usage
```python
from app.services.otp_service import OTPService

# Initialize service
otp_service = OTPService(db_session)

# Generate and send OTP
success = otp_service.generate_and_send_otp(
    user_email="user@example.com",
    user_id=1,
    token_type=1
)

# Verify OTP
result = otp_service.verify_otp(verification_request)
```

### API Usage
```bash
# Register user (automatically sends OTP)
curl -X POST "http://localhost:8000/api/v1/auth/register" \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "username": "user", "password": "password123"}'

# Verify OTP
curl -X POST "http://localhost:8000/api/v1/otp/verify" \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "otp_code": "123456"}'

# Regenerate OTP if needed
curl -X POST "http://localhost:8000/api/v1/otp/regenerate" \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com"}'
```

## Security Considerations

1. **Token Expiration**: All OTP tokens expire after 1 hour
2. **Single Use**: Tokens are invalidated after successful verification
3. **Type Isolation**: Different token types are managed separately
4. **Email Validation**: Only verified emails can be used for OTP
5. **Rate Limiting**: Consider implementing rate limiting for OTP generation
6. **Logging**: All OTP operations are logged for security monitoring

## Future Enhancements

1. **Rate Limiting**: Implement rate limiting for OTP generation
2. **SMS OTP**: Add SMS-based OTP delivery
3. **Multi-factor Authentication**: Extend for MFA support
4. **Token Encryption**: Encrypt OTP codes in database
5. **Audit Trail**: Enhanced logging and audit capabilities 