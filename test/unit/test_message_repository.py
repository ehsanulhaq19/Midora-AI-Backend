import pytest
from unittest.mock import Mock, patch
from sqlalchemy.orm import Session
from app.repositories.message_repository import MessageRepository
from app.models.message import Message
from app.models.message_user import MessageUser
from app.services.uuid_service import uuid_service

class TestMessageRepository:
    """
    Test cases for MessageRepository class.
    """
    
    @pytest.fixture
    def mock_db(self):
        """
        Mock database session fixture.
        """
        return Mock(spec=Session)
    
    @pytest.fixture
    def message_repository(self, mock_db):
        """
        MessageRepository instance with mock database.
        """
        return MessageRepository(mock_db)
    
    @pytest.fixture
    def sample_message(self):
        """
        Sample message object for testing.
        """
        message = Mock(spec=Message)
        message.id = 1
        message.uuid = "test-message-uuid-123"
        message.content = "Test message content"
        message.sender_id = 1
        message.conversation_id = 1
        message.to_dict.return_value = {
            "uuid": "encoded-message-uuid",
            "content": "Test message content",
            "sender_id": 1,
            "conversation_id": 1
        }
        return message
    
    @pytest.fixture
    def sample_message_user(self):
        """
        Sample message user object for testing.
        """
        message_user = Mock(spec=MessageUser)
        message_user.message_id = 1
        message_user.user_id = 1
        return message_user

    def test_create_message_success(self, message_repository, mock_db, sample_message):
        """
        Test successful message creation.
        """
        mock_db.add.return_value = None
        mock_db.flush.return_value = None
        
        with patch('app.repositories.message_repository.Message') as mock_message_class:
            mock_message_class.return_value = sample_message
            
            result = message_repository.create_message("Test message content", 1, 1)
            
            assert result == sample_message
            mock_message_class.assert_called_once_with(
                content="Test message content",
                sender_id=1,
                conversation_id=1
            )
            mock_db.add.assert_called_once_with(sample_message)
            mock_db.flush.assert_called_once()

    def test_add_message_users_success(self, message_repository, mock_db):
        """
        Test successful addition of message users.
        """
        mock_db.add.return_value = None
        
        with patch('app.repositories.message_repository.MessageUser') as mock_message_user_class:
            mock_message_user_class.return_value = Mock()
            
            message_repository.add_message_users(1, [1, 2, 3])
            
            assert mock_message_user_class.call_count == 3
            assert mock_db.add.call_count == 3

    def test_get_message_by_uuid_success(self, message_repository, mock_db, sample_message):
        """
        Test successful message retrieval by UUID.
        """
        mock_query = Mock()
        mock_filter = Mock()
        mock_first = Mock()
        
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter
        mock_filter.first.return_value = sample_message
        
        result = message_repository.get_message_by_uuid("test-message-uuid-123")
        
        assert result == sample_message
        mock_db.query.assert_called_once_with(Message)
        mock_query.filter.assert_called_once()

    def test_get_message_by_uuid_not_found(self, message_repository, mock_db):
        """
        Test message retrieval by UUID when not found.
        """
        mock_query = Mock()
        mock_filter = Mock()
        mock_first = Mock()
        
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter
        mock_filter.first.return_value = None
        
        result = message_repository.get_message_by_uuid("non-existent-uuid")
        
        assert result is None

    def test_get_message_by_encoded_uuid_success(self, message_repository, sample_message):
        """
        Test successful message retrieval by encoded UUID.
        """
        with patch.object(uuid_service, 'decode_uuid', return_value="test-message-uuid-123"):
            with patch.object(message_repository, 'get_message_by_uuid', return_value=sample_message):
                result = message_repository.get_message_by_encoded_uuid("encoded-message-uuid")
                
                assert result == sample_message
                uuid_service.decode_uuid.assert_called_once_with("encoded-message-uuid")

    def test_get_message_by_encoded_uuid_invalid_uuid(self, message_repository):
        """
        Test message retrieval by encoded UUID with invalid UUID.
        """
        with patch.object(uuid_service, 'decode_uuid', side_effect=ValueError("Invalid UUID")):
            result = message_repository.get_message_by_encoded_uuid("invalid-encoded-uuid")
            
            assert result is None

    def test_get_messages_for_conversation_success(self, message_repository, mock_db, sample_message):
        """
        Test successful retrieval of messages for conversation with pagination.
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
        mock_limit.all.return_value = [sample_message]
        
        result = message_repository.get_messages_for_conversation(1, 1, 1, 20)
        
        assert result["messages"] == [sample_message]
        assert result["total"] == 1
        assert result["page"] == 1
        assert result["per_page"] == 20
        assert result["total_pages"] == 1

    def test_check_user_is_sender_true(self, message_repository, mock_db, sample_message):
        """
        Test user sender check when user is sender.
        """
        mock_query = Mock()
        mock_filter = Mock()
        mock_first = Mock()
        
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter
        mock_filter.first.return_value = sample_message
        
        result = message_repository.check_user_is_sender(1, 1)
        
        assert result is True

    def test_check_user_is_sender_false(self, message_repository, mock_db, sample_message):
        """
        Test user sender check when user is not sender.
        """
        mock_query = Mock()
        mock_filter = Mock()
        mock_first = Mock()
        
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter
        mock_filter.first.return_value = sample_message
        
        result = message_repository.check_user_is_sender(1, 2)
        
        assert result is False

    def test_check_user_is_sender_message_not_found(self, message_repository, mock_db):
        """
        Test user sender check when message not found.
        """
        mock_query = Mock()
        mock_filter = Mock()
        mock_first = Mock()
        
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter
        mock_filter.first.return_value = None
        
        result = message_repository.check_user_is_sender(1, 1)
        
        assert result is False

    def test_update_message_content_success(self, message_repository, mock_db, sample_message):
        """
        Test successful message content update.
        """
        mock_query = Mock()
        mock_filter = Mock()
        mock_first = Mock()
        
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter
        mock_filter.first.return_value = sample_message
        
        result = message_repository.update_message_content(1, "Updated content")
        
        assert result is True
        assert sample_message.content == "Updated content"

    def test_update_message_content_not_found(self, message_repository, mock_db):
        """
        Test message content update when message not found.
        """
        mock_query = Mock()
        mock_filter = Mock()
        mock_first = Mock()
        
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter
        mock_filter.first.return_value = None
        
        result = message_repository.update_message_content(1, "Updated content")
        
        assert result is False

    def test_delete_message_success(self, message_repository, mock_db, sample_message):
        """
        Test successful message deletion.
        """
        mock_query = Mock()
        mock_filter = Mock()
        mock_first = Mock()
        
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter
        mock_filter.first.return_value = sample_message
        
        result = message_repository.delete_message(1)
        
        assert result is True
        mock_db.delete.assert_called_once_with(sample_message)

    def test_delete_message_not_found(self, message_repository, mock_db):
        """
        Test message deletion when message not found.
        """
        mock_query = Mock()
        mock_filter = Mock()
        mock_first = Mock()
        
        mock_db.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter
        mock_filter.first.return_value = None
        
        result = message_repository.delete_message(1)
        
        assert result is False
        mock_db.delete.assert_not_called()

    def test_parse_order_by_ascending_id(self, message_repository):
        """
        Test parsing order_by parameter for ascending id.
        """
        from sqlalchemy import asc
        result = message_repository._parse_order_by("id")
        assert str(result) == str(asc(Message.id))

    def test_parse_order_by_descending_id(self, message_repository):
        """
        Test parsing order_by parameter for descending id.
        """
        from sqlalchemy import desc
        result = message_repository._parse_order_by("-id")
        assert str(result) == str(desc(Message.id))

    def test_parse_order_by_ascending_created_at(self, message_repository):
        """
        Test parsing order_by parameter for ascending created_at.
        """
        from sqlalchemy import asc
        result = message_repository._parse_order_by("created_at")
        assert str(result) == str(asc(Message.created_at))

    def test_parse_order_by_descending_created_at(self, message_repository):
        """
        Test parsing order_by parameter for descending created_at.
        """
        from sqlalchemy import desc
        result = message_repository._parse_order_by("-created_at")
        assert str(result) == str(desc(Message.created_at))

    def test_parse_order_by_ascending_content(self, message_repository):
        """
        Test parsing order_by parameter for ascending content.
        """
        from sqlalchemy import asc
        result = message_repository._parse_order_by("content")
        assert str(result) == str(asc(Message.content))

    def test_parse_order_by_descending_content(self, message_repository):
        """
        Test parsing order_by parameter for descending content.
        """
        from sqlalchemy import desc
        result = message_repository._parse_order_by("-content")
        assert str(result) == str(desc(Message.content))

    def test_parse_order_by_ascending_sender_id(self, message_repository):
        """
        Test parsing order_by parameter for ascending sender_id.
        """
        from sqlalchemy import asc
        result = message_repository._parse_order_by("sender_id")
        assert str(result) == str(asc(Message.sender_id))

    def test_parse_order_by_descending_sender_id(self, message_repository):
        """
        Test parsing order_by parameter for descending sender_id.
        """
        from sqlalchemy import desc
        result = message_repository._parse_order_by("-sender_id")
        assert str(result) == str(desc(Message.sender_id))

    def test_parse_order_by_invalid_field(self, message_repository):
        """
        Test parsing order_by parameter with invalid field defaults to descending created_at.
        """
        from sqlalchemy import desc
        result = message_repository._parse_order_by("invalid_field")
        assert str(result) == str(desc(Message.created_at))

    def test_parse_order_by_empty_string(self, message_repository):
        """
        Test parsing order_by parameter with empty string defaults to descending created_at.
        """
        from sqlalchemy import desc
        result = message_repository._parse_order_by("")
        assert str(result) == str(desc(Message.created_at))

    def test_get_messages_for_conversation_with_order_by(self, message_repository, mock_db, sample_message):
        """
        Test successful retrieval of messages for conversation with custom ordering.
        """
        mock_query = Mock()
        mock_join = Mock()
        mock_filter = Mock()
        mock_order_by = Mock()
        mock_count = Mock()
        mock_offset = Mock()
        mock_limit = Mock()
        mock_all = Mock()
        
        mock_db.query.return_value = mock_query
        mock_query.join.return_value = mock_join
        mock_join.filter.return_value = mock_filter
        mock_filter.order_by.return_value = mock_order_by
        mock_order_by.count.return_value = 1
        mock_order_by.offset.return_value = mock_offset
        mock_offset.limit.return_value = mock_limit
        mock_limit.all.return_value = [sample_message]
        
        result = message_repository.get_messages_for_conversation(1, 1, 1, 20, "id")
        
        assert result["messages"] == [sample_message]
        assert result["total"] == 1
        assert result["page"] == 1
        assert result["per_page"] == 20
        assert result["total_pages"] == 1
        mock_filter.order_by.assert_called_once()

    def test_get_messages_for_conversation_with_default_order_by(self, message_repository, mock_db, sample_message):
        """
        Test successful retrieval of messages for conversation with default ordering.
        """
        mock_query = Mock()
        mock_join = Mock()
        mock_filter = Mock()
        mock_order_by = Mock()
        mock_count = Mock()
        mock_offset = Mock()
        mock_limit = Mock()
        mock_all = Mock()
        
        mock_db.query.return_value = mock_query
        mock_query.join.return_value = mock_join
        mock_join.filter.return_value = mock_filter
        mock_filter.order_by.return_value = mock_order_by
        mock_order_by.count.return_value = 1
        mock_order_by.offset.return_value = mock_offset
        mock_offset.limit.return_value = mock_limit
        mock_limit.all.return_value = [sample_message]
        
        result = message_repository.get_messages_for_conversation(1, 1, 1, 20)
        
        assert result["messages"] == [sample_message]
        assert result["total"] == 1
        assert result["page"] == 1
        assert result["per_page"] == 20
        assert result["total_pages"] == 1
        mock_filter.order_by.assert_called_once() 