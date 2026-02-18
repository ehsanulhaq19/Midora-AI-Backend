"""
Unit tests for AI Status Message Service
"""

import pytest
from app.services.ai_status_message_service import AIStatusMessageService


class TestAIStatusMessageService:
    """
    Test cases for AIStatusMessageService.
    """

    def test_get_random_message_analyzing(self):
        """
        Test getting random analyzing message.
        """
        message = AIStatusMessageService.get_random_message("analyzing")
        assert message is not None
        assert isinstance(message, str)
        assert len(message) > 0

    def test_get_random_message_model_selection(self):
        """
        Test getting random model selection message.
        """
        message = AIStatusMessageService.get_random_message("model_selection")
        assert message is not None
        assert isinstance(message, str)

    def test_get_random_message_generating(self):
        """
        Test getting random generating message.
        """
        message = AIStatusMessageService.get_random_message("generating")
        assert message is not None
        assert isinstance(message, str)

    def test_get_random_message_progress(self):
        """
        Test getting random progress message.
        """
        message = AIStatusMessageService.get_random_message("progress")
        assert message is not None
        assert isinstance(message, str)

    def test_get_random_message_invalid_category(self):
        """
        Test getting message from invalid category returns None.
        """
        message = AIStatusMessageService.get_random_message("invalid_category")
        assert message is None

    def test_get_analyzing_message(self):
        """
        Test get_analyzing_message method.
        """
        message = AIStatusMessageService.get_analyzing_message()
        assert message is not None
        assert isinstance(message, str)

    def test_get_model_selection_message(self):
        """
        Test get_model_selection_message method.
        """
        message = AIStatusMessageService.get_model_selection_message()
        assert message is not None
        assert isinstance(message, str)

    def test_get_generating_message(self):
        """
        Test get_generating_message method.
        """
        message = AIStatusMessageService.get_generating_message()
        assert message is not None
        assert isinstance(message, str)

    def test_get_progress_message(self):
        """
        Test get_progress_message method.
        """
        message = AIStatusMessageService.get_progress_message()
        assert message is not None
        assert isinstance(message, str)

    def test_create_stream_message(self):
        """
        Test create_stream_message method.
        """
        message = AIStatusMessageService.create_stream_message(
            "test_message",
            "uuid-123"
        )
        assert message["type"] == "meta_data"
        assert message["message_type"] == "test_message"
        assert message["conversation_uuid"] == "uuid-123"

    def test_create_stream_message_with_additional_data(self):
        """
        Test create_stream_message with additional data.
        """
        additional_data = {"key": "value", "number": 42}
        message = AIStatusMessageService.create_stream_message(
            "test_message",
            "uuid-123",
            additional_data
        )
        assert message["type"] == "meta_data"
        assert message["message_type"] == "test_message"
        assert message["conversation_uuid"] == "uuid-123"
        assert message["key"] == "value"
        assert message["number"] == 42

    def test_create_analyzing_stream_message(self):
        """
        Test create_analyzing_stream_message method.
        """
        message = AIStatusMessageService.create_analyzing_stream_message("uuid-123")
        assert message["type"] == "meta_data"
        assert isinstance(message["message_type"], str)
        assert message["conversation_uuid"] == "uuid-123"

    def test_create_model_selection_stream_message(self):
        """
        Test create_model_selection_stream_message method.
        """
        message = AIStatusMessageService.create_model_selection_stream_message("uuid-123")
        assert message["type"] == "meta_data"
        assert isinstance(message["message_type"], str)
        assert message["conversation_uuid"] == "uuid-123"

    def test_create_generating_stream_message(self):
        """
        Test create_generating_stream_message method.
        """
        message = AIStatusMessageService.create_generating_stream_message("uuid-123")
        assert message["type"] == "meta_data"
        assert isinstance(message["message_type"], str)
        assert message["conversation_uuid"] == "uuid-123"

    def test_create_progress_stream_message(self):
        """
        Test create_progress_stream_message method.
        """
        message = AIStatusMessageService.create_progress_stream_message("uuid-123")
        assert message["type"] == "meta_data"
        assert isinstance(message["message_type"], str)
        assert message["conversation_uuid"] == "uuid-123"

    def test_message_randomness(self):
        """
        Test that messages are actually random (get different messages sometimes).
        """
        messages = set()
        for _ in range(20):
            message = AIStatusMessageService.get_analyzing_message()
            messages.add(message)
        
        assert len(messages) > 1, "Messages should be random"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

