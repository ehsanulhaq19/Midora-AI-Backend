# Base Model API Documentation

## Overview

The `BaseModel` class provides a foundation for all database models in the Midora AI backend application. It implements common fields and functionality that are shared across all entities, including a dual UUID system for enhanced security and internal flexibility.

## Class Definition

```python
class BaseModel(Base):
    __abstract__ = True
    
    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(String(36), unique=True, index=True, nullable=False, default=lambda: str(uuid.uuid4()))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
```

## Fields

### id
- **Type**: `Integer`
- **Primary Key**: Yes
- **Indexed**: Yes
- **Description**: Internal database identifier for the record

### uuid
- **Type**: `String(36)`
- **Unique**: Yes
- **Indexed**: Yes
- **Nullable**: No
- **Default**: Auto-generated UUID4 string
- **Description**: Original UUID stored in the database

### created_at
- **Type**: `DateTime(timezone=True)`
- **Default**: Current timestamp (server-side)
- **Description**: Timestamp when the record was created

### updated_at
- **Type**: `DateTime(timezone=True)`
- **Default**: Current timestamp on update
- **Description**: Timestamp when the record was last modified

## Methods

### __repr__()
```python
def __repr__(self):
    return f"<{self.__class__.__name__}(id={self.id}, uuid={self.uuid})>"
```

**Returns**: String representation of the model instance

### to_dict()
```python
def to_dict(self):
    return {
        "id": self.id,
        "uuid": self.uuid,  # Original UUID
        "encoded_uuid": uuid_service.encode_uuid(self.uuid) if self.uuid else None,  # Encoded UUID
        "created_at": self.created_at.isoformat() if self.created_at else None,
        "updated_at": self.updated_at.isoformat() if self.updated_at else None
    }
```

**Returns**: Dictionary representation of the model with both original and encoded UUIDs, plus ISO-formatted timestamps

**Note**: This method returns both UUIDs for internal use. For API responses, use the `format_model_response()` utility function to expose only the encoded UUID.

## UUID Handling Pattern

### Internal vs External UUIDs

The system implements a dual UUID approach:

1. **Original UUID (`uuid`)**: The actual UUID stored in the database
2. **Encoded UUID (`encoded_uuid`)**: A securely encoded version for API responses

### Internal Usage

For internal operations, both UUIDs are available:

```python
# Model instance contains both UUIDs
model_dict = my_model.to_dict()
print(model_dict["uuid"])        # Original UUID: "550e8400-e29b-41d4-a716-446655440000"
print(model_dict["encoded_uuid"]) # Encoded UUID: "00004455-5666-41d4-a716-e29b550e8400"
```

### API Response Formatting

For API responses, use the `format_model_response()` utility:

```python
from app.utils.error_handler import format_model_response

# Format for API response
api_response = format_model_response(model.to_dict())
# Result: {"uuid": "00004455-5666-41d4-a716-e29b550e8400", ...}
# Note: encoded_uuid field is removed, original UUID is hidden
```

## Usage Examples

### Creating a Model that Inherits from BaseModel

```python
from app.models.base import BaseModel
from sqlalchemy import Column, String

class MyModel(BaseModel):
    __tablename__ = "my_table"
    
    name = Column(String, nullable=False)
    description = Column(String, nullable=True)
```

### Accessing Base Model Fields

```python
# Create a new instance
my_instance = MyModel(name="Test Item")

# Access base fields
print(my_instance.id)        # None (not yet saved)
print(my_instance.uuid)      # Auto-generated UUID
print(my_instance.created_at) # None (not yet saved)
print(my_instance.updated_at) # None (not yet saved)

# Save to database
db.add(my_instance)
db.commit()

# After saving
print(my_instance.id)        # Database-generated ID
print(my_instance.uuid)      # Auto-generated UUID
print(my_instance.created_at) # Current timestamp
print(my_instance.updated_at) # None (not yet updated)
```

### Converting to Dictionary

```python
# Convert model to dictionary (internal use)
model_dict = my_instance.to_dict()

# Result:
# {
#     "id": 1,
#     "uuid": "550e8400-e29b-41d4-a716-446655440000",  # Original UUID
#     "encoded_uuid": "00004455-5666-41d4-a716-e29b550e8400",  # Encoded UUID
#     "created_at": "2024-01-01T12:00:00+00:00",
#     "updated_at": None
# }

# Format for API response
from app.utils.error_handler import format_model_response
api_dict = format_model_response(model_dict)

# Result:
# {
#     "id": 1,
#     "uuid": "00004455-5666-41d4-a716-e29b550e8400",  # Only encoded UUID
#     "created_at": "2024-01-01T12:00:00+00:00",
#     "updated_at": None
# }
```

