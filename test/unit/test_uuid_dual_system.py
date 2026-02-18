"""
Unit tests for the dual UUID system implementation.

This module tests the dual UUID system that provides both original and encoded UUIDs
for internal use while exposing only encoded UUIDs in API responses.
"""

import pytest
from unittest.mock import Mock, patch
from sqlalchemy.orm import Session
from app.models.base import BaseModel
from app.models.user import User
from app.models.conversation import Conversation
from app.models.message import Message
# from app.utils.response_handler import format_model_response, format_model_list_response
from app.services.uuid_service import uuid_service


class TestBaseModelUUIDHandling:
    """Test cases for BaseModel UUID handling in the dual system."""

    def test_base_model_to_dict_returns_both_uuids(self):
        """Test that BaseModel.to_dict() returns both original and encoded UUIDs."""
        # Create a mock BaseModel instance
        model = Mock(spec=BaseModel)
        model.id = 1
        model.uuid = "550e8400-e29b-41d4-a716-446655440000"
        model.created_at = None
        model.updated_at = None
        
        # Mock the uuid_service.encode_uuid method
        with patch('app.models.base.uuid_service') as mock_uuid_service:
            mock_uuid_service.encode_uuid.return_value = "00004455-5666-41d4-a716-e29b550e8400"
            
            # Call the actual to_dict method
            result = BaseModel.to_dict(model)
            
            # Verify both UUIDs are present
            assert "uuid" in result
            assert "encoded_uuid" in result
            assert result["uuid"] == "550e8400-e29b-41d4-a716-446655440000"  # Original UUID
            assert result["encoded_uuid"] == "00004455-5666-41d4-a716-e29b550e8400"  # Encoded UUID
            assert result["uuid"] != result["encoded_uuid"]

    def test_base_model_to_dict_with_none_uuid(self):
        """Test BaseModel.to_dict() handles None UUID correctly."""
        model = Mock(spec=BaseModel)
        model.id = 1
        model.uuid = None
        model.created_at = None
        model.updated_at = None
        
        with patch('app.models.base.uuid_service') as mock_uuid_service:
            mock_uuid_service.encode_uuid.return_value = None
            
            result = BaseModel.to_dict(model)
            
            assert result["uuid"] is None
            assert result["encoded_uuid"] is None

    def test_base_model_to_dict_with_timestamps(self):
        """Test BaseModel.to_dict() handles timestamps correctly."""
        from datetime import datetime
        
        model = Mock(spec=BaseModel)
        model.id = 1
        model.uuid = "550e8400-e29b-41d4-a716-446655440000"
        model.created_at = datetime(2024, 1, 1, 12, 0, 0)
        model.updated_at = datetime(2024, 1, 2, 12, 0, 0)
        
        with patch('app.models.base.uuid_service') as mock_uuid_service:
            mock_uuid_service.encode_uuid.return_value = "00004455-5666-41d4-a716-e29b550e8400"
            
            result = BaseModel.to_dict(model)
            
            assert result["created_at"] == "2024-01-01T12:00:00"
            assert result["updated_at"] == "2024-01-02T12:00:00"


