# Marketing Email API Documentation

## Overview

The Marketing Email API provides a single endpoint for collecting email addresses from marketing landing pages. This system allows you to gather potential user emails for future promotional campaigns and app launch notifications.

## Features

- **Public Email Collection**: Allow public access to collect emails from landing pages
- **Duplicate Prevention**: Automatically prevents duplicate email registrations
- **Source Tracking**: Track the source of email collection (landing page, social media, etc.)
- **Simple Response**: Clean success/error responses for easy integration

## Base URL

```
/marketing-emails
```

## Authentication

- **Public Endpoint**: No authentication required for email collection

## API Endpoints

### 1. Create Marketing Email (Public)

**POST** `/marketing-emails/`

Create a new marketing email record. This endpoint is publicly accessible for collecting emails from landing pages.

#### Request Body

```json
{
  "email": "user@example.com",
  "source": "landing_page",
  "notes": "Optional notes about the email"
}
```

#### Request Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `email` | string | Yes | Valid email address |
| `source` | string | No | Source identifier (e.g., "landing_page", "social_media") |
| `notes` | string | No | Additional notes or tags |

#### Response

**Success (200)**
```json
{
  "message": "Marketing email saved successfully",
  "email": "user@example.com"
}
```

**Error (400) - Email Already Exists**
```json
{
  "success": false,
  "error": {
    "type": "MARKETING_EMAIL_ALREADY_EXISTS",
    "message": "Email user@example.com is already registered for marketing updates",
    "status_code": 400,
    "error_id": "MARKETING_EMAIL_001"
  }
}
```

**Error (422) - Validation Error**
```json
{
  "detail": [
    {
      "loc": ["body", "email"],
      "msg": "value is not a valid email address",
      "type": "value_error.email"
    }
  ]
}
```

## Error Codes

| Error Code | Description | HTTP Status |
|------------|-------------|-------------|
| `MARKETING_EMAIL_ALREADY_EXISTS` | Email address is already registered | 400 |
| `MARKETING_EMAIL_CREATION_FAILED` | Database error during creation | 500 |

## Usage Examples

### JavaScript/Fetch

```javascript
    const response = await fetch('/marketing-emails/', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
    email: 'user@example.com',
    source: 'landing_page',
    notes: 'User from main landing page'
      })
    });
    
    const data = await response.json();
    if (response.ok) {
  console.log('Email saved:', data.message);
    } else {
  console.error('Error:', data.error.message);
}
```

### cURL

```bash
curl -X POST "http://localhost:8000/marketing-emails/" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "source": "landing_page",
    "notes": "User from main landing page"
  }'
```

### Python/Requests

```python
import requests

response = requests.post(
    'http://localhost:8000/marketing-emails/',
    json={
        'email': 'user@example.com',
        'source': 'landing_page',
        'notes': 'User from main landing page'
    }
)

if response.status_code == 200:
    print('Email saved:', response.json()['message'])
else:
    print('Error:', response.json()['error']['message'])
```

## Integration Notes

- This endpoint is designed for public access and does not require authentication
- Duplicate emails are automatically prevented
- The response is simple and consistent for easy frontend integration
- Source tracking helps identify where emails are coming from
- Notes field allows for additional context or tags
