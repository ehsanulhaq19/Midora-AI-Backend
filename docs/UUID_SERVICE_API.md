# UUID Service API Documentation

## Overview

The `UUIDService` provides secure encoding and decoding of UUIDs for API transmission. It uses Fernet symmetric encryption to create non-guessable, encrypted identifiers.

## Class Definition

```python
class UUIDService:
    def __init__(self):
        self.key = getattr(settings, 'UUID_ENCRYPTION_KEY', None)
        if not self.key:
            self.key = Fernet.generate_key()
        self.cipher = Fernet(self.key)
```

## Methods

### encode_uuid(uuid_value)
Encrypts a UUID into a secure base64 string.

**Parameters:**
- `uuid_value`: UUID string or UUID object

**Returns:** Base64 encoded string

**Example:**
```python
encoded = uuid_service.encode_uuid("550e8400-e29b-41d4-a716-446655440000")
# Returns: "gAAAAABk..."
```

### decode_uuid(encoded_uuid)
Decrypts a base64 encoded string back to UUID.

**Parameters:**
- `encoded_uuid`: Base64 encoded string

**Returns:** UUID string

**Example:**
```python
decoded = uuid_service.decode_uuid("gAAAAABk...")
# Returns: "550e8400-e29b-41d4-a716-446655440000"
```

### encode_user_id(user_id)
Encodes a user ID by converting to UUID format then encoding.

**Parameters:**
- `user_id`: Integer user ID

**Returns:** Base64 encoded string

### decode_user_id(encoded_id)
Decodes an encoded user ID back to integer.

**Parameters:**
- `encoded_id`: Base64 encoded string

**Returns:** Integer user ID

### is_valid_encoded_uuid(encoded_uuid)
Validates if a string is a valid encoded UUID.

**Parameters:**
- `encoded_uuid`: String to validate

**Returns:** Boolean

## Usage Examples

### Basic UUID Encoding/Decoding
```python
from app.services.uuid_service import uuid_service

# Encode UUID
original_uuid = "550e8400-e29b-41d4-a716-446655440000"
encoded = uuid_service.encode_uuid(original_uuid)

# Decode UUID
decoded = uuid_service.decode_uuid(encoded)
assert decoded == original_uuid
```

### User ID Encoding
```python
# Encode user ID for API response
user_id = 123
encoded_id = uuid_service.encode_user_id(user_id)

# Decode in API endpoint
decoded_id = uuid_service.decode_user_id(encoded_id)
assert decoded_id == user_id
```

### Validation
```python
# Validate encoded UUID
is_valid = uuid_service.is_valid_encoded_uuid(encoded_uuid)
if is_valid:
    # Process the UUID
    pass
```

## Configuration

### Environment Variables
```bash
UUID_ENCRYPTION_KEY=your-32-byte-base64-encoded-key
```

### Settings
```python
class Settings(BaseSettings):
    UUID_ENCRYPTION_KEY: Optional[str] = None
```

## Security Considerations

- Uses Fernet symmetric encryption
- Base64 URL-safe encoding
- Configurable encryption key
- Automatic key generation (development only)

## Error Handling

```python
try:
    decoded = uuid_service.decode_uuid(encoded_uuid)
except ValueError as e:
    # Handle invalid encoded UUID
    pass
```

## Best Practices

1. **Use for API Responses**: Always encode UUIDs before sending in API responses
2. **Validate Inputs**: Check encoded UUIDs before decoding
3. **Key Management**: Use environment variables for production keys
4. **Error Handling**: Implement proper error handling for invalid UUIDs

## Performance

- Encryption/decryption overhead is minimal
- Consider caching for frequently accessed UUIDs
- Batch operations for bulk processing

## Testing

```python
def test_uuid_encoding():
    original = "550e8400-e29b-41d4-a716-446655440000"
    encoded = uuid_service.encode_uuid(original)
    decoded = uuid_service.decode_uuid(encoded)
    assert decoded == original

def test_invalid_uuid():
    with pytest.raises(ValueError):
        uuid_service.decode_uuid("invalid")
``` 