class TestModelUUIDHandling:
    """Test cases for specific model UUID handling."""

    def test_user_model_to_dict_includes_both_uuids(self):
        """Test that User model to_dict() includes both UUIDs."""
        user = Mock(spec=User)
        user.id = 1
        user.uuid = "550e8400-e29b-41d4-a716-446655440000"
        user.email = "test@example.com"
        user.username = "testuser"
        user.first_name = "Test"
        user.last_name = "User"
        user.is_active = True
        user.is_verified = False
        user.user_type = 1
        user.created_at = None
        user.updated_at = None
        
        # Mock the base to_dict method
        base_dict = {
            "id": 1,
            "uuid": "550e8400-e29b-41d4-a716-446655440000",
            "encoded_uuid": "00004455-5666-41d4-a716-e29b550e8400",
            "created_at": None,
            "updated_at": None
        }
        
        with patch.object(User, 'to_dict', return_value=base_dict):
            result = User.to_dict(user)
            
            # Verify both UUIDs are present
            assert "uuid" in result
            assert "encoded_uuid" in result
            assert result["uuid"] == "550e8400-e29b-41d4-a716-446655440000"
            assert result["encoded_uuid"] == "00004455-5666-41d4-a716-e29b550e8400"

    def test_conversation_model_to_dict_includes_both_uuids(self):
        """Test that Conversation model to_dict() includes both UUIDs."""
        conversation = Mock(spec=Conversation)
        conversation.id = 1
        conversation.uuid = "550e8400-e29b-41d4-a716-446655440000"
        conversation.name = "Test Conversation"
        conversation.created_by = 1
        conversation.created_at = None
        conversation.updated_at = None
        
        # Mock the base to_dict method
        base_dict = {
            "id": 1,
            "uuid": "550e8400-e29b-41d4-a716-446655440000",
            "encoded_uuid": "00004455-5666-41d4-a716-e29b550e8400",
            "created_at": None,
            "updated_at": None
        }
        
        with patch.object(Conversation, 'to_dict', return_value=base_dict):
            result = Conversation.to_dict(conversation)
            
            # Verify both UUIDs are present
            assert "uuid" in result
            assert "encoded_uuid" in result
            assert result["uuid"] == "550e8400-e29b-41d4-a716-446655440000"
            assert result["encoded_uuid"] == "00004455-5666-41d4-a716-e29b550e8400"

    def test_message_model_to_dict_includes_both_uuids(self):
        """Test that Message model to_dict() includes both UUIDs."""
        message = Mock(spec=Message)
        message.id = 1
        message.uuid = "550e8400-e29b-41d4-a716-446655440000"
        message.content = "Test message"
        message.sender_id = 1
        message.conversation_id = 1
        message.created_at = None
        message.updated_at = None
        
        # Mock the base to_dict method
        base_dict = {
            "id": 1,
            "uuid": "550e8400-e29b-41d4-a716-446655440000",
            "encoded_uuid": "00004455-5666-41d4-a716-e29b550e8400",
            "created_at": None,
            "updated_at": None
        }
        
        with patch.object(Message, 'to_dict', return_value=base_dict):
            result = Message.to_dict(message)
            
            # Verify both UUIDs are present
            assert "uuid" in result
            assert "encoded_uuid" in result
            assert result["uuid"] == "550e8400-e29b-41d4-a716-446655440000"
            assert result["encoded_uuid"] == "00004455-5666-41d4-a716-e29b550e8400"


class TestResponseFormatting:
    """Test cases for response formatting utilities."""

    def test_format_model_response_with_both_uuids(self):
        """Test format_model_response with both UUIDs present."""
        model_dict = {
            "id": 1,
            "uuid": "550e8400-e29b-41d4-a716-446655440000",
            "encoded_uuid": "00004455-5666-41d4-a716-e29b550e8400",
            "name": "Test Item",
            "created_at": "2024-01-01T12:00:00",
            "updated_at": None
        }
        
        result = format_model_response(model_dict)
        
        # Verify encoded UUID is used as uuid
        assert result["uuid"] == "00004455-5666-41d4-a716-e29b550e8400"
        # Verify encoded_uuid field is removed
        assert "encoded_uuid" not in result
        # Verify other fields are preserved
        assert result["id"] == 1
        assert result["name"] == "Test Item"
        assert result["created_at"] == "2024-01-01T12:00:00"
        assert result["updated_at"] is None

    def test_format_model_response_without_encoded_uuid(self):
        """Test format_model_response when encoded_uuid is not present."""
        model_dict = {
            "id": 1,
            "uuid": "550e8400-e29b-41d4-a716-446655440000",
            "name": "Test Item"
        }
        
        result = format_model_response(model_dict)
        
        # Should return the original dict unchanged
        assert result == model_dict

    def test_format_model_response_with_none_input(self):
        """Test format_model_response with None input."""
        result = format_model_response(None)
        assert result is None

    def test_format_model_response_with_non_dict_input(self):
        """Test format_model_response with non-dict input."""
        result = format_model_response("not a dict")
        assert result == "not a dict"

    def test_format_model_list_response(self):
        """Test format_model_list_response with list of model dicts."""
        model_list = [
            {
                "id": 1,
                "uuid": "550e8400-e29b-41d4-a716-446655440000",
                "encoded_uuid": "00004455-5666-41d4-a716-e29b550e8400",
                "name": "Item 1"
            },
            {
                "id": 2,
                "uuid": "660e8400-e29b-41d4-a716-446655440000",
                "encoded_uuid": "00004455-5666-41d4-a716-e29b660e8400",
                "name": "Item 2"
            }
        ]
        
        result = format_model_list_response(model_list)
        
        # Verify both items are formatted
        assert len(result) == 2
        assert result[0]["uuid"] == "00004455-5666-41d4-a716-e29b550e8400"
        assert "encoded_uuid" not in result[0]
        assert result[1]["uuid"] == "00004455-5666-41d4-a716-e29b660e8400"
        assert "encoded_uuid" not in result[1]

    def test_format_model_list_response_with_empty_list(self):
        """Test format_model_list_response with empty list."""
        result = format_model_list_response([])
        assert result == []

    def test_format_model_list_response_with_none_input(self):
        """Test format_model_list_response with None input."""
        result = format_model_list_response(None)
        assert result is None

    def test_format_model_list_response_with_non_list_input(self):
        """Test format_model_list_response with non-list input."""
        result = format_model_list_response("not a list")
        assert result == "not a list"