## Service Layer Implementation

### Service Response Formatting

All services should use the formatting utilities for API responses:

```python
from app.utils.error_handler import format_model_response, format_model_list_response

class MyService:
    def get_item(self, item_id: int):
        item = self.repository.get_item_by_id(item_id)
        return {
            "success": True,
            "data": format_model_response(item.to_dict())
        }
    
    def get_items(self, page: int = 1):
        items = self.repository.get_items(page)
        return {
            "success": True,
            "data": {
                "items": format_model_list_response([item.to_dict() for item in items]),
                "page": page
            }
        }
```

### Repository Pattern

Repositories work with original UUIDs for database operations:

```python
class MyRepository:
    def get_by_uuid(self, uuid: str):
        # Use original UUID for database queries
        return self.db.query(MyModel).filter(MyModel.uuid == uuid).first()
    
    def get_by_encoded_uuid(self, encoded_uuid: str):
        # Decode UUID for database queries
        from app.services.uuid_service import uuid_service
        original_uuid = uuid_service.decode_uuid(encoded_uuid)
        return self.get_by_uuid(original_uuid)
```

## Database Schema

### Table Structure

All tables inheriting from `BaseModel` will have the following structure:

```sql
CREATE TABLE table_name (
    id SERIAL PRIMARY KEY,
    uuid VARCHAR(36) UNIQUE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE,
    -- Additional model-specific columns
);
```

### Indexes

The following indexes are automatically created:

1. **Primary Key Index**: `id`
2. **Unique Index**: `uuid`
3. **Regular Index**: `uuid` (for query performance)

## Best Practices

### 1. Model Inheritance

Always inherit from `BaseModel` for new models:

```python
# ✅ Correct
class User(BaseModel):
    __tablename__ = "users"
    # model-specific fields

# ❌ Incorrect
class User(Base):
    __tablename__ = "users"
    # Missing common fields
```

### 2. UUID Usage in Services

Use appropriate UUID handling in services:

```python
# ✅ Correct - Use formatting for API responses
def get_user_response(user):
    return format_model_response(user.to_dict())

# ✅ Correct - Use original UUID for internal operations
def get_user_by_uuid(uuid):
    return db.query(User).filter(User.uuid == uuid).first()

# ✅ Correct - Decode UUID from API requests
def get_user_by_encoded_uuid(encoded_uuid):
    original_uuid = uuid_service.decode_uuid(encoded_uuid)
    return get_user_by_uuid(original_uuid)
```

### 3. API Route Implementation

Handle UUID encoding/decoding in routes:

```python
@router.get("/{item_uuid}")
async def get_item(item_uuid: str):
    # Decode UUID from request
    try:
        decoded_uuid = uuid_service.decode_uuid(item_uuid)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid UUID")
    
    # Use decoded UUID for service call
    result = service.get_item_by_uuid(decoded_uuid)
    
    # Service returns formatted response with encoded UUID
    return result["data"]
```

### 4. Timestamp Handling

Use ISO format for API responses:

```python
# ✅ Correct
def to_api_dict(self):
    return {
        "uuid": self.encoded_uuid,  # Use encoded UUID for API
        "created_at": self.created_at.isoformat() if self.created_at else None,
        "updated_at": self.updated_at.isoformat() if self.updated_at else None
    }
```

### 5. Database Queries

Use appropriate fields for different query types:

```python
# Internal operations - use original UUID
user = db.query(User).filter(User.uuid == user_uuid).first()

# External operations - decode encoded UUID
user = db.query(User).filter(User.uuid == uuid_service.decode_uuid(encoded_uuid)).first()

# Timestamp queries
recent_users = db.query(User).filter(
    User.created_at >= datetime.utcnow() - timedelta(days=7)
).all()
```

### 6. Model Relationships

Use ID-based relationships for better performance:

```python
# ✅ Correct - Use ID for foreign keys
class VerifyToken(BaseModel):
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    user = relationship("User", back_populates="verify_tokens")

# ❌ Incorrect - Don't use UUID for foreign keys
class VerifyToken(BaseModel):
    user_uuid = Column(String(36), ForeignKey("users.uuid"), nullable=False)
```

**Benefits of ID-based relationships:**
- Better database performance
- Smaller storage footprint
- Faster joins and queries
- Simpler indexing

## Migration Considerations

### Adding BaseModel to Existing Models

1. **Add UUID Column**:
   ```sql
   ALTER TABLE existing_table ADD COLUMN uuid VARCHAR(36) UNIQUE;
   ```

