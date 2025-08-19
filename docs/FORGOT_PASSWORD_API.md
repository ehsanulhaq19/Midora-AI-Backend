# Forgot Password API Documentation

## Overview

The Forgot Password API provides functionality for users to reset their passwords when they forget them. The flow consists of two main endpoints:

1. **Forgot Password** - Initiates the password reset process by sending an OTP to the user's email
2. **Password Reset** - Resets the user's password using the OTP verification

## API Endpoints

### 1. Forgot Password

**Endpoint:** `POST /api/v1/auth/forgot-password`

**Description:** Initiates the forgot password process by sending a 6-digit OTP code to the user's email address.

**Request Body:**
```json
{
    "email": "user@example.com"
}
```

**Response (Success - 200):**
```json
{
    "message": "Password reset code has been sent to your email address.",
    "email": "user@example.com"
}
```

**Response (Error - 404):**
```json
{
    "success": false,
    "error": {
        "type": "EMAIL_NOT_FOUND",
        "message": "No account found with this email address.",
        "status_code": 404,
        "error_id": "FP_001"
    }
}
```

**Response (Error - 500):**
```json
{
    "success": false,
    "error": {
        "type": "EMAIL_SEND_FAILED",
        "message": "Failed to send email. Please try again.",
        "status_code": 500,
        "error_id": "FP_002"
    }
}
```

### 2. Password Reset

**Endpoint:** `POST /api/v1/auth/reset-password`

**Description:** Resets the user's password using the OTP code sent to their email.

**Request Body:**
```json
{
    "email": "user@example.com",
    "otp_code": "123456",
    "new_password": "NewSecurePassword123!"
}
```

**Password Requirements:**
- Minimum 8 characters
- At least one uppercase letter (A-Z)
- At least one lowercase letter (a-z)
- At least one digit (0-9)
- At least one special character (!@#$%^&*()_+-=[]{}|;:,.<>?)

**Response (Success - 200):**
```json
{
    "message": "Password has been successfully reset.",
    "email": "user@example.com"
}
```

**Response (Error - 400 - Invalid OTP):**
```json
{
    "success": false,
    "error": {
        "type": "INVALID_OTP",
        "message": "Invalid or expired OTP code.",
        "status_code": 400,
        "error_id": "OTP_VERIFY_002"
    }
}
```

**Response (Error - 400 - Weak Password):**
```json
{
    "success": false,
    "error": {
        "type": "PASSWORD_TOO_WEAK",
        "message": "Password must contain at least one uppercase letter",
        "status_code": 400,
        "error_id": "PWD_002"
    }
}
```

**Response (Error - 404 - User Not Found):**
```json
{
    "success": false,
    "error": {
        "type": "USER_NOT_FOUND",
        "message": "User not found.",
        "status_code": 404,
        "error_id": "RP_001"
    }
}
```

## Error Codes

| Error Type | Status Code | Description |
|------------|-------------|-------------|
| `EMAIL_NOT_FOUND` | 404 | No account found with the provided email address |
| `EMAIL_SEND_FAILED` | 500 | Failed to send email due to service issues |
| `INVALID_OTP` | 400 | Invalid or expired OTP code |
| `PASSWORD_TOO_WEAK` | 400 | Password does not meet security requirements |
| `USER_NOT_FOUND` | 404 | User not found during password reset |
| `PASSWORD_RESET_FAILED` | 400 | Failed to update password in database |

## Security Features

1. **OTP Expiration**: OTP codes expire after 1 hour for security
2. **Single Use**: Each OTP can only be used once
3. **Token Invalidation**: Previous OTP tokens are invalidated when a new one is generated
4. **Password Strength**: Enforced password requirements for security
5. **Email Verification**: OTP is sent to the registered email address only

## Email Template

The forgot password email uses a professional HTML template (`forgot_password.html`) that includes:

- Midora AI branding
- Personalized greeting with user's full name
- Clear display of the 6-digit OTP code
- Security notices and instructions
- Expiration warning
- Professional footer

## Implementation Details

### Services Used

1. **AuthService**: Handles password validation and reset logic
2. **OTPService**: Manages OTP generation, sending, and verification
3. **EmailService**: Sends HTML emails using templates
4. **UserRepository**: Updates user password in database

### Database Operations

1. **VerifyToken**: Stores OTP codes with expiration and type
2. **User**: Updates hashed password after successful verification

### Token Types

- `REGISTRATION`: Type 1 - For email verification during registration
- `FORGOT_PASSWORD`: Type 2 - For password reset functionality

## Usage Examples

### cURL Examples

**Forgot Password:**
```bash
curl -X POST "http://localhost:8000/api/v1/auth/forgot-password" \
     -H "Content-Type: application/json" \
     -d '{"email": "user@example.com"}'
```

**Password Reset:**
```bash
curl -X POST "http://localhost:8000/api/v1/auth/reset-password" \
     -H "Content-Type: application/json" \
     -d '{
       "email": "user@example.com",
       "otp_code": "123456",
       "new_password": "NewSecurePassword123!"
     }'
```

### Python Example

```python
import requests

# Forgot Password
forgot_response = requests.post(
    "http://localhost:8000/api/v1/auth/forgot-password",
    json={"email": "user@example.com"}
)

# Password Reset
reset_response = requests.post(
    "http://localhost:8000/api/v1/auth/reset-password",
    json={
        "email": "user@example.com",
        "otp_code": "123456",
        "new_password": "NewSecurePassword123!"
    }
)
```

## Testing

The API includes comprehensive unit tests covering:

- Valid email addresses
- Invalid email addresses
- Valid OTP codes
- Invalid/expired OTP codes
- Strong passwords
- Weak passwords
- Error scenarios
- Success scenarios

## Rate Limiting

Consider implementing rate limiting for these endpoints to prevent abuse:

- Forgot Password: Limit to 3 requests per hour per email
- Password Reset: Limit to 5 attempts per hour per email

## Monitoring

Monitor the following metrics:

- Forgot password request success rate
- Email delivery success rate
- Password reset success rate
- OTP verification failure rate
- Common error patterns

## Security Considerations

1. **Email Security**: Ensure emails are sent over secure channels
2. **OTP Security**: Use cryptographically secure random number generation
3. **Password Hashing**: Use bcrypt for password hashing
4. **Rate Limiting**: Implement rate limiting to prevent abuse
5. **Logging**: Log security events for audit purposes
6. **Input Validation**: Validate all inputs to prevent injection attacks 