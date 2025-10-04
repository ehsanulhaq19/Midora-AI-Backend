"""
Unit tests for AI Service Provider Service
"""

import pytest
from unittest.mock import Mock, patch
from sqlalchemy.orm import Session
from app.services.ai_service_provider_service import AiServiceProviderService
from app.schemas.ai_service_provider import AiServiceProviderCreate, AiServiceProviderUpdate
from app.models.ai_service_provider import AiServiceProvider
from app.constants.error_types import (
    ERROR_AI_SERVICE_PROVIDER_NOT_FOUND,
    ERROR_AI_SERVICE_PROVIDER_ALREADY_EXISTS,
    ERROR_AI_SERVICE_PROVIDER_API_KEY_REQUIRED
)


class TestAiServiceProviderService:
    """Test cases for AI Service Provider Service"""

    @pytest.fixture
    def mock_db(self):
        """Mock database session"""
        return Mock(spec=Session)

    @pytest.fixture
    def mock_provider_repo(self):
        """Mock AI service provider repository"""
        return Mock()

    @pytest.fixture
    def service(self, mock_db, mock_provider_repo):
        """Create service instance with mocked dependencies"""
        with patch('app.services.ai_service_provider_service.AiServiceProviderRepository') as mock_repo_class:
            mock_repo_class.return_value = mock_provider_repo
            service = AiServiceProviderService(mock_db)
            service.provider_repo = mock_provider_repo
            return service

    def test_create_service_provider_success(self, service, mock_provider_repo):
        """Test successful creation of AI service provider"""
        # Arrange
        provider_data = AiServiceProviderCreate(
            name="TestProvider",
            api_key="test_api_key"
        )
        
        mock_provider = Mock(spec=AiServiceProvider)
        mock_provider.to_dict.return_value = {
            "uuid": "test-uuid",
            "encoded_uuid": "encoded-uuid",
            "name": "TestProvider",
            "api_key": "test_api_key",
            "created_at": "2024-01-01T00:00:00Z",
            "updated_at": "2024-01-01T00:00:00Z"
        }
        
        mock_provider_repo.check_name_exists.return_value = False
        mock_provider_repo.create_service_provider.return_value = mock_provider

        # Act
        result = service.create_service_provider(provider_data)

        # Assert
        assert result["success"] is True
        assert result["data"]["name"] == "TestProvider"
        assert result["data"]["api_key"] == "test_api_key"
        assert "message" in result
        mock_provider_repo.check_name_exists.assert_called_once_with("TestProvider")
        mock_provider_repo.create_service_provider.assert_called_once_with(provider_data)

    def test_create_service_provider_empty_api_key(self, service):
        """Test creation fails with empty API key"""
        # Arrange
        provider_data = AiServiceProviderCreate(
            name="TestProvider",
            api_key=""
        )

        # Act
        result = service.create_service_provider(provider_data)

        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_AI_SERVICE_PROVIDER_API_KEY_REQUIRED

    def test_create_service_provider_name_exists(self, service, mock_provider_repo):
        """Test creation fails when provider name already exists"""
        # Arrange
        provider_data = AiServiceProviderCreate(
            name="ExistingProvider",
            api_key="test_api_key"
        )
        
        mock_provider_repo.check_name_exists.return_value = True

        # Act
        result = service.create_service_provider(provider_data)

        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_AI_SERVICE_PROVIDER_ALREADY_EXISTS
        mock_provider_repo.check_name_exists.assert_called_once_with("ExistingProvider")

    def test_get_service_provider_by_uuid_success(self, service, mock_provider_repo):
        """Test successful retrieval by UUID"""
        # Arrange
        encoded_uuid = "encoded-uuid"
        decoded_uuid = "decoded-uuid"
        
        mock_provider = Mock(spec=AiServiceProvider)
        mock_provider.to_dict.return_value = {
            "uuid": decoded_uuid,
            "encoded_uuid": encoded_uuid,
            "name": "TestProvider",
            "api_key": "test_api_key"
        }
        
        with patch('app.services.ai_service_provider_service.uuid_service') as mock_uuid_service:
            mock_uuid_service.decode_uuid.return_value = decoded_uuid
            mock_provider_repo.get_service_provider_by_uuid.return_value = mock_provider

            # Act
            result = service.get_service_provider_by_uuid(encoded_uuid)

            # Assert
            assert result["success"] is True
            assert result["data"]["name"] == "TestProvider"
            mock_uuid_service.decode_uuid.assert_called_once_with(encoded_uuid)
            mock_provider_repo.get_service_provider_by_uuid.assert_called_once_with(decoded_uuid)

    def test_get_service_provider_by_uuid_not_found(self, service, mock_provider_repo):
        """Test retrieval by UUID when provider not found"""
        # Arrange
        encoded_uuid = "encoded-uuid"
        decoded_uuid = "decoded-uuid"
        
        with patch('app.services.ai_service_provider_service.uuid_service') as mock_uuid_service:
            mock_uuid_service.decode_uuid.return_value = decoded_uuid
            mock_provider_repo.get_service_provider_by_uuid.return_value = None

            # Act
            result = service.get_service_provider_by_uuid(encoded_uuid)

            # Assert
            assert result["success"] is False
            assert result["error"]["type"] == ERROR_AI_SERVICE_PROVIDER_NOT_FOUND

    def test_get_service_provider_by_uuid_invalid_encoded_uuid(self, service):
        """Test retrieval by UUID with invalid encoded UUID"""
        # Arrange
        encoded_uuid = "invalid-encoded-uuid"
        
        with patch('app.services.ai_service_provider_service.uuid_service') as mock_uuid_service:
            mock_uuid_service.decode_uuid.return_value = None

            # Act
            result = service.get_service_provider_by_uuid(encoded_uuid)

            # Assert
            assert result["success"] is False
            assert result["error"]["type"] == "INVALID_ENCODED_UUID"

    def test_get_all_service_providers_success(self, service, mock_provider_repo):
        """Test successful retrieval of all service providers"""
        # Arrange
        mock_providers = [
            Mock(spec=AiServiceProvider),
            Mock(spec=AiServiceProvider)
        ]
        
        mock_providers[0].to_dict.return_value = {
            "uuid": "uuid1",
            "encoded_uuid": "encoded1",
            "name": "Provider1",
            "api_key": "key1"
        }
        
        mock_providers[1].to_dict.return_value = {
            "uuid": "uuid2",
            "encoded_uuid": "encoded2",
            "name": "Provider2",
            "api_key": "key2"
        }
        
        mock_provider_repo.get_all_service_providers.return_value = mock_providers

        # Act
        result = service.get_all_service_providers()

        # Assert
        assert result["success"] is True
        assert len(result["data"]) == 2
        assert result["data"][0]["name"] == "Provider1"
        assert result["data"][1]["name"] == "Provider2"

    def test_update_service_provider_success(self, service, mock_provider_repo):
        """Test successful update of service provider"""
        # Arrange
        encoded_uuid = "encoded-uuid"
        decoded_uuid = "decoded-uuid"
        update_data = AiServiceProviderUpdate(name="UpdatedProvider")
        
        mock_existing_provider = Mock(spec=AiServiceProvider)
        mock_existing_provider.id = 1
        mock_existing_provider.name = "OldProvider"
        
        mock_updated_provider = Mock(spec=AiServiceProvider)
        mock_updated_provider.to_dict.return_value = {
            "uuid": decoded_uuid,
            "encoded_uuid": encoded_uuid,
            "name": "UpdatedProvider",
            "api_key": "test_api_key"
        }
        
        with patch('app.services.ai_service_provider_service.uuid_service') as mock_uuid_service:
            mock_uuid_service.decode_uuid.return_value = decoded_uuid
            mock_provider_repo.get_service_provider_by_uuid.return_value = mock_existing_provider
            mock_provider_repo.check_name_exists.return_value = False
            mock_provider_repo.update_service_provider.return_value = mock_updated_provider

            # Act
            result = service.update_service_provider(encoded_uuid, update_data)

            # Assert
            assert result["success"] is True
            assert result["data"]["name"] == "UpdatedProvider"
            assert "message" in result
            mock_provider_repo.update_service_provider.assert_called_once_with(1, update_data)

    def test_delete_service_provider_success(self, service, mock_provider_repo):
        """Test successful deletion of service provider"""
        # Arrange
        encoded_uuid = "encoded-uuid"
        decoded_uuid = "decoded-uuid"
        
        mock_provider = Mock(spec=AiServiceProvider)
        mock_provider.id = 1
        mock_provider.name = "TestProvider"
        
        with patch('app.services.ai_service_provider_service.uuid_service') as mock_uuid_service:
            mock_uuid_service.decode_uuid.return_value = decoded_uuid
            mock_provider_repo.get_service_provider_by_uuid.return_value = mock_provider
            
            # Mock the model repository check
            with patch('app.services.ai_service_provider_service.AiModelRepository') as mock_model_repo_class:
                mock_model_repo = Mock()
                mock_model_repo_class.return_value = mock_model_repo
                mock_model_repo.get_models_by_service_provider_id.return_value = []
                
                mock_provider_repo.delete_service_provider.return_value = True

                # Act
                result = service.delete_service_provider(encoded_uuid)

                # Assert
                assert result["success"] is True
                assert "message" in result
                mock_provider_repo.delete_service_provider.assert_called_once_with(1)

    def test_delete_service_provider_with_associated_models(self, service, mock_provider_repo):
        """Test deletion fails when provider has associated models"""
        # Arrange
        encoded_uuid = "encoded-uuid"
        decoded_uuid = "decoded-uuid"
        
        mock_provider = Mock(spec=AiServiceProvider)
        mock_provider.id = 1
        mock_provider.name = "TestProvider"
        
        mock_model = Mock()
        
        with patch('app.services.ai_service_provider_service.uuid_service') as mock_uuid_service:
            mock_uuid_service.decode_uuid.return_value = decoded_uuid
            mock_provider_repo.get_service_provider_by_uuid.return_value = mock_provider
            
            # Mock the model repository check
            with patch('app.services.ai_service_provider_service.AiModelRepository') as mock_model_repo_class:
                mock_model_repo = Mock()
                mock_model_repo_class.return_value = mock_model_repo
                mock_model_repo.get_models_by_service_provider_id.return_value = [mock_model]

                # Act
                result = service.delete_service_provider(encoded_uuid)

                # Assert
                assert result["success"] is False
                assert "associated models" in result["error"]["message"]