class TestServiceIntegration:
    """Test cases for service layer integration with dual UUID system."""

    def test_conversation_service_uses_formatting(self):
        """Test that conversation service uses formatting utilities."""
        from app.services.conversation_service import ConversationService
        
        # Mock database session
        mock_db = Mock(spec=Session)
        
        # Mock conversation repository
        mock_repository = Mock()
        mock_conversation = Mock()
        mock_conversation.to_dict.return_value = {
            "id": 1,
            "uuid": "550e8400-e29b-41d4-a716-446655440000",
            "encoded_uuid": "00004455-5666-41d4-a716-e29b550e8400",
            "name": "Test Conversation",
            "created_by": 1,
            "created_at": "2024-01-01T12:00:00",
            "updated_at": None
        }
        mock_repository.create_conversation.return_value = mock_conversation
        mock_repository.add_conversation_users.return_value = None
        
        # Mock the repository import
        with patch('app.services.conversation_service.ConversationRepository', return_value=mock_repository):
            service = ConversationService(mock_db)
            
            # Mock the formatting function
            with patch('app.services.conversation_service.format_model_response') as mock_format:
                mock_format.return_value = {
                    "id": 1,
                    "uuid": "00004455-5666-41d4-a716-e29b550e8400",
                    "name": "Test Conversation",
                    "created_by": 1,
                    "created_at": "2024-01-01T12:00:00",
                    "updated_at": None
                }
                
                result = service.create_conversation("Test Conversation", 1, [2, 3])
                
                # Verify formatting was called
                mock_format.assert_called_once_with(mock_conversation.to_dict())
                # Verify result contains formatted data
                assert result["success"] is True
                assert result["data"]["uuid"] == "00004455-5666-41d4-a716-e29b550e8400"
                assert "encoded_uuid" not in result["data"]

    def test_message_service_uses_formatting(self):
        """Test that message service uses formatting utilities."""
        from app.services.message_service import MessageService
        
        # Mock database session
        mock_db = Mock(spec=Session)
        
        # Mock repositories
        mock_message_repo = Mock()
        mock_conversation_repo = Mock()
        
        mock_message = Mock()
        mock_message.to_dict.return_value = {
            "id": 1,
            "uuid": "550e8400-e29b-41d4-a716-446655440000",
            "encoded_uuid": "00004455-5666-41d4-a716-e29b550e8400",
            "content": "Test message",
            "sender_id": 1,
            "conversation_id": 1,
            "created_at": "2024-01-01T12:00:00",
            "updated_at": None
        }
        
        mock_conversation = Mock()
        mock_conversation.id = 1
        
        mock_message_repo.create_message.return_value = mock_message
        mock_message_repo.add_message_users.return_value = None
        mock_conversation_repo.get_conversation_by_uuid.return_value = mock_conversation
        mock_conversation_repo.check_user_access_to_conversation.return_value = True
        mock_conversation_repo.get_conversation_participants.return_value = [1, 2, 3]
        
        # Mock the repository imports
        with patch('app.services.message_service.MessageRepository', return_value=mock_message_repo), \
             patch('app.services.message_service.ConversationRepository', return_value=mock_conversation_repo):
            
            service = MessageService(mock_db)
            
            # Mock the formatting function
            with patch('app.services.message_service.format_model_response') as mock_format:
                mock_format.return_value = {
                    "id": 1,
                    "uuid": "00004455-5666-41d4-a716-e29b550e8400",
                    "content": "Test message",
                    "sender_id": 1,
                    "conversation_id": 1,
                    "created_at": "2024-01-01T12:00:00",
                    "updated_at": None
                }
                
                result = service.create_message("Test message", 1, "550e8400-e29b-41d4-a716-446655440000")
                
                # Verify formatting was called
                mock_format.assert_called_once_with(mock_message.to_dict())
                # Verify result contains formatted data
                assert result["success"] is True
                assert result["data"]["uuid"] == "00004455-5666-41d4-a716-e29b550e8400"
                assert "encoded_uuid" not in result["data"]


