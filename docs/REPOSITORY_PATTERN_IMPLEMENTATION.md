# Repository Pattern Implementation

## Overview

This document describes the implementation of the Repository Pattern in the conversation and message modules. The pattern separates business logic from data access logic, improving code maintainability, testability, and adherence to SOLID principles.

## Architecture

### Repository Pattern Structure

The system follows a layered architecture with clear separation of concerns:

```
┌─────────────────┐
│   API Routes    │  ← HTTP endpoints and request handling
├─────────────────┤
│   Services      │  ← Business logic and orchestration
├─────────────────┤
│  Repositories   │  ← Data access and database operations
├─────────────────┤
│     Models      │  ← Database entities and relationships
└─────────────────┘
```

### Key Principles

1. **Single Responsibility Principle**: Each class has one reason to change
2. **Dependency Inversion**: High-level modules don't depend on low-level modules
3. **Separation of Concerns**: Business logic is separated from data access logic
4. **Testability**: Each layer can be tested independently

## Repository Layer

### ConversationRepository

**Location**: `app/repositories/conversation_repository.py`

**Responsibilities**:
- Database operations for conversations
- User access validation
- Conversation participant management
- UUID encoding/decoding for external APIs

**Key Methods**:

```python
class ConversationRepository:
    def create_conversation(self, name: str, created_by: int) -> Conversation
    def add_conversation_users(self, conversation_id: int, user_ids: List[int]) -> None
    def get_conversation_by_encoded_uuid(self, encoded_uuid: str) -> Optional[Conversation]
    def get_conversations_for_user(self, user_id: int, page: int, per_page: int) -> Dict[str, Any]
    def check_user_access_to_conversation(self, conversation_id: int, user_id: int) -> bool
    def check_user_is_creator(self, conversation_id: int, user_id: int) -> bool
    def delete_conversation(self, conversation_id: int) -> bool
    def get_conversation_participants(self, conversation_id: int) -> List[int]
    def update_conversation_name(self, conversation_id: int, new_name: str) -> bool
```

### MessageRepository

**Location**: `app/repositories/message_repository.py`

**Responsibilities**:
- Database operations for messages
- Message-user relationship management
- Conversation access validation for messages
- Message ownership validation

**Key Methods**:

```python
class MessageRepository:
    def create_message(self, content: str, sender_id: int, conversation_id: int) -> Message
    def add_message_users(self, message_id: int, user_ids: List[int]) -> None
    def get_message_by_encoded_uuid(self, encoded_uuid: str) -> Optional[Message]
    def get_messages_for_conversation(self, conversation_id: int, user_id: int, page: int, per_page: int) -> Dict[str, Any]
    def check_user_is_sender(self, message_id: int, user_id: int) -> bool
    def update_message_content(self, message_id: int, new_content: str) -> bool
    def delete_message(self, message_id: int) -> bool
    def get_conversation_by_encoded_uuid(self, encoded_uuid: str) -> Optional[Conversation]
    def check_user_access_to_conversation(self, conversation_id: int, user_id: int) -> bool
    def get_conversation_participants(self, conversation_id: int) -> List[int]
```

## Service Layer

### ConversationService

**Location**: `app/services/conversation_service.py`

**Responsibilities**:
- Business logic for conversation operations
- Input validation
- Error handling and response formatting
- Orchestration of repository operations

**Key Methods**:

```python
class ConversationService:
    def create_conversation(self, name: str, created_by: int, user_ids: List[int]) -> Dict[str, Any]
    def get_conversations_for_user(self, user_id: int, page: int, per_page: int) -> Dict[str, Any]
    def get_conversation_by_uuid(self, encoded_uuid: str, user_id: int) -> Dict[str, Any]
    def delete_conversation(self, encoded_uuid: str, user_id: int) -> Dict[str, Any]
```

### MessageService

**Location**: `app/services/message_service.py`

**Responsibilities**:
- Business logic for message operations
- Input validation
- Error handling and response formatting
- Orchestration of repository operations

**Key Methods**:

```python
class MessageService:
    def create_message(self, content: str, sender_id: int, conversation_uuid: str) -> Dict[str, Any]
    def get_messages_for_conversation(self, conversation_uuid: str, user_id: int, page: int, per_page: int) -> Dict[str, Any]
    def update_message(self, message_uuid: str, content: str, user_id: int) -> Dict[str, Any]
    def delete_message(self, message_uuid: str, user_id: int) -> Dict[str, Any]
```

## Benefits of Repository Pattern

### 1. Separation of Concerns

**Before (Mixed Responsibilities)**:
```python
# Old service with mixed concerns
def create_conversation(self, name: str, created_by: int, user_ids: List[int]):
    # Business validation
    if not name or not name.strip():
        return create_error_response(...)
    
    # Database operations
    conversation = Conversation(name=name.strip(), created_by=created_by)
    self.db.add(conversation)
    self.db.flush()
    
    # More database operations
    for user_id in user_ids:
        conversation_user = ConversationUser(...)
        self.db.add(conversation_user)
    
    self.db.commit()
    return {"success": True, "data": conversation.to_dict()}
```

**After (Separated Concerns)**:
```python
# Service with business logic only
def create_conversation(self, name: str, created_by: int, user_ids: List[int]):
    # Business validation
    if not name or not name.strip():
        return create_error_response(...)
    
    # Delegate to repository
    conversation = self.conversation_repository.create_conversation(name, created_by)
    self.conversation_repository.add_conversation_users(conversation.id, user_ids)
    
    self.db.commit()
    return {"success": True, "data": conversation.to_dict()}
```

