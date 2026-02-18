"""
Unit tests for ConversationService
Tests all conversation service methods and error scenarios
"""

import pytest
from unittest.mock import Mock, patch
from sqlalchemy.orm import Session
from app.services.conversation_service import ConversationService
from app.models import Conversation, ConversationUser, User
from app.constants.error_types import (
    ERROR_CONVERSATION_NOT_FOUND,
    ERROR_CONVERSATION_ACCESS_DENIED,
    ERROR_CONVERSATION_CREATION_FAILED,
    ERROR_CONVERSATION_DELETION_FAILED,
    ERROR_EMPTY_CONVERSATION_NAME,
    ERROR_CONVERSATION_NAME_TOO_LONG,
    ERROR_INVALID_PARAMETER
)

class TestConversationService:
    """Test cases for ConversationService"""
    
    @pytest.fixture
    def mock_db(self):
        """Mock database session"""
        return Mock(spec=Session)
    
    @pytest.fixture
    def conversation_service(self, mock_db):
        """ConversationService instance with mock database"""
        return ConversationService(mock_db)
    
    @pytest.fixture
    def mock_conversation(self):
        """Mock conversation object"""
        conversation = Mock(spec=Conversation)
        conversation.id = 1
        conversation.uuid = "test-uuid-123"
        conversation.name = "Test Conversation"
        conversation.created_by = 1
        conversation.created_at = "2024-01-15T10:30:00Z"
        conversation.updated_at = "2024-01-15T10:30:00Z"
        conversation.to_dict.return_value = {
            "uuid": "encoded_uuid_here",
            "name": "Test Conversation",
            "created_by": 1,
            "created_at": "2024-01-15T10:30:00Z",
            "updated_at": "2024-01-15T10:30:00Z"
        }
        return conversation
    
    @pytest.fixture
    def mock_conversation_user(self):
        """Mock conversation user object"""
        conv_user = Mock(spec=ConversationUser)
        conv_user.conversation_id = 1
        conv_user.user_id = 1
        return conv_user

    def test_create_conversation_success(self, conversation_service, mock_db, mock_conversation):
        """Test successful conversation creation"""
        # Arrange
        name = "Test Conversation"
        created_by = 1
        user_ids = [2, 3]
        
        mock_db.add = Mock()
        mock_db.flush = Mock()
        mock_db.commit = Mock()
        
        with patch('app.models.Conversation') as mock_conversation_class:
            mock_conversation_class.return_value = mock_conversation
            
            with patch('app.models.ConversationUser') as mock_conv_user_class:
                mock_conv_user_class.return_value = Mock()
                
                # Act
                result = conversation_service.create_conversation(name, created_by, user_ids)
                
                # Assert
                assert result["success"] is True
                assert result["data"] == mock_conversation.to_dict()
                mock_db.add.assert_called()
                mock_db.flush.assert_called()
                mock_db.commit.assert_called()

    def test_create_conversation_empty_name(self, conversation_service):
        """Test conversation creation with empty name"""
        # Arrange
        name = ""
        created_by = 1
        user_ids = [2, 3]
        
        # Act
        result = conversation_service.create_conversation(name, created_by, user_ids)
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_EMPTY_CONVERSATION_NAME
        assert result["error"]["error_id"] == "CONV_CREATE_001"

    def test_create_conversation_name_too_long(self, conversation_service):
        """Test conversation creation with name too long"""
        # Arrange
        name = "a" * 256  # Exceeds 255 character limit
        created_by = 1
        user_ids = [2, 3]
        
        # Act
        result = conversation_service.create_conversation(name, created_by, user_ids)
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_CONVERSATION_NAME_TOO_LONG
        assert result["error"]["error_id"] == "CONV_CREATE_002"

    def test_get_conversations_for_user_success(self, conversation_service, mock_db, mock_conversation):
        """Test successful retrieval of conversations for user"""
        # Arrange
        user_id = 1
        page = 1
        per_page = 10
        
        mock_repository_result = {
            "conversations": [mock_conversation],
            "total": 1,
            "page": 1,
            "per_page": 10,
            "total_pages": 1
        }
        
        conversation_service.conversation_repository.get_conversations_for_user.return_value = mock_repository_result
        
        # Act
        result = conversation_service.get_conversations_for_user(user_id, page, per_page)
        
        # Assert
        assert result["success"] is True
        assert result["data"]["items"] == [mock_conversation.to_dict()]
        assert result["data"]["total"] == 1
        conversation_service.conversation_repository.get_conversations_for_user.assert_called_once_with(user_id, page, per_page)

    def test_get_conversation_by_uuid_success(self, conversation_service, mock_conversation):
        """Test successful retrieval of conversation by UUID"""
        # Arrange
        conversation_uuid = "test-uuid-123"  # Decoded UUID
        user_id = 1
        
        conversation_service.conversation_repository.get_conversation_by_uuid.return_value = mock_conversation
        conversation_service.conversation_repository.check_user_access_to_conversation.return_value = True
        
        # Act
        result = conversation_service.get_conversation_by_uuid(conversation_uuid, user_id)
        
        # Assert
        assert result["success"] is True
        assert result["data"] == mock_conversation.to_dict()
        conversation_service.conversation_repository.get_conversation_by_uuid.assert_called_once_with(conversation_uuid)
        conversation_service.conversation_repository.check_user_access_to_conversation.assert_called_once_with(mock_conversation.id, user_id)

    def test_get_conversation_by_uuid_not_found(self, conversation_service):
        """Test retrieval of conversation by UUID when not found"""
        # Arrange
        conversation_uuid = "test-uuid-123"  # Decoded UUID
        user_id = 1
        
        conversation_service.conversation_repository.get_conversation_by_uuid.return_value = None
        
        # Act
        result = conversation_service.get_conversation_by_uuid(conversation_uuid, user_id)
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_CONVERSATION_NOT_FOUND
        assert result["error"]["error_id"] == "CONV_GET_002"

    def test_get_conversation_by_uuid_access_denied(self, conversation_service, mock_conversation):
        """Test retrieval of conversation by UUID when access denied"""
        # Arrange
        conversation_uuid = "test-uuid-123"  # Decoded UUID
        user_id = 1
        
        conversation_service.conversation_repository.get_conversation_by_uuid.return_value = mock_conversation
        conversation_service.conversation_repository.check_user_access_to_conversation.return_value = False
        
        # Act
        result = conversation_service.get_conversation_by_uuid(conversation_uuid, user_id)
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_CONVERSATION_ACCESS_DENIED
        assert result["error"]["error_id"] == "CONV_GET_003"

    def test_delete_conversation_success(self, conversation_service, mock_conversation, mock_db):
        """Test successful conversation deletion"""
        # Arrange
        conversation_uuid = "test-uuid-123"  # Decoded UUID
        user_id = 1
        
        conversation_service.conversation_repository.get_conversation_by_uuid.return_value = mock_conversation
        conversation_service.conversation_repository.check_user_is_creator.return_value = True
        conversation_service.conversation_repository.delete_conversation.return_value = True
        mock_db.commit = Mock()
        
        # Act
        result = conversation_service.delete_conversation(conversation_uuid, user_id)
        
        # Assert
        assert result["success"] is True
        assert result["message"] == "Conversation deleted successfully"
        conversation_service.conversation_repository.get_conversation_by_uuid.assert_called_once_with(conversation_uuid)
        conversation_service.conversation_repository.check_user_is_creator.assert_called_once_with(mock_conversation.id, user_id)
        conversation_service.conversation_repository.delete_conversation.assert_called_once_with(mock_conversation.id)
        mock_db.commit.assert_called_once()

    def test_delete_conversation_not_found(self, conversation_service):
        """Test conversation deletion when conversation not found"""
        # Arrange
        conversation_uuid = "test-uuid-123"  # Decoded UUID
        user_id = 1
        
        conversation_service.conversation_repository.get_conversation_by_uuid.return_value = None
        
        # Act
        result = conversation_service.delete_conversation(conversation_uuid, user_id)
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_CONVERSATION_NOT_FOUND
        assert result["error"]["error_id"] == "CONV_DELETE_001"

    def test_delete_conversation_access_denied(self, conversation_service, mock_conversation):
        """Test conversation deletion when user is not creator"""
        # Arrange
        conversation_uuid = "test-uuid-123"  # Decoded UUID
        user_id = 1
        
        conversation_service.conversation_repository.get_conversation_by_uuid.return_value = mock_conversation
        conversation_service.conversation_repository.check_user_is_creator.return_value = False
        
        # Act
        result = conversation_service.delete_conversation(conversation_uuid, user_id)
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_CONVERSATION_ACCESS_DENIED
        assert result["error"]["error_id"] == "CONV_DELETE_002"

    def test_delete_conversation_deletion_failed(self, conversation_service, mock_conversation, mock_db):
        """Test conversation deletion when deletion fails"""
        # Arrange
        conversation_uuid = "test-uuid-123"  # Decoded UUID
        user_id = 1
        
        conversation_service.conversation_repository.get_conversation_by_uuid.return_value = mock_conversation
        conversation_service.conversation_repository.check_user_is_creator.return_value = True
        conversation_service.conversation_repository.delete_conversation.return_value = False
        
        # Act
        result = conversation_service.delete_conversation(conversation_uuid, user_id)
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_CONVERSATION_DELETION_FAILED
        assert result["error"]["error_id"] == "CONV_DELETE_004"

    def test_create_conversation_database_error(self, conversation_service, mock_db):
        """Test conversation creation when database error occurs"""
        # Arrange
        name = "Test Conversation"
        created_by = 1
        user_ids = [2, 3]
        
        mock_db.add = Mock()
        mock_db.flush = Mock()
        mock_db.commit = Mock(side_effect=Exception("Database error"))
        mock_db.rollback = Mock()
        
        with patch('app.models.Conversation') as mock_conversation_class:
            mock_conversation_class.return_value = Mock()
            
            with patch('app.models.ConversationUser') as mock_conv_user_class:
                mock_conv_user_class.return_value = Mock()
                
                # Act
                result = conversation_service.create_conversation(name, created_by, user_ids)
                
                # Assert
                assert result["success"] is False
                assert result["error"]["type"] == ERROR_CONVERSATION_CREATION_FAILED
                assert result["error"]["error_id"] == "CONV_CREATE_003"
                mock_db.rollback.assert_called_once()

    def test_get_conversations_for_user_database_error(self, conversation_service):
        """Test get conversations when database error occurs"""
        # Arrange
        user_id = 1
        page = 1
        per_page = 10
        
        conversation_service.conversation_repository.get_conversations_for_user.side_effect = Exception("Database error")
        
        # Act
        result = conversation_service.get_conversations_for_user(user_id, page, per_page)
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_CONVERSATION_CREATION_FAILED
        assert result["error"]["error_id"] == "CONV_GET_001"

    def test_get_conversation_by_uuid_database_error(self, conversation_service):
        """Test get conversation by UUID when database error occurs"""
        # Arrange
        conversation_uuid = "test-uuid-123"  # Decoded UUID
        user_id = 1
        
        conversation_service.conversation_repository.get_conversation_by_uuid.side_effect = Exception("Database error")
        
        # Act
        result = conversation_service.get_conversation_by_uuid(conversation_uuid, user_id)
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_CONVERSATION_CREATION_FAILED
        assert result["error"]["error_id"] == "CONV_GET_005"

    def test_delete_conversation_database_error(self, conversation_service, mock_conversation, mock_db):
        """Test conversation deletion when database error occurs"""
        # Arrange
        conversation_uuid = "test-uuid-123"  # Decoded UUID
        user_id = 1
        
        conversation_service.conversation_repository.get_conversation_by_uuid.return_value = mock_conversation
        conversation_service.conversation_repository.check_user_is_creator.return_value = True
        conversation_service.conversation_repository.delete_conversation.side_effect = Exception("Database error")
        mock_db.rollback = Mock()
        
        # Act
        result = conversation_service.delete_conversation(conversation_uuid, user_id)
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_CONVERSATION_DELETION_FAILED
        assert result["error"]["error_id"] == "CONV_DELETE_004"
        mock_db.rollback.assert_called_once()

    def test_get_conversations_for_user_with_order_by_success(self, conversation_service, mock_db, mock_conversation):
        """Test successful retrieval of conversations for user with order_by parameter"""
        # Arrange
        user_id = 1
        page = 1
        per_page = 10
        order_by = "name"
        
        mock_repository_result = {
            "conversations": [mock_conversation],
            "total": 1,
            "page": 1,
            "per_page": 10,
            "total_pages": 1
        }
        
        conversation_service.conversation_repository.get_conversations_for_user.return_value = mock_repository_result
        
        # Act
        result = conversation_service.get_conversations_for_user(user_id, page, per_page, order_by)
        
        # Assert
        assert result["success"] is True
        assert result["data"]["items"] == [mock_conversation.to_dict()]
        assert result["data"]["total"] == 1
        conversation_service.conversation_repository.get_conversations_for_user.assert_called_once_with(user_id, page, per_page, order_by)

    def test_get_conversations_for_user_with_descending_order(self, conversation_service, mock_db, mock_conversation):
        """Test successful retrieval of conversations for user with descending order"""
        # Arrange
        user_id = 1
        page = 1
        per_page = 10
        order_by = "-created_at"
        
        mock_repository_result = {
            "conversations": [mock_conversation],
            "total": 1,
            "page": 1,
            "per_page": 10,
            "total_pages": 1
        }
        
        conversation_service.conversation_repository.get_conversations_for_user.return_value = mock_repository_result
        
        # Act
        result = conversation_service.get_conversations_for_user(user_id, page, per_page, order_by)
        
        # Assert
        assert result["success"] is True
        assert result["data"]["items"] == [mock_conversation.to_dict()]
        conversation_service.conversation_repository.get_conversations_for_user.assert_called_once_with(user_id, page, per_page, order_by)

    def test_get_conversations_for_user_invalid_order_by_field(self, conversation_service):
        """Test get conversations with invalid order_by field"""
        # Arrange
        user_id = 1
        page = 1
        per_page = 10
        order_by = "invalid_field"
        
        # Act
        result = conversation_service.get_conversations_for_user(user_id, page, per_page, order_by)
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_INVALID_PARAMETER
        assert result["error"]["error_id"] == "CONV_ORDER_002"
        assert "Invalid order field 'invalid_field'" in result["error"]["message"]

    def test_get_conversations_for_user_empty_order_by(self, conversation_service):
        """Test get conversations with empty order_by parameter"""
        # Arrange
        user_id = 1
        page = 1
        per_page = 10
        order_by = ""
        
        # Act
        result = conversation_service.get_conversations_for_user(user_id, page, per_page, order_by)
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_INVALID_PARAMETER
        assert result["error"]["error_id"] == "CONV_ORDER_001"
        assert "Order by parameter must be a non-empty string" in result["error"]["message"]

    def test_get_conversations_for_user_none_order_by(self, conversation_service):
        """Test get conversations with None order_by parameter"""
        # Arrange
        user_id = 1
        page = 1
        per_page = 10
        order_by = None
        
        # Act
        result = conversation_service.get_conversations_for_user(user_id, page, per_page, order_by)
        
        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_INVALID_PARAMETER
        assert result["error"]["error_id"] == "CONV_ORDER_001"

    def test_validate_order_by_valid_fields(self, conversation_service):
        """Test order_by validation with valid fields"""
        # Test all valid fields
        valid_fields = ["id", "name", "created_at", "updated_at", "created_by"]
        
        for field in valid_fields:
            # Test ascending order
            result = conversation_service._validate_order_by(field)
            assert result["valid"] is True
            
            # Test descending order
            result = conversation_service._validate_order_by(f"-{field}")
            assert result["valid"] is True

    def test_validate_order_by_invalid_field(self, conversation_service):
        """Test order_by validation with invalid field"""
        # Arrange
        order_by = "invalid_field"
        
        # Act
        result = conversation_service._validate_order_by(order_by)
        
        # Assert
        assert result["valid"] is False
        assert result["error"]["type"] == ERROR_INVALID_PARAMETER
        assert result["error"]["error_id"] == "CONV_ORDER_002"
        assert "Invalid order field 'invalid_field'" in result["error"]["message"]

    def test_validate_order_by_empty_string(self, conversation_service):
        """Test order_by validation with empty string"""
        # Arrange
        order_by = ""
        
        # Act
        result = conversation_service._validate_order_by(order_by)
        
        # Assert
        assert result["valid"] is False
        assert result["error"]["type"] == ERROR_INVALID_PARAMETER
        assert result["error"]["error_id"] == "CONV_ORDER_001"

    def test_validate_order_by_none(self, conversation_service):
        """Test order_by validation with None value"""
        # Arrange
        order_by = None
        
        # Act
        result = conversation_service._validate_order_by(order_by)
        
        # Assert
        assert result["valid"] is False
        assert result["error"]["type"] == ERROR_INVALID_PARAMETER
        assert result["error"]["error_id"] == "CONV_ORDER_001" 