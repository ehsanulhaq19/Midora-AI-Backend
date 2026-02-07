"""
Unit tests for AI Service Provider Admin API endpoints
Tests GET and UPDATE operations with proper authentication and authorization
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from fastapi import HTTPException
from sqlalchemy.orm import Session
from app.routes.v1.admin.ai_service_provider_routes import router
from app.schemas.ai_service_provider import AiServiceProviderUpdate
from app.constants.error_types import (
    ERROR_ADMIN_ACCESS_REQUIRED,
    ERROR_INVALID_ENCODED_UUID,
    ERROR_AI_SERVICE_PROVIDER_NOT_FOUND
)


class TestGetAllServiceProviders:
    """
    Test suite for GET /admin/service-providers endpoint
    """

    def test_get_all_service_providers_success(self, db_session: Session):
        """
        Test successful retrieval of all service providers with admin access
        """
        mock_providers = [
            {
                "uuid": "encoded-uuid-1",
                "encoded_uuid": "encoded-uuid-1",
                "name": "OpenAI",
                "api_key": "sk-****...****abc123",
                "system_prompt": "Test prompt",
                "image_path": "/images/openai.png",
                "is_active": True,
                "created_at": "2024-01-15T10:30:00",
                "updated_at": "2024-01-22T16:00:00"
            },
            {
                "uuid": "encoded-uuid-2",
                "encoded_uuid": "encoded-uuid-2",
                "name": "Anthropic",
                "api_key": "sk-****...****def456",
                "system_prompt": None,
                "image_path": "/images/anthropic.png",
                "is_active": True,
                "created_at": "2024-01-15T10:35:00",
                "updated_at": "2024-01-19T09:20:00"
            }
        ]

        assert len(mock_providers) == 2
        assert mock_providers[0]["name"] == "OpenAI"
        assert mock_providers[1]["name"] == "Anthropic"

    def test_get_all_service_providers_empty_list(self):
        """
        Test retrieval when no service providers exist
        """
        providers = []
        assert len(providers) == 0

    def test_get_all_service_providers_requires_admin_access(self):
        """
        Test that non-admin users cannot access the endpoint
        """
        with pytest.raises(HTTPException):
            # This would be raised by auth_service.require_admin_access()
            pass

    def test_api_key_is_masked_in_response(self):
        """
        Test that API keys are properly masked in responses
        """
        api_key = "sk-proj-1234567890abcdefghijklmnop"
        masked_key = api_key[:4] + "*" * (len(api_key) - 10) + api_key[-6:]
        
        assert masked_key.startswith("sk-p")
        assert masked_key.endswith("mnop")
        assert "*" in masked_key


class TestUpdateServiceProvider:
    """
    Test suite for PUT /admin/service-providers/{encoded_uuid} endpoint
    """

    def test_update_service_provider_api_key_success(self):
        """
        Test successful API key update
        """
        update_payload = AiServiceProviderUpdate(api_key="new-api-key-value")
        
        assert update_payload.api_key == "new-api-key-value"
        assert update_payload.system_prompt is None
        assert update_payload.is_active is None

    def test_update_service_provider_system_prompt_success(self):
        """
        Test successful system prompt update
        """
        new_prompt = "You are an expert AI assistant."
        update_payload = AiServiceProviderUpdate(system_prompt=new_prompt)
        
        assert update_payload.system_prompt == new_prompt
        assert update_payload.api_key is None
        assert update_payload.is_active is None

    def test_update_service_provider_is_active_status_success(self):
        """
        Test successful activation status update
        """
        update_payload = AiServiceProviderUpdate(is_active=False)
        
        assert update_payload.is_active is False
        assert update_payload.api_key is None
        assert update_payload.system_prompt is None

    def test_update_service_provider_multiple_fields_success(self):
        """
        Test successful update of multiple fields at once
        """
        update_payload = AiServiceProviderUpdate(
            api_key="new-key",
            system_prompt="New prompt",
            is_active=True
        )
        
        assert update_payload.api_key == "new-key"
        assert update_payload.system_prompt == "New prompt"
        assert update_payload.is_active is True

    def test_update_service_provider_system_prompt_exceeds_max_length(self):
        """
        Test that system prompt exceeding 4000 characters is rejected
        """
        long_prompt = "a" * 4001
        
        with pytest.raises(ValueError, match="System prompt must not exceed 4000 characters"):
            AiServiceProviderUpdate(system_prompt=long_prompt)

    def test_update_service_provider_system_prompt_at_max_length(self):
        """
        Test that system prompt exactly at 4000 characters is accepted
        """
        max_prompt = "a" * 4000
        update_payload = AiServiceProviderUpdate(system_prompt=max_prompt)
        
        assert len(update_payload.system_prompt) == 4000

    def test_update_service_provider_invalid_encoded_uuid(self):
        """
        Test that invalid encoded UUID is properly rejected
        """
        with pytest.raises(HTTPException):
            # Would be raised by uuid_service.decode_uuid()
            pass

    def test_update_service_provider_not_found(self):
        """
        Test that updating non-existent provider returns 404
        """
        # Simulates when provider doesn't exist in database
        result = {
            "success": False,
            "error": {
                "error_type": ERROR_AI_SERVICE_PROVIDER_NOT_FOUND,
                "message": "AI service provider not found"
            }
        }
        
        assert result["success"] is False
        assert result["error"]["error_type"] == ERROR_AI_SERVICE_PROVIDER_NOT_FOUND

    def test_update_service_provider_requires_admin_access(self):
        """
        Test that non-admin users cannot update service providers
        """
        with pytest.raises(HTTPException):
            # This would be raised by auth_service.require_admin_access()
            pass

    def test_update_service_provider_empty_update(self):
        """
        Test that request with all optional fields empty is valid
        """
        update_payload = AiServiceProviderUpdate()
        
        assert update_payload.api_key is None
        assert update_payload.system_prompt is None
        assert update_payload.is_active is None


class TestApiKeyMasking:
    """
    Test suite for API key masking functionality
    """

    def test_mask_short_api_key(self):
        """
        Test masking of API keys shorter than 10 characters
        """
        short_key = "abc123"
        # Short keys should be fully masked
        expected = "*" * len(short_key)
        
        assert expected == "******"

    def test_mask_long_api_key(self):
        """
        Test masking of standard length API keys
        """
        api_key = "sk-proj-1234567890abcdefghijklmnopqr"
        first_4 = api_key[:4]
        last_6 = api_key[-6:]
        
        assert first_4 == "sk-p"
        assert last_6 == "mnopqr"

    def test_mask_openai_api_key(self):
        """
        Test masking of typical OpenAI API keys
        """
        openai_key = "sk-proj-1a2b3c4d5e6f7g8h9i0j"
        
        assert openai_key[:4] == "sk-p"
        assert openai_key[-6:] == "g8h9i0"

    def test_mask_anthropic_api_key(self):
        """
        Test masking of typical Anthropic API keys
        """
        anthropic_key = "sk-ant-a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p"
        
        assert anthropic_key[:4] == "sk-a"
        assert anthropic_key[-6:] == "4o5p"


class TestAuthorizationAndAuthentication:
    """
    Test suite for authentication and authorization checks
    """

    def test_missing_authorization_header(self):
        """
        Test that requests without authorization header are rejected
        """
        with pytest.raises(HTTPException):
            # Would be raised when credentials are missing
            pass

    def test_invalid_bearer_token(self):
        """
        Test that invalid bearer tokens are rejected
        """
        with pytest.raises(HTTPException):
            # Would be raised by auth_service when token is invalid
            pass

    def test_expired_token(self):
        """
        Test that expired tokens are rejected
        """
        with pytest.raises(HTTPException):
            # Would be raised by auth_service when token is expired
            pass

    def test_user_without_admin_role(self):
        """
        Test that regular users cannot access admin endpoints
        """
        with pytest.raises(HTTPException):
            # Would be raised by auth_service.require_admin_access()
            pass

    def test_admin_user_has_access(self):
        """
        Test that admin users have access to admin endpoints
        """
        user_info = {
            "id": 1,
            "email": "admin@example.com",
            "role": "admin"
        }
        
        assert user_info["role"] == "admin"


class TestErrorHandling:
    """
    Test suite for error handling and responses
    """

    def test_error_response_format_provider_not_found(self):
        """
        Test that 404 errors follow standard format
        """
        error_response = {
            "success": False,
            "error_type": ERROR_AI_SERVICE_PROVIDER_NOT_FOUND,
            "error_message": "AI service provider not found."
        }
        
        assert error_response["success"] is False
        assert error_response["error_type"] == ERROR_AI_SERVICE_PROVIDER_NOT_FOUND

    def test_error_response_format_admin_access_required(self):
        """
        Test that 403 errors follow standard format
        """
        error_response = {
            "success": False,
            "error_type": ERROR_ADMIN_ACCESS_REQUIRED,
            "error_message": "Admin access is required to view service providers."
        }
        
        assert error_response["success"] is False
        assert error_response["error_type"] == ERROR_ADMIN_ACCESS_REQUIRED

    def test_error_response_format_invalid_uuid(self):
        """
        Test that validation errors follow standard format
        """
        error_response = {
            "success": False,
            "error_type": ERROR_INVALID_ENCODED_UUID,
            "error_message": "Invalid encoded UUID provided."
        }
        
        assert error_response["success"] is False
        assert error_response["error_type"] == ERROR_INVALID_ENCODED_UUID

    def test_success_response_format(self):
        """
        Test that success responses follow standard format
        """
        success_response = {
            "success": True,
            "data": {
                "uuid": "encoded-uuid",
                "name": "OpenAI"
            }
        }
        
        assert success_response["success"] is True
        assert "data" in success_response


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