### 2. Improved Testability

**Repository Testing**:
```python
def test_create_conversation_success(self, conversation_repository, mock_db):
    with patch('app.repositories.conversation_repository.Conversation') as mock_class:
        mock_class.return_value = sample_conversation
        result = conversation_repository.create_conversation("Test", 1)
        assert result == sample_conversation
```

**Service Testing**:
```python
def test_create_conversation_validation(self, conversation_service):
    with patch.object(conversation_service.conversation_repository, 'create_conversation'):
        result = conversation_service.create_conversation("", 1, [])
        assert result["success"] is False
        assert "EMPTY_CONVERSATION_NAME" in result["error"]["type"]
```

### 3. Database Abstraction

The repository pattern provides a clean abstraction over the database:

```python
# Repository handles all database complexity
def get_conversations_for_user(self, user_id: int, page: int, per_page: int):
    offset = (page - 1) * per_page
    conversations_query = self.db.query(Conversation).join(
        ConversationUser,
        Conversation.id == ConversationUser.conversation_id
    ).filter(ConversationUser.user_id == user_id)
    
    total = conversations_query.count()
    conversations = conversations_query.offset(offset).limit(per_page).all()
    
    return {
        "conversations": conversations,
        "total": total,
        "page": page,
        "per_page": per_page,
        "total_pages": (total + per_page - 1) // per_page
    }
```

### 4. UUID Handling

Repositories handle UUID encoding/decoding transparently:

```python
def get_conversation_by_encoded_uuid(self, encoded_uuid: str) -> Optional[Conversation]:
    try:
        conversation_uuid = uuid_service.decode_uuid(encoded_uuid)
        return self.get_conversation_by_uuid(conversation_uuid)
    except ValueError:
        return None
```

## Error Handling

### Repository Layer Errors

Repositories return simple success/failure indicators:

```python
def delete_conversation(self, conversation_id: int) -> bool:
    conversation = self.db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if conversation:
        self.db.delete(conversation)
        return True
    return False
```

### Service Layer Error Handling

Services handle error formatting and business logic errors:

```python
def delete_conversation(self, encoded_uuid: str, user_id: int) -> Dict[str, Any]:
    try:
        conversation = self.conversation_repository.get_conversation_by_encoded_uuid(encoded_uuid)
        
        if not conversation:
            return create_error_response(ERROR_CONVERSATION_NOT_FOUND, error_id="CONV_DELETE_001")
        
        if not self.conversation_repository.check_user_is_creator(conversation.id, user_id):
            return create_error_response(ERROR_CONVERSATION_ACCESS_DENIED, error_id="CONV_DELETE_002")
        
        if self.conversation_repository.delete_conversation(conversation.id):
            self.db.commit()
            return {"success": True, "message": "Conversation deleted successfully"}
        else:
            return create_error_response(ERROR_CONVERSATION_DELETION_FAILED, error_id="CONV_DELETE_004")
            
    except Exception as e:
        self.db.rollback()
        return create_error_response(ERROR_CONVERSATION_DELETION_FAILED, error_id="CONV_DELETE_004")
```

## Testing Strategy

### Unit Tests

1. **Repository Tests**: Test database operations in isolation
2. **Service Tests**: Test business logic with mocked repositories
3. **Integration Tests**: Test complete workflows

### Test Structure

```
test/unit/
├── test_conversation_repository.py  # Repository unit tests
├── test_message_repository.py       # Repository unit tests
├── test_conversation_service.py     # Service unit tests (updated)
└── test_message_service.py          # Service unit tests (updated)
```

## Migration Guide

### For Developers

1. **New Features**: Add repository methods first, then service methods
2. **Database Changes**: Modify repositories, services remain unchanged
3. **Business Logic**: Modify services, repositories remain unchanged
4. **Testing**: Test repositories and services separately

### Code Review Checklist

- [ ] Repository methods handle only database operations
- [ ] Service methods contain only business logic
- [ ] Error handling is appropriate for each layer
- [ ] UUID encoding/decoding is handled in repositories
- [ ] Unit tests cover both layers independently

## Performance Considerations

### Repository Optimizations

1. **Query Optimization**: Use appropriate joins and filters
2. **Pagination**: Implement efficient pagination in repositories
3. **Caching**: Consider caching frequently accessed data

### Service Optimizations

1. **Validation**: Early validation to avoid unnecessary database calls
2. **Batch Operations**: Use repository batch methods when possible
3. **Error Handling**: Fail fast with proper error responses

## Future Enhancements

1. **Generic Repository**: Create base repository class for common operations
2. **Caching Layer**: Add caching between service and repository layers
3. **Event System**: Implement domain events for complex workflows
4. **Audit Trail**: Add audit logging for data changes

## Conclusion

The Repository Pattern implementation provides:

- **Clean Architecture**: Clear separation of concerns
- **Maintainability**: Easy to modify and extend
- **Testability**: Independent testing of each layer
- **Scalability**: Easy to add new features and optimizations
- **SOLID Principles**: Adherence to software design principles

This pattern ensures that the codebase remains clean, maintainable, and follows best practices for enterprise applications. 