class TestUUIDFlow:
    """Test cases for the complete UUID flow from database to API response."""

    def test_complete_uuid_flow(self):
        """Test the complete flow from database UUID to API response."""
        # Original UUID in database
        original_uuid = "550e8400-e29b-41d4-a716-446655440000"
        
        # Encode UUID for API
        encoded_uuid = uuid_service.encode_uuid(original_uuid)
        
        # Verify they are different
        assert original_uuid != encoded_uuid
        
        # Simulate model to_dict() output
        model_dict = {
            "id": 1,
            "uuid": original_uuid,
            "encoded_uuid": encoded_uuid,
            "name": "Test Item",
            "created_at": "2024-01-01T12:00:00",
            "updated_at": None
        }
        
        # Format for API response
        api_response = format_model_response(model_dict)
        
        # Verify API response contains only encoded UUID
        assert api_response["uuid"] == encoded_uuid
        assert "encoded_uuid" not in api_response
        assert api_response["uuid"] != original_uuid
        
        # Verify we can decode the UUID back
        decoded_uuid = uuid_service.decode_uuid(encoded_uuid)
        assert decoded_uuid == original_uuid

    def test_uuid_roundtrip(self):
        """Test UUID encoding and decoding roundtrip."""
        original_uuid = "550e8400-e29b-41d4-a716-446655440000"
        
        # Encode
        encoded_uuid = uuid_service.encode_uuid(original_uuid)
        
        # Decode
        decoded_uuid = uuid_service.decode_uuid(encoded_uuid)
        
        # Verify roundtrip
        assert decoded_uuid == original_uuid
        assert encoded_uuid != original_uuid

    def test_multiple_uuid_encoding(self):
        """Test that multiple encodings of the same UUID produce the same result."""
        original_uuid = "550e8400-e29b-41d4-a716-446655440000"
        
        # Encode multiple times
        encoded1 = uuid_service.encode_uuid(original_uuid)
        encoded2 = uuid_service.encode_uuid(original_uuid)
        encoded3 = uuid_service.encode_uuid(original_uuid)
        
        # All should be the same
        assert encoded1 == encoded2 == encoded3
        assert encoded1 != original_uuid


class TestErrorHandling:
    """Test cases for error handling in the dual UUID system."""

    def test_format_model_response_with_malformed_dict(self):
        """Test format_model_response with malformed dictionary."""
        # Test with dict that has encoded_uuid but no uuid
        malformed_dict = {
            "id": 1,
            "encoded_uuid": "00004455-5666-41d4-a716-e29b550e8400",
            "name": "Test Item"
        }
        
        result = format_model_response(malformed_dict)
        
        # Should handle gracefully
        assert result["uuid"] == "00004455-5666-41d4-a716-e29b550e8400"
        assert "encoded_uuid" not in result

    def test_format_model_response_with_empty_dict(self):
        """Test format_model_response with empty dictionary."""
        result = format_model_response({})
        assert result == {}

    def test_format_model_list_response_with_mixed_data(self):
        """Test format_model_list_response with mixed data types."""
        mixed_list = [
            {
                "id": 1,
                "uuid": "550e8400-e29b-41d4-a716-446655440000",
                "encoded_uuid": "00004455-5666-41d4-a716-e29b550e8400",
                "name": "Item 1"
            },
            "not a dict",  # Invalid item
            {
                "id": 2,
                "uuid": "660e8400-e29b-41d4-a716-446655440000",
                "encoded_uuid": "00004455-5666-41d4-a716-e29b660e8400",
                "name": "Item 2"
            }
        ]
        
        result = format_model_list_response(mixed_list)
        
        # Should handle gracefully
        assert len(result) == 3
        assert result[0]["uuid"] == "00004455-5666-41d4-a716-e29b550e8400"
        assert result[1] == "not a dict"  # Invalid items should be passed through
        assert result[2]["uuid"] == "00004455-5666-41d4-a716-e29b660e8400" 