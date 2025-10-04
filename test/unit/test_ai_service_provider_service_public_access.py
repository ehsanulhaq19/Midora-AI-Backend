"""
Unit tests for AI Service Provider Service - Public Access Methods
Tests the service methods that are now accessible by all authenticated users
"""

import pytest
from unittest.mock import Mock, patch
from sqlalchemy.orm import Session
from app.services.ai_service_provider_service import AiServiceProviderService
from app.services.ai_model_service import AiModelService
from app.schemas.ai_service_provider import AiServiceProviderCreate, AiServiceProviderUpdate
from app.models.ai_service_provider import AiServiceProvider
from app.models.ai_model import AiModel


class TestAiServiceProviderServicePublicAccess:
    """Unit tests for AI Service Provider Service public access methods"""

    @pytest.fixture
    def mock_db_session(self):
        """Mock database session"""
        return Mock(spec=Session)

    @pytest.fixture
    def mock_provider_repo(self):
        """Mock AI service provider repository"""
        return Mock()

    @pytest.fixture
    def service(self, mock_db_session, mock_provider_repo):
        """Create service instance with mocked dependencies"""
        with patch('app.services.ai_service_provider_service.AiServiceProviderRepository') as mock_repo_class:
            mock_repo_class.return_value = mock_provider_repo
            return AiServiceProviderService(mock_db_session)

    @pytest.fixture
    def mock_ai_service_provider(self):
        """Mock AI service provider model"""
        provider = Mock(spec=AiServiceProvider)
        provider.id = 1
        provider.uuid = "test-provider-uuid"
        provider.name = "TestProvider"
        provider.api_key = "test_api_key"
        provider.created_at = "2024-01-01T00:00:00"
        provider.updated_at = "2024-01-01T00:00:00"
        
        # Mock the to_dict method
        provider.to_dict.return_value = {
            "id": 1,
            "uuid": "test-provider-uuid",
            "name": "TestProvider",
            "api_key": "test_api_key",
            "created_at": "2024-01-01T00:00:00",
            "updated_at": "2024-01-01T00:00:00"
        }
        
        return provider

    def test_get_all_service_providers_success(self, service, mock_provider_repo, mock_ai_service_provider):
        """Test successful retrieval of all service providers"""
        # Arrange
        mock_provider_repo.get_all_service_providers.return_value = [mock_ai_service_provider]
        
        # Act
        result = service.get_all_service_providers()
        
        # Assert
        assert result["success"] is True
        assert "data" in result
        assert len(result["data"]) == 1
        assert result["data"][0].name == "TestProvider"
        mock_provider_repo.get_all_service_providers.assert_called_once()

    def test_get_all_service_providers_empty_list(self, service, mock_provider_repo):
        """Test retrieval of service providers when none exist"""
        # Arrange
        mock_provider_repo.get_all_service_providers.return_value = []
        
        # Act
        result = service.get_all_service_providers()
        
        # Assert
        assert result["success"] is True
        assert "data" in result
        assert len(result["data"]) == 0
        mock_provider_repo.get_all_service_providers.assert_called_once()

    def test_get_all_service_providers_exception(self, service, mock_provider_repo):
        """Test exception handling in get_all_service_providers"""
        # Arrange
        mock_provider_repo.get_all_service_providers.side_effect = Exception("Database error")
        
        # Act
        result = service.get_all_service_providers()
        
        # Assert
        assert result["success"] is False
        assert result["error_type"] == "AI_SERVICE_PROVIDER_NOT_FOUND"
        assert "Failed to retrieve AI service providers" in result["error_message"]

    def test_get_service_provider_by_uuid_success(self, service, mock_provider_repo, mock_ai_service_provider):
        """Test successful retrieval of service provider by UUID"""
        # Arrange
        encoded_uuid = "encoded-provider-uuid"
        decoded_uuid = "test-provider-uuid"
        mock_provider_repo.get_service_provider_by_uuid.return_value = mock_ai_service_provider
        
        with patch('app.services.ai_service_provider_service.uuid_service') as mock_uuid_service:
            mock_uuid_service.decode_uuid.return_value = decoded_uuid
            
            # Act
            result = service.get_service_provider_by_uuid(encoded_uuid)
            
            # Assert
            assert result["success"] is True
            assert "data" in result
            assert result["data"].name == "TestProvider"
            mock_uuid_service.decode_uuid.assert_called_once_with(encoded_uuid)
            mock_provider_repo.get_service_provider_by_uuid.assert_called_once_with(decoded_uuid)

    def test_get_service_provider_by_uuid_invalid_uuid(self, service):
        """Test retrieval with invalid encoded UUID"""
        # Arrange
        invalid_uuid = "invalid-uuid"
        
        with patch('app.services.ai_service_provider_service.uuid_service') as mock_uuid_service:
            mock_uuid_service.decode_uuid.return_value = None
            
            # Act
            result = service.get_service_provider_by_uuid(invalid_uuid)
            
            # Assert
            assert result["success"] is False
            assert result["error_type"] == "INVALID_ENCODED_UUID"
            assert "Invalid encoded UUID provided" in result["error_message"]

    def test_get_service_provider_by_uuid_not_found(self, service, mock_provider_repo):
        """Test retrieval when service provider not found"""
        # Arrange
        encoded_uuid = "encoded-provider-uuid"
        decoded_uuid = "test-provider-uuid"
        mock_provider_repo.get_service_provider_by_uuid.return_value = None
        
        with patch('app.services.ai_service_provider_service.uuid_service') as mock_uuid_service:
            mock_uuid_service.decode_uuid.return_value = decoded_uuid
            
            # Act
            result = service.get_service_provider_by_uuid(encoded_uuid)
            
            # Assert
            assert result["success"] is False
            assert result["error_type"] == "AI_SERVICE_PROVIDER_NOT_FOUND"
            assert "AI service provider not found" in result["error_message"]

    def test_get_service_provider_by_uuid_exception(self, service, mock_provider_repo):
        """Test exception handling in get_service_provider_by_uuid"""
        # Arrange
        encoded_uuid = "encoded-provider-uuid"
        decoded_uuid = "test-provider-uuid"
        
        with patch('app.services.ai_service_provider_service.uuid_service') as mock_uuid_service:
            mock_uuid_service.decode_uuid.return_value = decoded_uuid
            mock_provider_repo.get_service_provider_by_uuid.side_effect = Exception("Database error")
            
            # Act
            result = service.get_service_provider_by_uuid(encoded_uuid)
            
            # Assert
            assert result["success"] is False
            assert result["error_type"] == "AI_SERVICE_PROVIDER_NOT_FOUND"
            assert "Failed to retrieve AI service provider" in result["error_message"]


