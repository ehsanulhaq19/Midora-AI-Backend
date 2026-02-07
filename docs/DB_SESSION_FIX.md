# Database Session Fix - Vector Database Service

## Problem

**Error:** `ERROR:app.services.ai_provider_key_service:Error retrieving API key for provider OpenAI: 'generator' object has no attribute 'query'`

### Root Cause
In `vector_database_service.py` line 561, the code was calling `get_db()` directly:

```python
if not db_session:
    db_session = get_db()  # ❌ This returns a generator, not a session!
```

Since `get_db()` is defined as a generator function (using `yield`), calling it returns a generator object, NOT a SQLAlchemy Session. The generator needs to be consumed (iterated) to get the actual session.

```python
# In app/core/database.py
def get_db():
    """Generator function - returns a generator, not a session directly"""
    db = SessionLocal()
    try:
        yield db  # ← yields the session
    finally:
        db.close()
```

When `AIProviderKeyService` tried to use this generator object with `db_session.query()`, it failed because generators don't have a `query()` method.

---

## Solution

### 1. Create Session Directly
Changed from using the generator to creating a session directly:

```python
if not db_session:
    from app.core.database import SessionLocal
    db_session = SessionLocal()  # ✅ Creates actual session directly
    self._own_db_session = True
else:
    self._own_db_session = False
```

### 2. Track Session Ownership
Added a flag to track whether the service created its own session:

```python
self._own_db_session = True   # We own this session, must close it
# or
self._own_db_session = False  # External session, don't close it
```

### 3. Implement Cleanup Methods
Added proper cleanup to prevent session leaks:

```python
def close(self):
    """Close database session if created by this service."""
    if self._own_db_session and self.db_session:
        try:
            self.db_session.close()
            logger.debug("Vector database service session closed")
        except Exception as e:
            logger.error(f"Error closing database session: {str(e)}")

def __del__(self):
    """Ensure session is closed when service is destroyed."""
    self.close()
```

### 4. Updated Error Handling
Changed from raising an exception to logging a warning for missing OpenAI key:

```python
# Before (breaks everything):
if openai_api_key:
    self.openai_client = OpenAI(api_key=openai_api_key)
else:
    raise ValueError("OpenAI API key not configured")

# After (graceful degradation):
if openai_api_key:
    self.openai_client = OpenAI(api_key=openai_api_key)
else:
    logger.warning("OpenAI API key not configured. Vector embeddings unavailable.")
```

### 5. Removed Unused Import
Removed the now-unused `get_db` import:

```python
# Before:
from app.core.database import get_db

# After (removed)
```

---

## Key Differences: Generator vs Direct Session

### ❌ Wrong - Using Generator
```python
db = get_db()           # Returns generator object
db.query(...)          # ❌ ERROR: 'generator' has no attribute 'query'
```

### ✅ Correct - Direct Session
```python
from app.core.database import SessionLocal
db = SessionLocal()      # Returns Session object
db.query(...)           # ✅ Works! Session has query method
```

---

## Impact

### Fixed Issues
✅ OpenAI API key retrieval from database  
✅ Vector embedding generation  
✅ Session management in vector database service  
✅ Proper resource cleanup  

### Related Services Fixed
- `VectorDatabaseService` - Can now fetch OpenAI key from database
- `AIProviderKeyService` - Receives proper session object
- All dependent embedding operations  

---

## Best Practices

### For Services Using Database

1. **Always provide a session if available:**
   ```python
   service = VectorDatabaseService(db_session=existing_session)
   ```

2. **Let service create session if needed:**
   ```python
   service = VectorDatabaseService()  # Creates its own
   ```

3. **Clean up when done:**
   ```python
   service.close()  # or let __del__ handle it
   ```

### For Generator Functions

Generator functions (with `yield`) are designed for use in contexts like:
```python
# Correct use with dependency injection:
@app.get("/route")
def endpoint(db: Session = Depends(get_db)):
    # db is the actual session here, not a generator
```

For standalone use, create sessions directly:
```python
db = SessionLocal()  # Direct session
try:
    # Use db...
finally:
    db.close()
```

---

## Testing

To verify the fix works:

```python
# This should now succeed:
service = VectorDatabaseService()
embedding = await service.generate_embedding("test text")

# With external session:
from app.core.database import SessionLocal
db = SessionLocal()
try:
    service = VectorDatabaseService(db_session=db)
    embedding = await service.generate_embedding("test text")
finally:
    db.close()
```

---

## Related Files Modified

- `app/services/vector_database_service.py` - Session handling fix
- `app/services/llm_service.py` - Stores provider keys for reference
- `app/core/config.py` - Removed environment API key settings

---

## Prevention

To avoid this in the future:

1. ✅ Always check if a function returns a generator vs an object
2. ✅ Use static analysis tools to catch generator/object mismatches
3. ✅ Type hints help: `def get_db() -> Generator[Session, None, None]:`
4. ✅ Test database service initialization with and without sessions

