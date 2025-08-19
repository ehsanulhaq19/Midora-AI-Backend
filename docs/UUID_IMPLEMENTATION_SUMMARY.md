# UUID Implementation Summary

## Overview

This document provides a quick reference for the UUID implementation changes in the Midora AI backend.

## Key Changes

### 1. Base Model (`app/models/base.py`)
- New abstract base class with common fields
- Auto-generated UUIDs for all models
- **UUID service encoding** in to_dict() method
- Timestamp management
- Standardized serialization

### 2. UUID Service (`app/services/uuid_service.py`)
- Fernet encryption for UUID encoding/decoding
- User ID encoding/decoding
- Validation utilities
- Global service instance

### 3. Updated Models
- **User Model**: Inherits from BaseModel, uses encoded UUID in responses
- **VerifyToken Model**: Inherits from BaseModel, **ID-based relationships**

### 4. Updated Services
- **Auth Service**: Returns encoded UUIDs instead of user IDs
- **OTP Service**: Uses encoded UUIDs in verification responses

### 5. Updated Schemas
- **User Schemas**: UUID field instead of ID
- **OTP Schemas**: Encoded user UUID in responses

### 6. Updated Repositories
- **User Repository**: UUID-based queries, enhanced documentation
- **OTP Repository**: **ID-based relationships**, string timestamps

## Quick Reference

### Creating New Models
```python
from app.models.base import BaseModel

class MyModel(BaseModel):
    __tablename__ = "my_table"
    # Add your fields here
```

### Using UUID Service
```python
from app.services.uuid_service import uuid_service

# Encode UUID for API response
encoded = uuid_service.encode_uuid(user.uuid)

# Decode UUID from API request
decoded = uuid_service.decode_uuid(encoded_uuid)
```

### API Response Format
```json
{
  "uuid": "encrypted-uuid-string",
  "email": "user@example.com",
  "created_at": "2024-01-01T00:00:00Z"
}
```

### Database Queries
```python
# Internal operations (use ID)
user = db.query(User).filter(User.id == user_id).first()

# External operations (use UUID)
user = db.query(User).filter(User.uuid == user_uuid).first()
```

### Model Relationships
```python
# ✅ Correct - Use ID for relationships
class VerifyToken(BaseModel):
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    user = relationship("User", back_populates="verify_tokens")

# ❌ Incorrect - Don't use UUID for relationships
class VerifyToken(BaseModel):
    user_uuid = Column(String(36), ForeignKey("users.uuid"), nullable=False)
```

## Migration Steps

1. **Add UUID columns to existing tables**
2. **Generate UUIDs for existing records**
3. **Update foreign key relationships to use IDs**
4. **Deploy application with new models**
5. **Update API responses to use encoded UUIDs**

## Configuration

```bash
# Required for production
UUID_ENCRYPTION_KEY=your-32-byte-base64-encoded-key
```

## Dependencies

Added to `requirements.txt`:
```
cryptography==41.0.7
```

## Security Benefits

- Non-guessable identifiers
- Encrypted UUID transmission
- No internal ID exposure
- Secure API responses
- **Automatic UUID encoding** in BaseModel

## Performance Impact

- Minimal encryption overhead
- UUID indexing for queries
- Standardized response format
- Improved security posture
- **ID-based relationships** for better performance

## Key Design Decisions

### 1. UUID Encoding in BaseModel
- All models automatically encode UUIDs in responses
- Consistent security across all endpoints
- No need to manually encode in each service

### 2. ID-based Relationships
- Foreign keys use internal IDs for performance
- Relationships mapped on IDs, not UUIDs
- Better database performance and indexing
- Simpler query operations

### 3. Encoded UUIDs in API Responses
- All external identifiers are encrypted
- Consistent security model
- No internal ID exposure 