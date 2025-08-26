"""
Unit tests for schema-based UUID encoding.

This module tests the new schema-based approach for UUID encoding
that replaces the formatting functions.
"""

import pytest
from app.schemas.base import BaseResponseSchema, BaseModelResponse
from app.schemas.user import UserResponse
from app.schemas.conversation import ConversationResponse
from app.schemas.message import MessageResponse
from app.services.uuid_service import uuid_service


class TestBaseResponseSchema:
    """Test cases for BaseResponseSchema UUID encoding."""

    def test_base_response_schema_with_both_uuids(self):
        """Test BaseResponseSchema with both uuid and encoded_uuid fields."""
        # Test data with both UUIDs
        test_data = {
            "id": 1,
            "uuid": "550e8400-e29b-41d4-a716-446655440000",
            "encoded_uuid": "00004455-5666-41d4-a716-e29b550e8400",
            "name": "Test Item"
        }
        
        # Create schema instance
        schema = BaseResponseSchema(**test_data)
        
        # Verify encoded UUID is used
        assert schema.uuid == "00004455-5666-41d4-a716-e29b550e8400"
        # Verify encoded_uuid field is not accessible
        assert not hasattr(schema, 'encoded_uuid')

    def test_base_response_schema_with_only_uuid(self):
        """Test BaseResponseSchema with only uuid field."""
        # Test data with only original UUID
        test_data = {
            "id": 1,
            "uuid": "550e8400-e29b-41d4-a716-446655440000",
            "name": "Test Item"
        }
        
        # Create schema instance
        schema = BaseResponseSchema(**test_data)
        
        # Verify UUID is encoded
        assert schema.uuid != "550e8400-e29b-41d4-a716-446655440000"
        assert schema.uuid == uuid_service.encode_uuid("550e8400-e29b-41d4-a716-446655440000")

    def test_base_response_schema_with_none_uuid(self):
        """Test BaseResponseSchema with None UUID."""
        test_data = {
            "id": 1,
            "uuid": None,
            "name": "Test Item"
        }
        
        schema = BaseResponseSchema(**test_data)
        assert schema.uuid is None

    def test_base_model_response(self):
        """Test BaseModelResponse with common fields."""
        test_data = {
            "id": 1,
            "uuid": "550e8400-e29b-41d4-a716-446655440000",
            "encoded_uuid": "00004455-5666-41d4-a716-e29b550e8400",
            "created_at": "2024-01-01T12:00:00",
            "updated_at": None
        }
        
        schema = BaseModelResponse(**test_data)
        
        assert schema.id == 1
        assert schema.uuid == "00004455-5666-41d4-a716-e29b550e8400"
        assert schema.created_at == "2024-01-01T12:00:00"
        assert schema.updated_at is None


class TestUserResponseSchema:
    """Test cases for UserResponse schema."""

    def test_user_response_with_both_uuids(self):
        """Test UserResponse with both uuid and encoded_uuid fields."""
        test_data = {
            "id": 1,
            "uuid": "550e8400-e29b-41d4-a716-446655440000",
            "encoded_uuid": "00004455-5666-41d4-a716-e29b550e8400",
            "email": "test@example.com",
            "first_name": "John",
            "last_name": "Doe",
            "username": "johndoe",
            "is_active": True,
            "is_verified": False,
            "created_at": "2024-01-01T12:00:00",
            "updated_at": None
        }
        
        schema = UserResponse(**test_data)
        
        assert schema.uuid == "00004455-5666-41d4-a716-e29b550e8400"
        assert schema.email == "test@example.com"
        assert schema.first_name == "John"
        assert schema.last_name == "Doe"
        assert schema.username == "johndoe"
        assert schema.is_active is True
        assert schema.is_verified is False
        assert not hasattr(schema, 'encoded_uuid')

    def test_user_response_with_only_uuid(self):
        """Test UserResponse with only uuid field."""
        test_data = {
            "id": 1,
            "uuid": "550e8400-e29b-41d4-a716-446655440000",
            "email": "test@example.com",
            "first_name": "John",
            "last_name": "Doe",
            "username": "johndoe",
            "is_active": True,
            "is_verified": False
        }
        
        schema = UserResponse(**test_data)
        
        # Verify UUID is encoded
        assert schema.uuid != "550e8400-e29b-41d4-a716-446655440000"
        assert schema.uuid == uuid_service.encode_uuid("550e8400-e29b-41d4-a716-446655440000")


