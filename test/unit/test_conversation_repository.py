import pytest
from unittest.mock import Mock, patch
from sqlalchemy.orm import Session
from app.repositories.conversation_repository import ConversationRepository
from app.models.conversation import Conversation
from app.models.conversation_user import ConversationUser
from app.services.uuid_service import uuid_service

class TestConversationRepository:
    """
    Test cases for ConversationRepository class.
    """
    
    @pytest.fixture
    def mock_db(self):
        """
        Mock database session fixture.
        """
        return Mock(spec=Session)
    
    @pytest.fixture
    def conversation_repository(self, mock_db):
        """
        ConversationRepository instance with mock database.
        """
        return ConversationRepository(mock_db)
    
    @pytest.fixture
    def sample_conversation(self):
        """
        Sample conversation object for testing.
        """
        conversation = Mock(spec=Conversation)
        conversation.id = 1
        conversation.uuid = "test-uuid-123"
        conversation.name = "Test Conversation"
        conversation.created_by = 1
        conversation.to_dict.return_value = {
            "uuid": "encoded-uuid",
            "name": "Test Conversation",
            "created_by": 1
        }
        return conversation
    
    @pytest.fixture
    def sample_conversation_user(self):
        """
        Sample conversation user object for testing.
        """
        conversation_user = Mock(spec=ConversationUser)
        conversation_user.conversation_id = 1
        conversation_user.user_id = 1
        return conversation_user

    def test_create_conversation_success(self, conversation_repository, mock_db, sample_conversation):
        """
        Test successful conversation creation.
        """
        mock_db.add.return_value = None
        mock_db.flush.return_value = None
        
        with patch('app.repositories.conversation_repository.Conversation') as mock_conversation_class:
            mock_conversation_class.return_value = sample_conversation
            
            result = conversation_repository.create_conversation("Test Conversation", 1)
            
            assert result == sample_conversation
            mock_conversation_class.assert_called_once_with(
                name="Test Conversation",
                created_by=1
            )
            mock_db.add.assert_called_once_with(sample_conversation)
            mock_db.flush.assert_called_once()

    def test_add_conversation_users_success(self, conversation_repository, mock_db):
        """
        Test successful addition of conversation users.
        """
        mock_db.add.return_value = None
        
        with patch('app.repositories.conversation_repository.ConversationUser') as mock_conversation_user_class:
            mock_conversation_user_class.return_value = Mock()
            
            conversation_repository.add_conversation_users(1, [1, 2, 3])
            
            assert mock_conversation_user_class.call_count == 3
            assert mock_db.add.call_count == 3

    def test_get_conversation_by_uuid_success(self, conversation_repository, mock_db, sample_conversation):
        """
        Test successful conversation retrieval by UUID.
        """
        mock_query = Mock()
        mock_filter = Mock()
        mock_first = Mock()
        
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter
        mock_filter.first.return_value = sample_conversation
        
        result = conversation_repository.get_conversation_by_uuid("test-uuid-123")
        
        assert result == sample_conversation
        mock_db.query.assert_called_once_with(Conversation)
        mock_query.filter.assert_called_once()

    def test_get_conversation_by_uuid_not_found(self, conversation_repository, mock_db):
        """
        Test conversation retrieval by UUID when not found.
        """
        mock_query = Mock()
        mock_filter = Mock()
        mock_first = Mock()
        
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter
        mock_filter.first.return_value = None
        
        result = conversation_repository.get_conversation_by_uuid("non-existent-uuid")
        
        assert result is None

    def test_get_conversation_by_encoded_uuid_success(self, conversation_repository, sample_conversation):
        """
        Test successful conversation retrieval by encoded UUID.
        """
        with patch.object(uuid_service, 'decode_uuid', return_value="test-uuid-123"):
            with patch.object(conversation_repository, 'get_conversation_by_uuid', return_value=sample_conversation):
                result = conversation_repository.get_conversation_by_encoded_uuid("encoded-uuid")
                
                assert result == sample_conversation
                uuid_service.decode_uuid.assert_called_once_with("encoded-uuid")

    def test_get_conversation_by_encoded_uuid_invalid_uuid(self, conversation_repository):
        """
        Test conversation retrieval by encoded UUID with invalid UUID.
        """
        with patch.object(uuid_service, 'decode_uuid', side_effect=ValueError("Invalid UUID")):
            result = conversation_repository.get_conversation_by_encoded_uuid("invalid-encoded-uuid")
            
            assert result is None

    def test_get_conversations_for_user_success(self, conversation_repository, mock_db, sample_conversation):
        """
        Test successful retrieval of conversations for user with pagination.
        """
        mock_query = Mock()
        mock_join = Mock()
        mock_filter = Mock()
        mock_count = Mock()
        mock_offset = Mock()
        mock_limit = Mock()
        mock_all = Mock()
        
        mock_db.query.return_value = mock_query
        mock_query.join.return_value = mock_join
        mock_join.filter.return_value = mock_filter
        mock_filter.count.return_value = 1
        mock_filter.offset.return_value = mock_offset
        mock_offset.limit.return_value = mock_limit
        mock_limit.all.return_value = [sample_conversation]
        
        result = conversation_repository.get_conversations_for_user(1, 1, 10)
        
        assert result["conversations"] == [sample_conversation]
        assert result["total"] == 1
        assert result["page"] == 1
        assert result["per_page"] == 10
        assert result["total_pages"] == 1

    def test_check_user_access_to_conversation_true(self, conversation_repository, mock_db, sample_conversation_user):
        """
        Test user access check when user has access.
        """
        mock_query = Mock()
        mock_filter = Mock()
        mock_first = Mock()
        
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter
        mock_filter.first.return_value = sample_conversation_user
        
        result = conversation_repository.check_user_access_to_conversation(1, 1)
        
        assert result is True

    def test_check_user_access_to_conversation_false(self, conversation_repository, mock_db):
        """
        Test user access check when user doesn't have access.
        """
        mock_query = Mock()
        mock_filter = Mock()
        mock_first = Mock()
        
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter
        mock_filter.first.return_value = None
        
        result = conversation_repository.check_user_access_to_conversation(1, 1)
        
        assert result is False

    def test_check_user_is_creator_true(self, conversation_repository, mock_db, sample_conversation):
        """
        Test user creator check when user is creator.
        """
        mock_query = Mock()
        mock_filter = Mock()
        mock_first = Mock()
        
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter
        mock_filter.first.return_value = sample_conversation
        
        result = conversation_repository.check_user_is_creator(1, 1)
        
        assert result is True

    def test_check_user_is_creator_false(self, conversation_repository, mock_db, sample_conversation):
        """
        Test user creator check when user is not creator.
        """
        mock_query = Mock()
        mock_filter = Mock()
        mock_first = Mock()
        
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter
        mock_filter.first.return_value = sample_conversation
        
        result = conversation_repository.check_user_is_creator(1, 2)
        
        assert result is False

    def test_check_user_is_creator_conversation_not_found(self, conversation_repository, mock_db):
        """
        Test user creator check when conversation not found.
        """
        mock_query = Mock()
        mock_filter = Mock()
        mock_first = Mock()
        
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter
        mock_filter.first.return_value = None
        
        result = conversation_repository.check_user_is_creator(1, 1)
        
        assert result is False

    def test_delete_conversation_success(self, conversation_repository, mock_db, sample_conversation):
        """
        Test successful conversation deletion.
        """
        mock_query = Mock()
        mock_filter = Mock()
        mock_first = Mock()
        
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter
        mock_filter.first.return_value = sample_conversation
        
        result = conversation_repository.delete_conversation(1)
        
        assert result is True
        mock_db.delete.assert_called_once_with(sample_conversation)

    def test_delete_conversation_not_found(self, conversation_repository, mock_db):
        """
        Test conversation deletion when conversation not found.
        """
        mock_query = Mock()
        mock_filter = Mock()
        mock_first = Mock()
        
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter
        mock_filter.first.return_value = None
        
        result = conversation_repository.delete_conversation(1)
        
        assert result is False
        mock_db.delete.assert_not_called()

    def test_get_conversation_participants_success(self, conversation_repository, mock_db):
        """
        Test successful retrieval of conversation participants.
        """
        mock_conversation_users = [
            Mock(user_id=1),
            Mock(user_id=2),
            Mock(user_id=3)
        ]
        
        mock_query = Mock()
        mock_filter = Mock()
        mock_all = Mock()
        
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter
        mock_filter.all.return_value = mock_conversation_users
        
        result = conversation_repository.get_conversation_participants(1)
        
        assert result == [1, 2, 3]

    def test_update_conversation_name_success(self, conversation_repository, mock_db, sample_conversation):
        """
        Test successful conversation name update.
        """
        mock_query = Mock()
        mock_filter = Mock()
        mock_first = Mock()
        
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter
        mock_filter.first.return_value = sample_conversation
        
        result = conversation_repository.update_conversation_name(1, "New Name")
        
        assert result is True
        assert sample_conversation.name == "New Name"

    def test_update_conversation_name_not_found(self, conversation_repository, mock_db):
        """
        Test conversation name update when conversation not found.
        """
        mock_query = Mock()
        mock_filter = Mock()
        mock_first = Mock()
        
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter
        mock_filter.first.return_value = None
        
        result = conversation_repository.update_conversation_name(1, "New Name")
        
        assert result is False

    def test_get_conversations_for_user_with_order_by(self, conversation_repository, mock_db, sample_conversation):
        """
        Test get conversations for user with order_by parameter.
        """
        mock_query = Mock()
        mock_join = Mock()
        mock_filter = Mock()
        mock_count = Mock()
        mock_offset = Mock()
        mock_limit = Mock()
        mock_all = Mock()
        
        mock_db.query.return_value = mock_query
        mock_query.join.return_value = mock_join
        mock_join.filter.return_value = mock_filter
        mock_filter.count.return_value = 1
        mock_filter.offset.return_value = mock_offset
        mock_offset.limit.return_value = mock_limit
        mock_limit.all.return_value = [sample_conversation]
        
        result = conversation_repository.get_conversations_for_user(1, 1, 10, "name")
        
        assert result["conversations"] == [sample_conversation]
        assert result["total"] == 1
        assert result["page"] == 1
        assert result["per_page"] == 10
        assert result["total_pages"] == 1

    def test_apply_ordering_ascending(self, conversation_repository):
        """
        Test _apply_ordering method with ascending order.
        """
        mock_query = Mock()
        mock_order_by = Mock()
        
        mock_query.order_by.return_value = mock_order_by
        
        result = conversation_repository._apply_ordering(mock_query, "name")
        
        mock_query.order_by.assert_called_once()
        assert result == mock_order_by

    def test_apply_ordering_descending(self, conversation_repository):
        """
        Test _apply_ordering method with descending order.
        """
        mock_query = Mock()
        mock_order_by = Mock()
        
        mock_query.order_by.return_value = mock_order_by
        
        result = conversation_repository._apply_ordering(mock_query, "-name")
        
        mock_query.order_by.assert_called_once()
        assert result == mock_order_by

    def test_apply_ordering_invalid_field_defaults_to_created_at(self, conversation_repository):
        """
        Test _apply_ordering method with invalid field defaults to created_at.
        """
        mock_query = Mock()
        mock_order_by = Mock()
        
        mock_query.order_by.return_value = mock_order_by
        
        result = conversation_repository._apply_ordering(mock_query, "invalid_field")
        
        mock_query.order_by.assert_called_once()
        assert result == mock_order_by

    def test_apply_ordering_all_valid_fields(self, conversation_repository):
        """
        Test _apply_ordering method with all valid fields.
        """
        mock_query = Mock()
        mock_order_by = Mock()
        
        mock_query.order_by.return_value = mock_order_by
        
        valid_fields = ["id", "name", "created_at", "updated_at", "created_by"]
        
        for field in valid_fields:
            # Test ascending
            result = conversation_repository._apply_ordering(mock_query, field)
            assert result == mock_order_by
            
            # Test descending
            result = conversation_repository._apply_ordering(mock_query, f"-{field}")
            assert result == mock_order_by 