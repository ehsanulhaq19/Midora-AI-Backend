"""
Feature tests for AI Service Provider Management
Tests the complete flow of managing AI service providers
"""

import pytest
from sqlalchemy.orm import Session
from app.models.ai_service_provider import AiServiceProvider
from app.services.ai_service_provider_service import AiServiceProviderService
from app.repositories.ai_service_provider_repository import AiServiceProviderRepository
from app.schemas.ai_service_provider import AiServiceProviderCreate, AiServiceProviderUpdate
from app.services.uuid_service import UUIDService


class TestAiServiceProviderManagement:
    """
    Feature tests for complete AI Service Provider management workflow
    """

    @pytest.fixture
    def uuid_service(self):
        """
        Fixture providing UUID service instance
        """
        return UUIDService()

    @pytest.fixture
    def ai_service_provider_service(self, db_session: Session):
        """
        Fixture providing AI service provider service instance
        """
        return AiServiceProviderService(db_session)

    @pytest.fixture
    def ai_service_provider_repository(self, db_session: Session):
        """
        Fixture providing AI service provider repository instance
        """
        return AiServiceProviderRepository(db_session)

    def test_create_service_provider_with_all_fields(
        self, ai_service_provider_repository: AiServiceProviderRepository
    ):
        """
        Test creating a service provider with all fields populated
        """
        provider_data = AiServiceProviderCreate(
            name="TestProvider",
            api_key="test-api-key-12345",
            system_prompt="Test system prompt",
            image_path="/images/test.png",
            is_active=True
        )

        provider = ai_service_provider_repository.create_service_provider(provider_data)

        assert provider.name == "TestProvider"
        assert provider.api_key == "test-api-key-12345"
        assert provider.system_prompt == "Test system prompt"
        assert provider.image_path == "/images/test.png"
        assert provider.is_active is True
        assert provider.uuid is not None

    def test_create_service_provider_minimal_fields(
        self, ai_service_provider_repository: AiServiceProviderRepository
    ):
        """
        Test creating a service provider with only required fields
        """
        provider_data = AiServiceProviderCreate(
            name="MinimalProvider",
            api_key="api-key"
        )

        provider = ai_service_provider_repository.create_service_provider(provider_data)

        assert provider.name == "MinimalProvider"
        assert provider.api_key == "api-key"
        assert provider.system_prompt is None
        assert provider.image_path is None
        assert provider.is_active is True  # Default value

    def test_retrieve_service_provider_by_uuid(
        self,
        ai_service_provider_repository: AiServiceProviderRepository,
        uuid_service: UUIDService
    ):
        """
        Test retrieving a service provider by UUID
        """
        # Create provider
        provider_data = AiServiceProviderCreate(
            name="RetrieveTest",
            api_key="retrieve-test-key"
        )
        created_provider = ai_service_provider_repository.create_service_provider(provider_data)

        # Retrieve by UUID
        retrieved_provider = ai_service_provider_repository.get_service_provider_by_uuid(
            created_provider.uuid
        )

        assert retrieved_provider is not None
        assert retrieved_provider.name == "RetrieveTest"
        assert retrieved_provider.uuid == created_provider.uuid

    def test_retrieve_service_provider_by_name(
        self, ai_service_provider_repository: AiServiceProviderRepository
    ):
        """
        Test retrieving a service provider by name
        """
        # Create provider
        provider_data = AiServiceProviderCreate(
            name="UniqueProviderName",
            api_key="unique-key"
        )
        ai_service_provider_repository.create_service_provider(provider_data)

        # Retrieve by name
        retrieved_provider = ai_service_provider_repository.get_service_provider_by_name(
            "UniqueProviderName"
        )

        assert retrieved_provider is not None
        assert retrieved_provider.name == "UniqueProviderName"

    def test_update_service_provider_api_key(
        self,
        ai_service_provider_repository: AiServiceProviderRepository
    ):
        """
        Test updating service provider API key
        """
        # Create provider
        provider_data = AiServiceProviderCreate(
            name="UpdateKeyTest",
            api_key="old-api-key"
        )
        provider = ai_service_provider_repository.create_service_provider(provider_data)

        # Update API key
        update_data = AiServiceProviderUpdate(api_key="new-api-key")
        updated_provider = ai_service_provider_repository.update_service_provider(
            provider.id, update_data
        )

        assert updated_provider is not None
        assert updated_provider.api_key == "new-api-key"

    def test_update_service_provider_system_prompt(
        self, ai_service_provider_repository: AiServiceProviderRepository
    ):
        """
        Test updating service provider system prompt
        """
        # Create provider
        provider_data = AiServiceProviderCreate(
            name="UpdatePromptTest",
            api_key="api-key"
        )
        provider = ai_service_provider_repository.create_service_provider(provider_data)

        # Update system prompt
        new_prompt = "Updated system prompt"
        update_data = AiServiceProviderUpdate(system_prompt=new_prompt)
        updated_provider = ai_service_provider_repository.update_service_provider(
            provider.id, update_data
        )

        assert updated_provider is not None
        assert updated_provider.system_prompt == new_prompt

    def test_update_service_provider_is_active_status(
        self, ai_service_provider_repository: AiServiceProviderRepository
    ):
        """
        Test updating service provider active status
        """
        # Create provider (active by default)
        provider_data = AiServiceProviderCreate(
            name="UpdateStatusTest",
            api_key="api-key",
            is_active=True
        )
        provider = ai_service_provider_repository.create_service_provider(provider_data)

        # Disable provider
        update_data = AiServiceProviderUpdate(is_active=False)
        updated_provider = ai_service_provider_repository.update_service_provider(
            provider.id, update_data
        )

        assert updated_provider is not None
        assert updated_provider.is_active is False

    def test_update_service_provider_multiple_fields(
        self, ai_service_provider_repository: AiServiceProviderRepository
    ):
        """
        Test updating multiple fields at once
        """
        # Create provider
        provider_data = AiServiceProviderCreate(
            name="MultiUpdateTest",
            api_key="old-key",
            system_prompt="old prompt",
            is_active=True
        )
        provider = ai_service_provider_repository.create_service_provider(provider_data)

        # Update multiple fields
        update_data = AiServiceProviderUpdate(
            api_key="new-key",
            system_prompt="new prompt",
            is_active=False
        )
        updated_provider = ai_service_provider_repository.update_service_provider(
            provider.id, update_data
        )

        assert updated_provider is not None
        assert updated_provider.api_key == "new-key"
        assert updated_provider.system_prompt == "new prompt"
        assert updated_provider.is_active is False

    def test_get_all_service_providers(
        self, ai_service_provider_repository: AiServiceProviderRepository
    ):
        """
        Test retrieving all service providers
        """
        # Create multiple providers
        providers_data = [
            AiServiceProviderCreate(name="Provider1", api_key="key1"),
            AiServiceProviderCreate(name="Provider2", api_key="key2"),
            AiServiceProviderCreate(name="Provider3", api_key="key3"),
        ]
        
        for data in providers_data:
            ai_service_provider_repository.create_service_provider(data)

        # Get all providers
        all_providers = ai_service_provider_repository.get_all_service_providers()

        assert len(all_providers) >= 3
        provider_names = [p.name for p in all_providers]
        assert "Provider1" in provider_names
        assert "Provider2" in provider_names
        assert "Provider3" in provider_names

    def test_delete_service_provider(
        self, ai_service_provider_repository: AiServiceProviderRepository
    ):
        """
        Test deleting a service provider
        """
        # Create provider
        provider_data = AiServiceProviderCreate(
            name="DeleteTest",
            api_key="delete-key"
        )
        provider = ai_service_provider_repository.create_service_provider(provider_data)
        provider_id = provider.id

        # Delete provider
        success = ai_service_provider_repository.delete_service_provider(provider_id)

        assert success is True

        # Verify deletion
        deleted_provider = ai_service_provider_repository.get_service_provider_by_id(provider_id)
        assert deleted_provider is None

    def test_check_name_exists(
        self, ai_service_provider_repository: AiServiceProviderRepository
    ):
        """
        Test checking if provider name exists
        """
        # Create provider
        provider_data = AiServiceProviderCreate(
            name="ExistingProvider",
            api_key="api-key"
        )
        ai_service_provider_repository.create_service_provider(provider_data)

        # Check if name exists
        exists = ai_service_provider_repository.check_name_exists("ExistingProvider")
        assert exists is True

        # Check non-existent name
        does_not_exist = ai_service_provider_repository.check_name_exists("NonExistentProvider")
        assert does_not_exist is False

    def test_to_dict_includes_all_fields(
        self, ai_service_provider_repository: AiServiceProviderRepository
    ):
        """
        Test that to_dict() includes all provider fields
        """
        provider_data = AiServiceProviderCreate(
            name="DictTest",
            api_key="api-key",
            system_prompt="Test prompt",
            image_path="/images/test.png",
            is_active=True
        )
        provider = ai_service_provider_repository.create_service_provider(provider_data)

        provider_dict = provider.to_dict()

        assert provider_dict["name"] == "DictTest"
        assert provider_dict["api_key"] == "api-key"
        assert provider_dict["system_prompt"] == "Test prompt"
        assert provider_dict["image_path"] == "/images/test.png"
        assert provider_dict["is_active"] is True
        assert "uuid" in provider_dict
        assert "encoded_uuid" in provider_dict
        assert "created_at" in provider_dict
        assert "updated_at" in provider_dict

    def test_service_provider_with_long_system_prompt(
        self, ai_service_provider_repository: AiServiceProviderRepository
    ):
        """
        Test creating provider with maximum length system prompt
        """
        max_prompt = "a" * 4000
        provider_data = AiServiceProviderCreate(
            name="LongPromptTest",
            api_key="api-key",
            system_prompt=max_prompt
        )
        provider = ai_service_provider_repository.create_service_provider(provider_data)

        assert len(provider.system_prompt) == 4000

    def test_service_provider_repr(
        self, ai_service_provider_repository: AiServiceProviderRepository
    ):
        """
        Test string representation of service provider
        """
        provider_data = AiServiceProviderCreate(
            name="ReprTest",
            api_key="api-key"
        )
        provider = ai_service_provider_repository.create_service_provider(provider_data)

        repr_str = repr(provider)

        assert "AiServiceProvider" in repr_str
        assert "ReprTest" in repr_str


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

