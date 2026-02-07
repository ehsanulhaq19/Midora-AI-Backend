"""
Unit Tests for Message Content Splitting Feature

Tests verify that messages exceeding 20,000 characters are properly
split across content and content_2 fields, and that the content is
correctly combined in API responses.
"""

import pytest
from sqlalchemy.orm import Session
from app.models.message import Message
from app.models.user import User
from app.models.conversation import Conversation
from app.repositories.message_repository import MessageRepository
from app.services.message_service import MessageService
from app.core.database import Base, engine


class TestMessageContentSplitting:
    """
    Test suite for message content splitting functionality.
    """

    @pytest.fixture
    def db_session(self):
        """
        Create a test database session.
        """
        Base.metadata.create_all(bind=engine)
        from sqlalchemy.orm import sessionmaker
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        db = SessionLocal()
        yield db
        db.close()

    @pytest.fixture
    def test_user(self, db_session):
        """
        Create a test user.
        """
        user = User(
            email="test@example.com",
            username="testuser",
            password_hash="hashedpassword",
            is_verified=True
        )
        db_session.add(user)
        db_session.commit()
        return user

    @pytest.fixture
    def test_conversation(self, db_session, test_user):
        """
        Create a test conversation.
        """
        conversation = Conversation(
            name="Test Conversation",
            user_id=test_user.id
        )
        db_session.add(conversation)
        db_session.commit()
        return conversation

    def test_create_message_under_20000_chars(self, db_session, test_user, test_conversation):
        """
        Test creating a message with content under 20,000 characters.
        
        Expected behavior:
        - content field stores full message
        - content_2 field is None
        """
        repository = MessageRepository(db_session)
        content = "This is a short message" * 100  # ~2,300 chars
        
        message = repository.create_message(
            content=content,
            sender_id=test_user.id,
            conversation_id=test_conversation.id
        )
        
        assert message.content == content
        assert message.content_2 is None
        assert len(message.content) < 20000

    def test_create_message_exactly_20000_chars(self, db_session, test_user, test_conversation):
        """
        Test creating a message with exactly 20,000 characters.
        
        Expected behavior:
        - content field stores all 20,000 characters
        - content_2 field is None
        """
        repository = MessageRepository(db_session)
        content = "x" * 20000
        
        message = repository.create_message(
            content=content,
            sender_id=test_user.id,
            conversation_id=test_conversation.id
        )
        
        assert message.content == content
        assert message.content_2 is None
        assert len(message.content) == 20000

    def test_create_message_between_20000_and_40000_chars(self, db_session, test_user, test_conversation):
        """
        Test creating a message with content between 20,000 and 40,000 characters.
        
        Expected behavior:
        - First 20,000 chars stored in content field
        - Remaining chars stored in content_2 field
        """
        repository = MessageRepository(db_session)
        content = "x" * 30000
        
        message = repository.create_message(
            content=content,
            sender_id=test_user.id,
            conversation_id=test_conversation.id
        )
        
        assert len(message.content) == 20000
        assert len(message.content_2) == 10000
        assert message.content == "x" * 20000
        assert message.content_2 == "x" * 10000

    def test_create_message_at_40000_chars_limit(self, db_session, test_user, test_conversation):
        """
        Test creating a message with exactly 40,000 characters.
        
        Expected behavior:
        - First 20,000 chars in content field
        - Remaining 20,000 chars in content_2 field
        """
        repository = MessageRepository(db_session)
        content = "y" * 40000
        
        message = repository.create_message(
            content=content,
            sender_id=test_user.id,
            conversation_id=test_conversation.id
        )
        
        assert len(message.content) == 20000
        assert len(message.content_2) == 20000
        assert message.content + message.content_2 == content

    def test_update_message_from_short_to_long(self, db_session, test_user, test_conversation):
        """
        Test updating a short message to long content.
        
        Expected behavior:
        - Message initially has short content in content field
        - After update, content is split across both fields
        """
        repository = MessageRepository(db_session)
        
        # Create short message
        short_content = "Short message"
        message = repository.create_message(
            content=short_content,
            sender_id=test_user.id,
            conversation_id=test_conversation.id
        )
        
        assert message.content_2 is None
        
        # Update to long content
        long_content = "z" * 30000
        updated_message = repository.update_message_content(message.id, long_content)
        
        assert updated_message is not None
        assert len(updated_message.content) == 20000
        assert len(updated_message.content_2) == 10000

    def test_update_message_from_long_to_short(self, db_session, test_user, test_conversation):
        """
        Test updating a long message to short content.
        
        Expected behavior:
        - Message initially has split content
        - After update to short content, content_2 is cleared
        """
        repository = MessageRepository(db_session)
        
        # Create long message
        long_content = "a" * 30000
        message = repository.create_message(
            content=long_content,
            sender_id=test_user.id,
            conversation_id=test_conversation.id
        )
        
        assert message.content_2 is not None
        
        # Update to short content
        short_content = "Updated short message"
        updated_message = repository.update_message_content(message.id, short_content)
        
        assert updated_message is not None
        assert updated_message.content == short_content
        assert updated_message.content_2 is None

    def test_message_to_dict_combines_content_fields(self, db_session, test_user, test_conversation):
        """
        Test that to_dict() method combines content and content_2 fields.
        
        Expected behavior:
        - API response contains single combined content field
        - No content_2 field in response
        """
        repository = MessageRepository(db_session)
        original_content = "b" * 30000
        
        message = repository.create_message(
            content=original_content,
            sender_id=test_user.id,
            conversation_id=test_conversation.id
        )
        
        # Reload to get relationships
        message = repository.get_message_by_id(message.id)
        
        message_dict = message.to_dict()
        
        assert "content" in message_dict
        assert "content_2" not in message_dict
        assert message_dict["content"] == original_content
        assert len(message_dict["content"]) == 30000

    def test_message_to_dict_with_short_content(self, db_session, test_user, test_conversation):
        """
        Test that to_dict() returns correct content for short messages.
        
        Expected behavior:
        - Short messages return content as-is
        - content_2 field not included in response
        """
        repository = MessageRepository(db_session)
        short_content = "Short test message"
        
        message = repository.create_message(
            content=short_content,
            sender_id=test_user.id,
            conversation_id=test_conversation.id
        )
        
        message = repository.get_message_by_id(message.id)
        message_dict = message.to_dict()
        
        assert message_dict["content"] == short_content
        assert "content_2" not in message_dict

    def test_content_splitting_with_whitespace(self, db_session, test_user, test_conversation):
        """
        Test that content is stripped before splitting.
        
        Expected behavior:
        - Leading/trailing whitespace is removed
        - Content is split based on actual length after stripping
        """
        repository = MessageRepository(db_session)
        content_with_whitespace = "   " + ("c" * 30000) + "   "
        
        message = repository.create_message(
            content=content_with_whitespace,
            sender_id=test_user.id,
            conversation_id=test_conversation.id
        )
        
        combined = message.content + (message.content_2 or "")
        assert combined == "c" * 30000
        assert combined == content_with_whitespace.strip()

    def test_message_uuid_consistency(self, db_session, test_user, test_conversation):
        """
        Test that message UUID remains consistent regardless of content size.
        
        Expected behavior:
        - UUID is generated and remains same for single message
        - UUID format is consistent
        """
        repository = MessageRepository(db_session)
        
        short_message = repository.create_message(
            content="Short",
            sender_id=test_user.id,
            conversation_id=test_conversation.id
        )
        
        long_message = repository.create_message(
            content="d" * 30000,
            sender_id=test_user.id,
            conversation_id=test_conversation.id
        )
        
        assert short_message.uuid is not None
        assert long_message.uuid is not None
        assert short_message.uuid != long_message.uuid
        assert len(short_message.uuid) == 36  # UUID string format
        assert len(long_message.uuid) == 36

    def test_content_preservation_in_split(self, db_session, test_user, test_conversation):
        """
        Test that no content is lost during splitting and combining.
        
        Expected behavior:
        - Original content equals content + content_2 for split messages
        - All characters preserved exactly
        """
        repository = MessageRepository(db_session)
        original_content = "The quick brown fox jumps over the lazy dog. " * 1000  # ~44,000 chars
        # Trim to 40,000 to respect limit
        original_content = original_content[:40000]
        
        message = repository.create_message(
            content=original_content,
            sender_id=test_user.id,
            conversation_id=test_conversation.id
        )
        
        combined_content = message.content + (message.content_2 or "")
        
        assert combined_content == original_content
        assert len(combined_content) == 40000