class TestConversationResponseSchema:
    """Test cases for ConversationResponse schema."""

    def test_conversation_response_with_both_uuids(self):
        """Test ConversationResponse with both uuid and encoded_uuid fields."""
        test_data = {
            "id": 1,
            "uuid": "550e8400-e29b-41d4-a716-446655440000",
            "encoded_uuid": "00004455-5666-41d4-a716-e29b550e8400",
            "name": "Test Conversation",
            "created_at": "2024-01-01T12:00:00",
            "updated_at": None
        }
        
        schema = ConversationResponse(**test_data)
        
        assert schema.uuid == "00004455-5666-41d4-a716-e29b550e8400"
        assert schema.name == "Test Conversation"
        assert schema.created_at == "2024-01-01T12:00:00"
        assert schema.updated_at is None
        assert not hasattr(schema, 'encoded_uuid')

    def test_conversation_response_with_only_uuid(self):
        """Test ConversationResponse with only uuid field."""
        test_data = {
            "id": 1,
            "uuid": "550e8400-e29b-41d4-a716-446655440000",
            "name": "Test Conversation"
        }
        
        schema = ConversationResponse(**test_data)
        
        # Verify UUID is encoded
        assert schema.uuid != "550e8400-e29b-41d4-a716-446655440000"
        assert schema.uuid == uuid_service.encode_uuid("550e8400-e29b-41d4-a716-446655440000")


class TestMessageResponseSchema:
    """Test cases for MessageResponse schema."""

    def test_message_response_with_both_uuids(self):
        """Test MessageResponse with both uuid and encoded_uuid fields."""
        test_data = {
            "id": 1,
            "uuid": "550e8400-e29b-41d4-a716-446655440000",
            "encoded_uuid": "00004455-5666-41d4-a716-e29b550e8400",
            "content": "Test message content",
            "created_at": "2024-01-01T12:00:00",
            "updated_at": None
        }
        
        schema = MessageResponse(**test_data)
        
        assert schema.uuid == "00004455-5666-41d4-a716-e29b550e8400"
        assert schema.content == "Test message content"
        assert schema.created_at == "2024-01-01T12:00:00"
        assert schema.updated_at is None
        assert not hasattr(schema, 'encoded_uuid')

    def test_message_response_with_only_uuid(self):
        """Test MessageResponse with only uuid field."""
        test_data = {
            "id": 1,
            "uuid": "550e8400-e29b-41d4-a716-446655440000",
            "content": "Test message content"
        }
        
        schema = MessageResponse(**test_data)
        
        # Verify UUID is encoded
        assert schema.uuid != "550e8400-e29b-41d4-a716-446655440000"
        assert schema.uuid == uuid_service.encode_uuid("550e8400-e29b-41d4-a716-446655440000")


class TestSchemaIntegration:
    """Test cases for schema integration with model data."""

    def test_schema_with_model_to_dict_output(self):
        """Test schema with actual model to_dict() output."""
        # Simulate model.to_dict() output
        model_dict = {
            "id": 1,
            "uuid": "550e8400-e29b-41d4-a716-446655440000",
            "encoded_uuid": "00004455-5666-41d4-a716-e29b550e8400",
            "email": "test@example.com",
            "first_name": "John",
            "last_name": "Doe",
            "username": "johndoe",
            "is_active": True,
            "is_verified": False,
            "created_at": "2024-01-01T12:00:00",
            "updated_at": None
        }
        
        # Create schema from model data
        schema = UserResponse(**model_dict)
        
        # Verify the schema correctly processes the data
        assert schema.uuid == "00004455-5666-41d4-a716-e29b550e8400"
        assert schema.email == "test@example.com"
        assert not hasattr(schema, 'encoded_uuid')

    def test_schema_serialization(self):
        """Test schema serialization to dict."""
        test_data = {
            "id": 1,
            "uuid": "550e8400-e29b-41d4-a716-446655440000",
            "encoded_uuid": "00004455-5666-41d4-a716-e29b550e8400",
            "email": "test@example.com",
            "first_name": "John",
            "last_name": "Doe",
            "username": "johndoe",
            "is_active": True,
            "is_verified": False
        }
        
        schema = UserResponse(**test_data)
        schema_dict = schema.model_dump()
        
        # Verify serialized data contains encoded UUID
        assert schema_dict["uuid"] == "00004455-5666-41d4-a716-e29b550e8400"
        assert "encoded_uuid" not in schema_dict

    def test_schema_json_serialization(self):
        """Test schema JSON serialization."""
        test_data = {
            "id": 1,
            "uuid": "550e8400-e29b-41d4-a716-446655440000",
            "encoded_uuid": "00004455-5666-41d4-a716-e29b550e8400",
            "email": "test@example.com",
            "first_name": "John",
            "last_name": "Doe",
            "username": "johndoe",
            "is_active": True,
            "is_verified": False
        }
        
        schema = UserResponse(**test_data)
        schema_json = schema.model_dump_json()
        
        # Verify JSON contains encoded UUID
        assert "00004455-5666-41d4-a716-e29b550e8400" in schema_json
        assert "encoded_uuid" not in schema_json 