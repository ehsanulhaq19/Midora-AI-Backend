# Base Model API Documentation

## Overview

The `BaseModel` class provides a foundation for all database models in the Midora AI backend application. It implements common fields and functionality that are shared across all entities.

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
- **Description**: Public-facing unique identifier for API responses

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
        "uuid": uuid_service.encode_uuid(self.uuid) if self.uuid else None,
        "created_at": self.created_at.isoformat() if self.created_at else None,
        "updated_at": self.updated_at.isoformat() if self.updated_at else None
    }
```

**Returns**: Dictionary representation of the model with **encoded UUID** and ISO-formatted timestamps

**Note**: The UUID is automatically encoded using the UUID service for security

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
# Convert model to dictionary
model_dict = my_instance.to_dict()

# Result:
# {
#     "id": 1,
#     "uuid": "gAAAAABk...",  # Encoded UUID (not raw UUID)
#     "created_at": "2024-01-01T12:00:00+00:00",
#     "updated_at": None
# }
```

**Note**: The UUID is automatically encoded using the UUID service for security. The raw UUID is never exposed in API responses.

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

### 2. UUID Usage

Use UUIDs for external API responses:

```python
# ✅ Correct - Return UUID in API responses
def get_user_response(user):
    return {
        "uuid": user.uuid,
        "email": user.email,
        "name": user.name
    }

# ❌ Incorrect - Exposing internal ID
def get_user_response(user):
    return {
        "id": user.id,  # Security risk
        "email": user.email,
        "name": user.name
    }
```

### 3. Timestamp Handling

Use ISO format for API responses:

```python
# ✅ Correct
def to_api_dict(self):
    return {
        "uuid": self.uuid,
        "created_at": self.created_at.isoformat() if self.created_at else None,
        "updated_at": self.updated_at.isoformat() if self.updated_at else None
    }
```

### 4. Database Queries

Use appropriate fields for different query types:

```python
# Internal operations - use ID
user = db.query(User).filter(User.id == user_id).first()

# External operations - use UUID
user = db.query(User).filter(User.uuid == user_uuid).first()

# Timestamp queries
recent_users = db.query(User).filter(
    User.created_at >= datetime.utcnow() - timedelta(days=7)
).all()
```

### 5. Model Relationships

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

2. **Timestamp Issues**:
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
```

## Security Considerations

### UUID Security

- UUIDs are not cryptographically secure by default
- Use UUID service for additional encryption if needed
- Implement proper access controls for UUID-based operations

### Information Disclosure

- Never expose internal IDs in API responses
- Use UUIDs for all external identifiers
- Implement proper validation for UUID inputs

## Conclusion

The `BaseModel` provides a robust foundation for all database models in the application. It ensures consistency, security, and maintainability across the codebase while providing the necessary functionality for modern web applications.

Key benefits:
- **Consistency**: Standardized fields across all models
- **Security**: UUID-based external identification
- **Maintainability**: Centralized common functionality
- **Performance**: Optimized database structure and indexing 