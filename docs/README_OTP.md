# OTP Verification Module

## Overview

This module implements a complete OTP (One-Time Password) verification system for user registration. It provides secure email verification with automatic OTP generation, email delivery, and verification endpoints.

## Features

- **Automatic OTP Generation**: 6-digit numeric codes generated during registration
- **Email Delivery**: Professional HTML email templates with OTP codes
- **Token Management**: Secure storage and validation of OTP tokens
- **Expiration Handling**: 1-hour token expiration for security
- **Type-based Tokens**: Support for different token types (Registration, Forgot Password)
- **Verification Status**: Automatic user verification status updates
- **Regeneration Support**: Ability to regenerate OTP codes if needed

## Quick Start

### 1. Database Setup

Run the database migration to create the required tables:

```bash
alembic upgrade head
```

### 2. Environment Configuration

Ensure the following environment variables are set:

```bash
SENDGRID_API_KEY=your_sendgrid_api_key
DATABASE_URL=your_database_connection_string
```

### 3. API Usage

#### Registration Flow

```bash
# 1. Register user (automatically sends OTP)
curl -X POST "http://localhost:8000/api/v1/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "first_name": "John",
    "last_name": "Doe",
    "password": "password123"
  }'

# Response includes message about email verification
{
  "id": 1,
  "email": "user@example.com",
  "username": "johndoe123",
  "first_name": "John",
  "last_name": "Doe",
  "is_active": true,
  "is_verified": false,
  "created_at": "2023-01-01T12:00:00",
  "message": "Registration successful. Please check your email for verification code."
}
```

#### Verification Flow

```bash
# 2. Verify OTP code
curl -X POST "http://localhost:8000/api/v1/otp/verify" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "otp_code": "123456"
  }'

# Response
{
  "message": "Email verified successfully",
  "user_id": 1,
  "email": "user@example.com"
}
```

#### Regeneration Flow

```bash
# 3. Regenerate OTP if needed
curl -X POST "http://localhost:8000/api/v1/otp/regenerate" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com"
  }'

# Response
{
  "message": "OTP code regenerated and sent successfully",
  "email": "user@example.com"
}
```

#### Login After Verification

```bash
# 4. Login (only works after verification)
curl -X POST "http://localhost:8000/api/v1/auth/login" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "password123"
  }'

# Response
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "token_type": "bearer"
}
```

## Architecture

### Components

1. **Models** (`app/models/verify_token.py`)
   - `VerifyToken`: Database model for OTP tokens

2. **Schemas** (`app/schemas/otp.py`)
   - Request/response models for API endpoints

3. **Repository** (`app/repository/otp_repository.py`)
   - Data access layer for OTP operations

4. **Service** (`app/services/otp_service.py`)
   - Business logic for OTP functionality

5. **Routes** (`app/routes/v1/otp_routes.py`)
   - API endpoints for OTP operations

6. **Templates** (`app/templates/emails/otp_verification.html`)
   - HTML email template for OTP delivery

### Database Schema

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

## Security Features

- **Token Expiration**: All OTP tokens expire after 1 hour
- **Single Use**: Tokens are invalidated after successful verification
- **Type Isolation**: Different token types are managed separately
- **Email Validation**: Only verified emails can be used for OTP
- **Secure Generation**: Cryptographically secure random OTP generation

## Error Handling

The module provides comprehensive error handling:

| Error | Status Code | Description |
|-------|-------------|-------------|
| User not found | 404 | Email address not registered |
| Invalid OTP | 400 | OTP code is incorrect or expired |
| Already verified | 400 | User is already verified |
| Email sending failure | 500 | Failed to send verification email |

## Testing

Run the test suite:

```bash
# Unit tests
pytest test/test_otp_verification.py -v

# Integration tests
pytest test/test_otp_api.py -v
```

## Configuration

### Email Service

The module uses SendGrid for email delivery. Configure your SendGrid API key:

```bash
export SENDGRID_API_KEY="your_sendgrid_api_key"
```

### Database

Ensure your database connection is properly configured:

```bash
export DATABASE_URL="postgresql://user:password@localhost/dbname"
```

## Customization

### Email Template

The email template can be customized by modifying `app/templates/emails/otp_verification.html`. The template supports the following variables:

- `{{ full_name }}`: User's full name
- `{{ otp_code }}`: 6-digit verification code

### OTP Configuration

You can customize OTP settings in the service:

```python
# In app/services/otp_service.py
def generate_and_send_otp(self, user_email: str, user_id: int, token_type: int = 1, expiry_hours: int = 1):
    # Customize expiry time
    pass
```

## Troubleshooting

### Common Issues

1. **Email not received**
   - Check SendGrid API key configuration
   - Verify email address is correct
   - Check spam folder

2. **OTP verification fails**
   - Ensure OTP code is entered correctly
   - Check if OTP has expired (1 hour limit)
   - Verify user email exists in system

3. **Database errors**
   - Run database migrations: `alembic upgrade head`
   - Check database connection string
   - Verify table structure

### Logs

Enable debug logging to troubleshoot issues:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## API Reference

### POST /api/v1/otp/verify

Verify OTP code for email verification.

**Request:**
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

### POST /api/v1/otp/regenerate

Regenerate OTP code for email verification.

**Request:**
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

## Contributing

When contributing to this module:

1. Follow SOLID principles
2. Add comprehensive tests
3. Update documentation
4. Ensure security best practices
5. Add proper error handling

## License

This module is part of the Midora AI backend system. 