2. **Generate UUIDs for Existing Records**:
   ```sql
   UPDATE existing_table SET uuid = gen_random_uuid() WHERE uuid IS NULL;
   ```

3. **Update Model Class**:
   ```python
   # Before
   class ExistingModel(Base):
       __tablename__ = "existing_table"
       id = Column(Integer, primary_key=True)
       # other fields

   # After
   class ExistingModel(BaseModel):
       __tablename__ = "existing_table"
       # other fields (id, uuid, timestamps inherited)
   ```

### Foreign Key Relationships

Update foreign key relationships to use UUIDs:

```python
# Before
user_id = Column(Integer, ForeignKey("users.id"))

# After
user_uuid = Column(String(36), ForeignKey("users.uuid"))
```

## Error Handling

### Common Issues

1. **UUID Generation Failure**:
   ```python
   try:
       new_instance = MyModel()
       db.add(new_instance)
       db.commit()
   except Exception as e:
       # Handle UUID generation or uniqueness constraint errors
       db.rollback()
   ```

2. **UUID Decoding Errors**:
   ```python
   try:
       decoded_uuid = uuid_service.decode_uuid(encoded_uuid)
   except ValueError:
       # Handle invalid encoded UUID
       raise HTTPException(status_code=400, detail="Invalid UUID")
   ```

3. **Timestamp Issues**:
   ```python
   # Handle timezone-aware timestamps
   if instance.created_at:
       formatted_time = instance.created_at.isoformat()
   else:
       formatted_time = None
   ```

## Performance Considerations

### Index Usage

- UUID indexes improve query performance for external lookups
- Consider composite indexes for common query patterns
- Monitor index usage and performance

### Storage Overhead

- UUID storage: 36 bytes per record
- Index storage: Additional space for UUID indexes
- Consider storage requirements for large datasets

## Testing

### Unit Tests

```python
def test_base_model_creation():
    model = MyModel()
    assert model.uuid is not None
    assert len(model.uuid) == 36
    assert model.created_at is None  # Not saved yet

def test_base_model_save():
    model = MyModel()
    db.add(model)
    db.commit()
    
    assert model.id is not None
    assert model.created_at is not None
    assert model.updated_at is None

def test_base_model_update():
    model = MyModel()
    db.add(model)
    db.commit()
    
    original_updated_at = model.updated_at
    model.name = "Updated Name"
    db.commit()
    
    assert model.updated_at != original_updated_at

def test_uuid_encoding():
    model = MyModel()
    model_dict = model.to_dict()
    
    assert "uuid" in model_dict
    assert "encoded_uuid" in model_dict
    assert model_dict["uuid"] != model_dict["encoded_uuid"]

def test_response_formatting():
    model = MyModel()
    model_dict = model.to_dict()
    api_response = format_model_response(model_dict)
    
    assert "uuid" in api_response
    assert "encoded_uuid" not in api_response
    assert api_response["uuid"] == model_dict["encoded_uuid"]
```

### Integration Tests

```python
def test_uuid_uniqueness():
    model1 = MyModel()
    model2 = MyModel()
    
    db.add_all([model1, model2])
    db.commit()
    
    assert model1.uuid != model2.uuid
    assert model1.id != model2.id

def test_api_uuid_flow():
    # Create model
    model = MyModel()
    db.add(model)
    db.commit()
    
    # Get encoded UUID for API
    encoded_uuid = uuid_service.encode_uuid(model.uuid)
    
    # Simulate API request with encoded UUID
    decoded_uuid = uuid_service.decode_uuid(encoded_uuid)
    retrieved_model = db.query(MyModel).filter(MyModel.uuid == decoded_uuid).first()
    
    assert retrieved_model.id == model.id
    assert retrieved_model.uuid == model.uuid
```

## Security Considerations

### UUID Security

- Original UUIDs are never exposed in API responses
- Encoded UUIDs provide additional security layer
- Use UUID service for encoding/decoding operations
- Implement proper access controls for UUID-based operations

### Information Disclosure

- Never expose internal IDs in API responses
- Use encoded UUIDs for all external identifiers
- Implement proper validation for UUID inputs
- Original UUIDs are only available internally

## Conclusion

The `BaseModel` provides a robust foundation for all database models in the application with enhanced security through dual UUID handling. It ensures consistency, security, and maintainability across the codebase while providing the necessary functionality for modern web applications.

Key benefits:
- **Consistency**: Standardized fields across all models
- **Security**: Dual UUID system with encoded external identifiers
- **Flexibility**: Internal access to both original and encoded UUIDs
- **Maintainability**: Centralized common functionality
- **Performance**: Optimized database structure and indexing 