class TestAiModelServiceIntegration:
    """Unit tests for AI Model Service integration with Service Provider Service"""

    @pytest.fixture
    def mock_db_session(self):
        """Mock database session"""
        return Mock(spec=Session)

    @pytest.fixture
    def mock_provider_repo(self):
        """Mock AI service provider repository"""
        return Mock()

    @pytest.fixture
    def mock_model_repo(self):
        """Mock AI model repository"""
        return Mock()

    @pytest.fixture
    def provider_service(self, mock_db_session, mock_provider_repo):
        """Create service provider service instance with mocked dependencies"""
        with patch('app.services.ai_service_provider_service.AiServiceProviderRepository') as mock_repo_class:
            mock_repo_class.return_value = mock_provider_repo
            return AiServiceProviderService(mock_db_session)

    @pytest.fixture
    def model_service(self, mock_db_session, mock_model_repo):
        """Create AI model service instance with mocked dependencies"""
        with patch('app.services.ai_model_service.AiModelRepository') as mock_repo_class:
            mock_repo_class.return_value = mock_model_repo
            return AiModelService(mock_db_session)

    @pytest.fixture
    def mock_ai_service_provider(self):
        """Mock AI service provider model"""
        provider = Mock(spec=AiServiceProvider)
        provider.id = 1
        provider.uuid = "test-provider-uuid"
        provider.name = "TestProvider"
        provider.api_key = "test_api_key"
        provider.created_at = "2024-01-01T00:00:00"
        provider.updated_at = "2024-01-01T00:00:00"
        
        # Mock the to_dict method
        provider.to_dict.return_value = {
            "id": 1,
            "uuid": "test-provider-uuid",
            "name": "TestProvider",
            "api_key": "test_api_key",
            "created_at": "2024-01-01T00:00:00",
            "updated_at": "2024-01-01T00:00:00"
        }
        
        return provider

    @pytest.fixture
    def mock_ai_model(self):
        """Mock AI model"""
        model = Mock(spec=AiModel)
        model.id = 1
        model.uuid = "test-model-uuid"
        model.name = "TestModel"
        model.api_model_name = "test-model"
        model.is_active = True
        model.encoded_uuid = "encoded-model-uuid"
        model.to_dict.return_value = {
            "id": 1,
            "uuid": "encoded-model-uuid",
            "name": "TestModel",
            "api_model_name": "test-model",
            "is_active": True,
            "created_at": "2024-01-01T00:00:00",
            "updated_at": "2024-01-01T00:00:00"
        }
        return model

    def test_get_active_service_providers_with_models_integration(self, provider_service, model_service, mock_provider_repo, mock_model_repo, mock_ai_service_provider, mock_ai_model):
        """Test integration between service provider and model services for getting active providers with models"""
        # Arrange
        mock_provider_repo.get_all_service_providers.return_value = [mock_ai_service_provider]
        mock_model_repo.get_active_models_by_service_provider_uuid.return_value = [mock_ai_model]
        
        # Act - Get all providers
        providers_result = provider_service.get_all_service_providers()
        
        # Act - Get active models for each provider
        models_result = model_service.get_active_models_by_service_provider_uuid("test-provider-uuid")
        
        # Assert
        assert providers_result["success"] is True
        assert len(providers_result["data"]) == 1
        assert providers_result["data"][0].name == "TestProvider"
        
        assert models_result["success"] is True
        assert len(models_result["data"]) == 1
        assert models_result["data"][0].name == "TestModel"
        
        # Verify repository calls
        mock_provider_repo.get_all_service_providers.assert_called_once()
        mock_model_repo.get_active_models_by_service_provider_uuid.assert_called_once_with("test-provider-uuid")

    def test_get_active_service_providers_with_models_no_models(self, provider_service, model_service, mock_provider_repo, mock_model_repo, mock_ai_service_provider):
        """Test integration when provider has no active models"""
        # Arrange
        mock_provider_repo.get_all_service_providers.return_value = [mock_ai_service_provider]
        mock_model_repo.get_active_models_by_service_provider_uuid.return_value = []
        
        # Act - Get all providers
        providers_result = provider_service.get_all_service_providers()
        
        # Act - Get active models for each provider
        models_result = model_service.get_active_models_by_service_provider_uuid("test-provider-uuid")
        
        # Assert
        assert providers_result["success"] is True
        assert len(providers_result["data"]) == 1
        
        assert models_result["success"] is True
        assert len(models_result["data"]) == 0
