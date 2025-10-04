"""
Unit tests for AI Model Service
"""

import pytest
from unittest.mock import Mock, patch
from sqlalchemy.orm import Session
from app.services.ai_model_service import AiModelService
from app.schemas.ai_model import AiModelCreate, AiModelUpdate
from app.models.ai_model import AiModel
from app.models.ai_service_provider import AiServiceProvider
from app.constants.error_types import (
    ERROR_AI_MODEL_NOT_FOUND,
    ERROR_AI_MODEL_ALREADY_EXISTS,
    ERROR_AI_SERVICE_PROVIDER_NOT_FOUND
)


class TestAiModelService:
    """Test cases for AI Model Service"""

    @pytest.fixture
    def mock_db(self):
        """Mock database session"""
        return Mock(spec=Session)

    @pytest.fixture
    def mock_model_repo(self):
        """Mock AI model repository"""
        return Mock()

    @pytest.fixture
    def mock_provider_repo(self):
        """Mock AI service provider repository"""
        return Mock()

    @pytest.fixture
    def service(self, mock_db, mock_model_repo, mock_provider_repo):
        """Create service instance with mocked dependencies"""
        with patch('app.services.ai_model_service.AiModelRepository') as mock_repo_class, \
             patch('app.services.ai_model_service.AiServiceProviderRepository') as mock_provider_repo_class:
            mock_repo_class.return_value = mock_model_repo
            mock_provider_repo_class.return_value = mock_provider_repo
            service = AiModelService(mock_db)
            service.model_repo = mock_model_repo
            service.provider_repo = mock_provider_repo
            return service

    def test_create_model_success(self, service, mock_model_repo, mock_provider_repo):
        """Test successful creation of AI model"""
        # Arrange
        model_data = AiModelCreate(
            model_name="TestModel",
            capability="Test capability",
            input_cost_per_million="1.00",
            output_cost_per_million="2.00",
            provider="TestProvider",
            api_model_name="test-model",
            generation_category=["text"],
            image_path="/test/image.png",
            is_fallback_model=False,
            is_default_model=True,
            service_provider_id=1
        )
        
        mock_provider = Mock(spec=AiServiceProvider)
        mock_provider.id = 1
        
        mock_model = Mock(spec=AiModel)
        mock_model.to_dict.return_value = {
            "uuid": "test-uuid",
            "encoded_uuid": "encoded-uuid",
            "model_name": "TestModel",
            "capability": "Test capability",
            "provider": "TestProvider",
            "api_model_name": "test-model",
            "is_default_model": True,
            "is_fallback_model": False,
            "service_provider_id": 1
        }
        
        mock_provider_repo.get_service_provider_by_id.return_value = mock_provider
        mock_model_repo.check_model_name_exists.return_value = False
        mock_model_repo.check_api_model_name_exists.return_value = False
        mock_model_repo.get_default_model_by_provider.return_value = None
        mock_model_repo.create_model.return_value = mock_model

        # Act
        result = service.create_model(model_data)

        # Assert
        assert result["success"] is True
        assert result["data"]["model_name"] == "TestModel"
        assert result["data"]["is_default_model"] is True
        assert "message" in result
        mock_provider_repo.get_service_provider_by_id.assert_called_once_with(1)
        mock_model_repo.check_model_name_exists.assert_called_once_with("TestModel")
        mock_model_repo.check_api_model_name_exists.assert_called_once_with("test-model")
        mock_model_repo.create_model.assert_called_once_with(model_data)

    def test_create_model_provider_not_found(self, service, mock_provider_repo):
        """Test creation fails when service provider not found"""
        # Arrange
        model_data = AiModelCreate(
            model_name="TestModel",
            capability="Test capability",
            input_cost_per_million="1.00",
            output_cost_per_million="2.00",
            provider="TestProvider",
            api_model_name="test-model",
            generation_category=["text"],
            service_provider_id=999
        )
        
        mock_provider_repo.get_service_provider_by_id.return_value = None

        # Act
        result = service.create_model(model_data)

        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_AI_SERVICE_PROVIDER_NOT_FOUND

    def test_create_model_name_exists(self, service, mock_model_repo, mock_provider_repo):
        """Test creation fails when model name already exists"""
        # Arrange
        model_data = AiModelCreate(
            model_name="ExistingModel",
            capability="Test capability",
            input_cost_per_million="1.00",
            output_cost_per_million="2.00",
            provider="TestProvider",
            api_model_name="test-model",
            generation_category=["text"],
            service_provider_id=1
        )
        
        mock_provider = Mock(spec=AiServiceProvider)
        mock_provider_repo.get_service_provider_by_id.return_value = mock_provider
        mock_model_repo.check_model_name_exists.return_value = True

        # Act
        result = service.create_model(model_data)

        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_AI_MODEL_ALREADY_EXISTS

    def test_get_model_by_uuid_success(self, service, mock_model_repo):
        """Test successful retrieval by UUID"""
        # Arrange
        encoded_uuid = "encoded-uuid"
        decoded_uuid = "decoded-uuid"
        
        mock_model = Mock(spec=AiModel)
        mock_model.to_dict.return_value = {
            "uuid": decoded_uuid,
            "encoded_uuid": encoded_uuid,
            "model_name": "TestModel",
            "provider": "TestProvider"
        }
        
        with patch('app.services.ai_model_service.uuid_service') as mock_uuid_service:
            mock_uuid_service.decode_uuid.return_value = decoded_uuid
            mock_model_repo.get_model_by_uuid.return_value = mock_model

            # Act
            result = service.get_model_by_uuid(encoded_uuid)

            # Assert
            assert result["success"] is True
            assert result["data"]["model_name"] == "TestModel"
            mock_uuid_service.decode_uuid.assert_called_once_with(encoded_uuid)
            mock_model_repo.get_model_by_uuid.assert_called_once_with(decoded_uuid)

    def test_get_model_by_uuid_not_found(self, service, mock_model_repo):
        """Test retrieval by UUID when model not found"""
        # Arrange
        encoded_uuid = "encoded-uuid"
        decoded_uuid = "decoded-uuid"
        
        with patch('app.services.ai_model_service.uuid_service') as mock_uuid_service:
            mock_uuid_service.decode_uuid.return_value = decoded_uuid
            mock_model_repo.get_model_by_uuid.return_value = None

            # Act
            result = service.get_model_by_uuid(encoded_uuid)

            # Assert
            assert result["success"] is False
            assert result["error"]["type"] == ERROR_AI_MODEL_NOT_FOUND

    def test_get_model_by_name_success(self, service, mock_model_repo):
        """Test successful retrieval by model name"""
        # Arrange
        model_name = "TestModel"
        
        mock_model = Mock(spec=AiModel)
        mock_model.to_dict.return_value = {
            "uuid": "test-uuid",
            "encoded_uuid": "encoded-uuid",
            "model_name": "TestModel",
            "provider": "TestProvider"
        }
        
        mock_model_repo.get_model_by_name.return_value = mock_model

        # Act
        result = service.get_model_by_name(model_name)

        # Assert
        assert result["success"] is True
        assert result["data"]["model_name"] == "TestModel"
        mock_model_repo.get_model_by_name.assert_called_once_with(model_name)

    def test_get_model_by_name_not_found(self, service, mock_model_repo):
        """Test retrieval by name when model not found"""
        # Arrange
        model_name = "NonExistentModel"
        mock_model_repo.get_model_by_name.return_value = None

        # Act
        result = service.get_model_by_name(model_name)

        # Assert
        assert result["success"] is False
        assert result["error"]["type"] == ERROR_AI_MODEL_NOT_FOUND

    def test_get_models_by_provider_success(self, service, mock_model_repo):
        """Test successful retrieval of models by provider"""
        # Arrange
        provider_name = "TestProvider"
        
        mock_models = [
            Mock(spec=AiModel),
            Mock(spec=AiModel)
        ]
        
        mock_models[0].to_dict.return_value = {
            "uuid": "uuid1",
            "encoded_uuid": "encoded1",
            "model_name": "Model1",
            "provider": "TestProvider"
        }
        
        mock_models[1].to_dict.return_value = {
            "uuid": "uuid2",
            "encoded_uuid": "encoded2",
            "model_name": "Model2",
            "provider": "TestProvider"
        }
        
        mock_model_repo.get_models_by_provider.return_value = mock_models

        # Act
        result = service.get_models_by_provider(provider_name)

        # Assert
        assert result["success"] is True
        assert len(result["data"]) == 2
        assert result["data"][0]["model_name"] == "Model1"
        assert result["data"][1]["model_name"] == "Model2"

    def test_get_default_and_fallback_models_success(self, service, mock_model_repo):
        """Test successful retrieval of default and fallback models"""
        # Arrange
        mock_default_model = Mock(spec=AiModel)
        mock_default_model.to_dict.return_value = {
            "uuid": "default-uuid",
            "encoded_uuid": "encoded-default",
            "model_name": "DefaultModel",
            "provider": "TestProvider",
            "is_default_model": True
        }
        
        mock_fallback_model = Mock(spec=AiModel)
        mock_fallback_model.to_dict.return_value = {
            "uuid": "fallback-uuid",
            "encoded_uuid": "encoded-fallback",
            "model_name": "FallbackModel",
            "provider": "TestProvider",
            "is_fallback_model": True
        }
        
        mock_models_dict = {
            "TestProvider": {
                "default": mock_default_model,
                "fallback": mock_fallback_model
            }
        }
        
        mock_model_repo.get_provider_default_and_fallback_models.return_value = mock_models_dict

        # Act
        result = service.get_default_and_fallback_models()

        # Assert
        assert result["success"] is True
        assert "TestProvider" in result["data"]
        assert result["data"]["TestProvider"]["default"]["model_name"] == "DefaultModel"
        assert result["data"]["TestProvider"]["fallback"]["model_name"] == "FallbackModel"

    def test_update_model_success(self, service, mock_model_repo, mock_provider_repo):
        """Test successful update of AI model"""
        # Arrange
        encoded_uuid = "encoded-uuid"
        decoded_uuid = "decoded-uuid"
        update_data = AiModelUpdate(model_name="UpdatedModel")
        
        mock_existing_model = Mock(spec=AiModel)
        mock_existing_model.id = 1
        mock_existing_model.model_name = "OldModel"
        mock_existing_model.api_model_name = "old-model"
        mock_existing_model.service_provider_id = 1
        
        mock_updated_model = Mock(spec=AiModel)
        mock_updated_model.to_dict.return_value = {
            "uuid": decoded_uuid,
            "encoded_uuid": encoded_uuid,
            "model_name": "UpdatedModel",
            "provider": "TestProvider"
        }
        
        with patch('app.services.ai_model_service.uuid_service') as mock_uuid_service:
            mock_uuid_service.decode_uuid.return_value = decoded_uuid
            mock_model_repo.get_model_by_uuid.return_value = mock_existing_model
            mock_model_repo.check_model_name_exists.return_value = False
            mock_model_repo.update_model.return_value = mock_updated_model

            # Act
            result = service.update_model(encoded_uuid, update_data)

            # Assert
            assert result["success"] is True
            assert result["data"]["model_name"] == "UpdatedModel"
            assert "message" in result
            mock_model_repo.update_model.assert_called_once_with(1, update_data)

    def test_delete_model_success(self, service, mock_model_repo):
        """Test successful deletion of AI model"""
        # Arrange
        encoded_uuid = "encoded-uuid"
        decoded_uuid = "decoded-uuid"
        
        mock_model = Mock(spec=AiModel)
        mock_model.id = 1
        mock_model.model_name = "TestModel"
        
        with patch('app.services.ai_model_service.uuid_service') as mock_uuid_service:
            mock_uuid_service.decode_uuid.return_value = decoded_uuid
            mock_model_repo.get_model_by_uuid.return_value = mock_model
            mock_model_repo.delete_model.return_value = True

            # Act
            result = service.delete_model(encoded_uuid)

            # Assert
            assert result["success"] is True
            assert "message" in result
            mock_model_repo.delete_model.assert_called_once_with(1)
