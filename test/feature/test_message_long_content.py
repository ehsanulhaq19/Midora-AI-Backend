"""
Feature Tests for Message Content Splitting

Tests verify end-to-end functionality of long message handling through
the MessageService and API layers.
"""

import pytest
from sqlalchemy.orm import Session
from app.models.message import Message
from app.models.user import User
from app.models.conversation import Conversation
from app.models.conversation_user import ConversationUser
from app.services.message_service import MessageService
from app.repositories.message_repository import MessageRepository
from app.repositories.conversation_repository import ConversationRepository
from app.core.database import Base, engine


class TestMessageLongContentFeature:
    """
    Feature tests for long message handling.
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
            email="feature_test@example.com",
            username="featuretestuser",
            password_hash="hashedpassword",
            is_verified=True
        )
        db_session.add(user)
        db_session.commit()
        return user

    @pytest.fixture
    def test_conversation(self, db_session, test_user):
        """
        Create a test conversation with user as participant.
        """
        conversation = Conversation(
            name="Feature Test Conversation",
            user_id=test_user.id
        )
        db_session.add(conversation)
        db_session.commit()
        
        # Add user to conversation
        conv_user = ConversationUser(
            conversation_id=conversation.id,
            user_id=test_user.id
        )
        db_session.add(conv_user)
        db_session.commit()
        
        return conversation

    def test_create_long_message_through_service(self, db_session, test_user, test_conversation):
        """
        Test creating a long message through MessageService.
        
        Verifies:
        - Message is created successfully
        - Content is properly split
        - API response combines content correctly
        - Response format is valid
        """
        service = MessageService(db_session)
        long_content = "e" * 30000
        
        result = service.create_message(
            content=long_content,
            sender_id=test_user.id,
            conversation_uuid=test_conversation.uuid
        )
        
        assert result["success"] is True
        assert "data" in result
        
        message_data = result["data"]
        assert message_data["content"] == long_content
        assert len(message_data["content"]) == 30000
        assert "id" in message_data
        assert "uuid" in message_data
        assert "sender_id" in message_data

    def test_create_message_exceeding_limit_returns_error(self, db_session, test_user, test_conversation):
        """
        Test that messages exceeding 40,000 characters are rejected.
        
        Verifies:
        - Error response is returned
        - Error type is correct
        - Error message contains helpful information
        """
        service = MessageService(db_session)
        oversized_content = "f" * 40001
        
        result = service.create_message(
            content=oversized_content,
            sender_id=test_user.id,
            conversation_uuid=test_conversation.uuid
        )
        
        assert result["success"] is False
        assert result["error_type"] == "MESSAGE_CONTENT_TOO_LONG"
        assert "40000" in result.get("error_message", "").lower()

    def test_update_long_message_through_service(self, db_session, test_user, test_conversation):
        """
        Test updating a message to long content through MessageService.
        
        Verifies:
        - Update is successful
        - Content is properly split in update
        - API response is correct
        """
        service = MessageService(db_session)
        original_content = "Original message"
        
        # Create initial message
        create_result = service.create_message(
            content=original_content,
            sender_id=test_user.id,
            conversation_uuid=test_conversation.uuid
        )
        
        message_uuid = create_result["data"]["uuid"]
        new_long_content = "g" * 30000
        
        # Update with long content
        update_result = service.update_message(
            message_uuid=message_uuid,
            content=new_long_content,
            user_id=test_user.id
        )
        
        assert update_result["success"] is True
        assert update_result["data"]["content"] == new_long_content
        assert len(update_result["data"]["content"]) == 30000

    def test_retrieve_long_message_through_service(self, db_session, test_user, test_conversation):
        """
        Test retrieving a long message through MessageService.
        
        Verifies:
        - Message is retrieved correctly
        - Content is properly combined
        - All message metadata is present
        """
        repository = MessageRepository(db_session)
        long_content = "h" * 30000
        
        # Create message directly
        message = repository.create_message(
            content=long_content,
            sender_id=test_user.id,
            conversation_id=test_conversation.id
        )
        db_session.commit()
        
        # Retrieve through service
        service = MessageService(db_session)
        result = service.get_message_by_uuid(message.uuid)
        
        assert result["success"] is True
        assert result["data"]["content"] == long_content
        assert result["data"]["uuid"] == message.uuid

    def test_list_messages_with_mixed_content_lengths(self, db_session, test_user, test_conversation):
        """
        Test listing messages with mixed content lengths.
        
        Verifies:
        - Pagination works correctly
        - Both short and long messages are retrieved
        - Content is properly combined for all messages
        """
        repository = MessageRepository(db_session)
        service = MessageService(db_session)
        
        # Create messages of varying lengths
        messages_to_create = [
            "Short message",
            "m" * 5000,
            "n" * 20000,
            "o" * 30000,
            "p" * 35000,
        ]
        
        for content in messages_to_create:
            message = repository.create_message(
                content=content,
                sender_id=test_user.id,
                conversation_id=test_conversation.id
            )
            # Add to message_users for proper access control
            from app.models.message_user import MessageUser
            msg_user = MessageUser(message_id=message.id, user_id=test_user.id)
            db_session.add(msg_user)
        
        db_session.commit()
        
        # Retrieve messages
        result = service.get_messages_for_conversation(
            conversation_uuid=test_conversation.uuid,
            user_id=test_user.id,
            page=1,
            per_page=10
        )
        
        assert result["success"] is True
        assert result["data"]["total"] == len(messages_to_create)
        
        # Verify each message's content
        for i, message_data in enumerate(result["data"]["items"]):
            expected_content = messages_to_create[i]
            assert message_data["content"] == expected_content

    def test_grouped_messages_with_long_content(self, db_session, test_user, test_conversation):
        """
        Test grouped message retrieval with long content.
        
        Verifies:
        - Parent and child messages with long content work
        - Content is properly combined in grouped response
        - Message grouping logic is maintained
        """
        repository = MessageRepository(db_session)
        service = MessageService(db_session)
        
        # Create parent message with long content
        parent_content = "Parent message with long content " * 1000  # ~33,000 chars
        parent_content = parent_content[:30000]
        
        parent_message = repository.create_message(
            content=parent_content,
            sender_id=test_user.id,
            conversation_id=test_conversation.id
        )
        
        # Add to message_users
        from app.models.message_user import MessageUser
        msg_user = MessageUser(message_id=parent_message.id, user_id=test_user.id)
        db_session.add(msg_user)
        db_session.flush()
        
        # Create child message with long content
        child_content = "Child message with long content " * 1000  # ~32,000 chars
        child_content = child_content[:28000]
        
        child_message = repository.create_message(
            content=child_content,
            sender_id=test_user.id,
            conversation_id=test_conversation.id,
            parent_message_id=parent_message.id
        )
        
        msg_user = MessageUser(message_id=child_message.id, user_id=test_user.id)
        db_session.add(msg_user)
        db_session.commit()
        
        # Retrieve grouped messages
        result = service.get_grouped_messages_for_conversation(
            conversation_uuid=test_conversation.uuid,
            user_id=test_user.id,
            page=1,
            per_page=20
        )
        
        assert result["success"] is True
        assert "items" in result["data"]
        
        # Verify content in grouped response
        for group in result["data"]["items"]:
            for message in group["messages"]:
                # Either parent or child content
                assert message["content"] in [parent_content, child_content]

    def test_empty_message_still_rejected(self, db_session, test_user, test_conversation):
        """
        Test that empty messages are still rejected after implementing long content.
        
        Verifies:
        - Empty message validation still works
        - Whitespace-only messages are rejected
        """
        service = MessageService(db_session)
        
        # Test completely empty
        result = service.create_message(
            content="",
            sender_id=test_user.id,
            conversation_uuid=test_conversation.uuid
        )
        
        assert result["success"] is False
        assert result["error_type"] == "EMPTY_MESSAGE_CONTENT"
        
        # Test whitespace only
        result = service.create_message(
            content="   \n\t  ",
            sender_id=test_user.id,
            conversation_uuid=test_conversation.uuid
        )
        
        assert result["success"] is False
        assert result["error_type"] == "EMPTY_MESSAGE_CONTENT"

    def test_content_at_exact_boundaries(self, db_session, test_user, test_conversation):
        """
        Test message creation at exact character boundaries.
        
        Verifies:
        - 20,000 character message works correctly
        - 40,000 character message works correctly
        - 40,001 character message is rejected
        """
        service = MessageService(db_session)
        
        # Test at 20,000
        result = service.create_message(
            content="q" * 20000,
            sender_id=test_user.id,
            conversation_uuid=test_conversation.uuid
        )
        assert result["success"] is True
        
        # Test at 40,000
        result = service.create_message(
            content="r" * 40000,
            sender_id=test_user.id,
            conversation_uuid=test_conversation.uuid
        )
        assert result["success"] is True
        
        # Test at 40,001
        result = service.create_message(
            content="s" * 40001,
            sender_id=test_user.id,
            conversation_uuid=test_conversation.uuid
        )
        assert result["success"] is False
        assert result["error_type"] == "MESSAGE_CONTENT_TOO_LONG"

    def test_special_characters_in_long_message(self, db_session, test_user, test_conversation):
        """
        Test that special characters are preserved in long messages.
        
        Verifies:
        - Unicode characters work correctly
        - Special symbols are preserved
        - Content integrity is maintained
        """
        service = MessageService(db_session)
        
        # Content with special characters
        special_content = (
            "Hello 世界 🌍 " +  # Unicode
            "café résumé naïve " +  # Accented characters
            "!@#$%^&*()_+-=[]{}|;':\",./<>? " +  # Special symbols
            "Line1\nLine2\nLine3 " +  # Newlines
            "\t Indented \t"  # Tabs
        ) * 500  # Repeat to get ~32,000 chars
        
        special_content = special_content[:30000]
        
        result = service.create_message(
            content=special_content,
            sender_id=test_user.id,
            conversation_uuid=test_conversation.uuid
        )
        
        assert result["success"] is True
        assert result["data"]["content"] == special_content






