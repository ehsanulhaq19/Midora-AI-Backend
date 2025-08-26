# Authentication API Documentation

## Overview

The Authentication API provides endpoints for user registration, login, logout, and token management. This API implements secure authentication using JWT tokens and includes user type restrictions to ensure only regular users (type = 1) can access the login functionality.

## Base URL

```
POST /api/v1/auth
```

## Endpoints

### 1. User Registration

**Endpoint:** `POST /api/v1/auth/register`

**Description:** Register a new user account and send verification OTP to email.

**Request Body:**
```json
{
  "email": "user@example.com",
  "first_name": "John",
  "last_name": "Doe",
  "password": "SecurePassword123!"
}
```

**Response (Success - 200):**
```json
{
  "uuid": "encoded_uuid_here",
  "email": "user@example.com",
  "username": "johndoe123",
  "first_name": "John",
  "last_name": "Doe",
  "is_active": true,
  "is_verified": false,
  "created_at": "2024-01-01T00:00:00Z",
  "message": "Registration successful. Please check your email for verification code."
}
```

**Response (Error - 400):**
```json
{
  "success": false,
  "error": {
    "type": "EMAIL_ALREADY_REGISTERED",
    "message": "An account with this email address already exists.",
    "status_code": 400,
    "error_id": "REG_001"
  }
}
```

### 2. User Login

**Endpoint:** `POST /api/v1/auth/login`

**Description:** Authenticate user and return access and refresh tokens. **Only users with user_type = 1 (regular users) can login.**

**Request Body:**
```json
{
  "email": "user@example.com",
  "password": "SecurePassword123!"
}
```

**Response (Success - 200):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

**Response (Error - 401 - Invalid Credentials):**
```json
{
  "success": false,
  "error": {
    "type": "INVALID_CREDENTIALS",
    "message": "Incorrect email or password.",
    "status_code": 401,
    "error_id": "LOGIN_001"
  }
}
```

**Response (Error - 401 - Account Disabled):**
```json
{
  "success": false,
  "error": {
    "type": "ACCOUNT_DISABLED",
    "message": "Your account has been disabled. Please contact support.",
    "status_code": 401,
    "error_id": "LOGIN_002"
  }
}
```

**Response (Error - 401 - Not Verified):**
```json
{
  "success": false,
  "error": {
    "type": "NOT_VERIFIED_USER",
    "message": "Please verify your email before accessing this feature.",
    "status_code": 401,
    "error_id": "LOGIN_003"
  }
}
```

**Response (Error - 403 - User Type Restricted):**
```json
{
  "success": false,
  "error": {
    "type": "INSUFFICIENT_PERMISSIONS",
    "message": "You do not have sufficient permissions to perform this action.",
    "status_code": 403,
    "error_id": "LOGIN_004"
  }
}
```

### 3. Token Refresh

**Endpoint:** `POST /api/v1/auth/refresh`

**Description:** Refresh access token using refresh token.

**Request Body:**
```json
{
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

**Response (Success - 200):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

**Response (Error - 401):**
```json
{
  "success": false,
  "error": {
    "type": "INVALID_TOKEN",
    "message": "Invalid or malformed authentication token.",
    "status_code": 401,
    "error_id": "REFRESH_001"
  }
}
```

### 4. User Logout

**Endpoint:** `POST /api/v1/auth/logout`

**Description:** Logout user by clearing stored tokens.

**Headers:**
```
Authorization: Bearer <access_token>
```

**Response (Success - 200):**
```json
{
  "message": "Successfully logged out"
}
```

### 5. Get Current User

**Endpoint:** `GET /api/v1/auth/me`

**Description:** Get current user information.

**Headers:**
```
Authorization: Bearer <access_token>
```

**Response (Success - 200):**
```json
{
  "uuid": "encoded_uuid_here",
  "email": "user@example.com",
  "username": "johndoe123",
  "first_name": "John",
  "last_name": "Doe",
  "is_active": true,
  "is_verified": true,
  "user_type": "user",
  "created_at": "2024-01-01T00:00:00Z",
  "updated_at": "2024-01-01T00:00:00Z"
}
```

**Response (Error - 401):**
```json
{
  "success": false,
  "error": {
    "type": "INVALID_TOKEN",
    "message": "Invalid or expired token",
    "status_code": 401,
    "error_id": "USER_001"
  }
}
```

### 6. Forgot Password

**Endpoint:** `POST /api/v1/auth/forgot-password`

**Description:** Initiate forgot password process by sending OTP to user's email.

**Request Body:**
```json
{
  "email": "user@example.com"
}
```

**Response (Success - 200):**
```json
{
  "success": true,
  "message": "Password reset OTP sent to your email address.",
  "email": "user@example.com"
}
```

### 7. Reset Password

**Endpoint:** `POST /api/v1/auth/reset-password`

**Description:** Reset user password using OTP verification.

**Request Body:**
```json
{
  "email": "user@example.com",
  "otp_code": "123456",
  "new_password": "NewSecurePassword123!"
}
```

**Response (Success - 200):**
```json
{
  "success": true,
  "message": "Password reset successful. You can now login with your new password."
}
```

## User Types

The system supports two user types:

- **USER_TYPE_USER (1)**: Regular users who can login and access the application
- **USER_TYPE_BOT (2)**: Bot users who cannot login through the authentication API

## Security Features

1. **User Type Restriction**: Only users with `user_type = 1` can login
2. **JWT Token Authentication**: Secure token-based authentication
3. **Password Hashing**: Passwords are hashed using bcrypt
4. **Token Expiration**: Access and refresh tokens have configurable expiration times
5. **Email Verification**: Users must verify their email before accessing protected features
6. **Account Status Check**: Inactive accounts cannot login

## Error Codes

| Error ID | Description | HTTP Status |
|----------|-------------|-------------|
| REG_001 | Email already registered | 400 |
| REG_002 | Email send failed | 500 |
| LOGIN_001 | Invalid credentials | 401 |
| LOGIN_002 | Account disabled | 401 |
| LOGIN_003 | User not verified | 401 |
| LOGIN_004 | User type restricted | 403 |
| REFRESH_001 | Invalid refresh token | 401 |
| REFRESH_002 | Missing subject in token | 401 |
| REFRESH_003 | User not found for token | 401 |
| USER_001 | Invalid token | 401 |

## Rate Limiting

The authentication endpoints are subject to rate limiting to prevent abuse:

- Registration: 5 requests per hour per IP
- Login: 10 requests per minute per IP
- Forgot Password: 3 requests per hour per email

## Dependencies

- FastAPI
- SQLAlchemy
- PyJWT
- Passlib (bcrypt)
- Python-jose

## Implementation Notes

- All UUIDs returned in responses are encoded using the UUID service
- User passwords must meet minimum strength requirements
- Tokens are hashed before storage in the database
- Email verification is required for full access to the application
- Bot users (user_type = 2) are restricted from login for security reasons
