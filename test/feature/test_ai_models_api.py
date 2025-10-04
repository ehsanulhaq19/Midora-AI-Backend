"""
Feature tests for AI Models Database API
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch
from app.main import app
from app.models.ai_service_provider import AiServiceProvider
from app.models.ai_model import AiModel
from app.services.auth_service import AuthService

client = TestClient(app)


class TestAiModelsAPI:
    """Feature tests for AI Models Database API endpoints"""

    @pytest.fixture
    def mock_admin_user(self):
        """Mock admin user for authentication"""
        return {
            "id": 1,
            "email": "admin@example.com",
            "username": "admin",
            "user_type": "admin",
            "is_active": True,
            "is_verified": True
        }

    @pytest.fixture
    def mock_auth_service(self, mock_admin_user):
        """Mock auth service that returns admin user"""
        with patch('app.routes.v1.ai_service_provider_routes.AuthService') as mock_auth_class, \
             patch('app.routes.v1.ai_model_routes.AuthService') as mock_auth_class2:
            mock_auth = Mock(spec=AuthService)
            mock_auth.require_admin_access.return_value = mock_admin_user
            mock_auth_class.return_value = mock_auth
            mock_auth_class2.return_value = mock_auth
            yield mock_auth

    @pytest.fixture
    def mock_ai_service_provider(self):
        """Mock AI service provider"""
        provider = Mock(spec=AiServiceProvider)
        provider.id = 1
        provider.uuid = "test-provider-uuid"
        provider.name = "TestProvider"
        provider.api_key = "test_api_key"
        provider.to_dict.return_value = {
            "uuid": "test-provider-uuid",
            "encoded_uuid": "encoded-provider-uuid",
            "name": "TestProvider",
            "api_key": "test_api_key",
            "created_at": "2024-01-01T00:00:00Z",
            "updated_at": "2024-01-01T00:00:00Z"
        }
        return provider

    @pytest.fixture
    def mock_ai_model(self, mock_ai_service_provider):
        """Mock AI model"""
        model = Mock(spec=AiModel)
        model.id = 1
        model.uuid = "test-model-uuid"
        model.model_name = "TestModel"
        model.capability = "Test capability"
        model.input_cost_per_million = "1.00"
        model.output_cost_per_million = "2.00"
        model.provider = "TestProvider"
        model.api_model_name = "test-model"
        model.generation_category = ["text"]
        model.image_path = "/test/image.png"
        model.is_fallback_model = False
        model.is_default_model = True
        model.service_provider_id = 1
        model.service_provider = mock_ai_service_provider
        model.to_dict.return_value = {
            "uuid": "test-model-uuid",
            "encoded_uuid": "encoded-model-uuid",
            "model_name": "TestModel",
            "capability": "Test capability",
            "input_cost_per_million": "1.00",
            "output_cost_per_million": "2.00",
            "provider": "TestProvider",
            "api_model_name": "test-model",
            "generation_category": ["text"],
            "image_path": "/test/image.png",
            "is_fallback_model": False,
            "is_default_model": True,
            "service_provider_id": 1,
            "service_provider_uuid": "test-provider-uuid",
            "service_provider_encoded_uuid": "encoded-provider-uuid",
            "created_at": "2024-01-01T00:00:00Z",
            "updated_at": "2024-01-01T00:00:00Z"
        }
        return model

    def test_create_ai_service_provider_success(self, mock_auth_service, mock_ai_service_provider):
        """Test successful creation of AI service provider"""
        # Arrange
        provider_data = {
            "name": "TestProvider",
            "api_key": "test_api_key"
        }
        
        with patch('app.routes.v1.ai_service_provider_routes.AiServiceProviderService') as mock_service_class:
            mock_service = Mock()
            mock_service.create_service_provider.return_value = {
                "success": True,
                "data": mock_ai_service_provider.to_dict(),
                "message": "AI service provider 'TestProvider' created successfully"
            }
            mock_service_class.return_value = mock_service

            # Act
            response = client.post(
                "/v1/ai-service-providers",
                json=provider_data,
                headers={"Authorization": "Bearer test_token"}
            )

            # Assert
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert data["data"]["name"] == "TestProvider"
            assert data["data"]["api_key"] == "test_api_key"

    def test_create_ai_service_provider_unauthorized(self):
        """Test creation fails without admin authentication"""
        # Arrange
        provider_data = {
            "name": "TestProvider",
            "api_key": "test_api_key"
        }
        
        with patch('app.routes.v1.ai_service_provider_routes.AuthService') as mock_auth_class:
            mock_auth = Mock(spec=AuthService)
            mock_auth.require_admin_access.return_value = None
            mock_auth_class.return_value = mock_auth

            # Act
            response = client.post(
                "/v1/ai-service-providers",
                json=provider_data,
                headers={"Authorization": "Bearer invalid_token"}
            )

            # Assert
            assert response.status_code == 403
            data = response.json()
            assert data["success"] is False
            assert data["error"]["type"] == "ADMIN_ACCESS_REQUIRED"

    def test_get_all_ai_service_providers_success(self, mock_auth_service, mock_ai_service_provider):
        """Test successful retrieval of all AI service providers"""
        # Arrange
        with patch('app.routes.v1.ai_service_provider_routes.AiServiceProviderService') as mock_service_class:
            mock_service = Mock()
            mock_service.get_all_service_providers.return_value = {
                "success": True,
                "data": [mock_ai_service_provider.to_dict()]
            }
            mock_service_class.return_value = mock_service

            # Act
            response = client.get(
                "/v1/ai-service-providers",
                headers={"Authorization": "Bearer test_token"}
            )

            # Assert
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert len(data["data"]) == 1
            assert data["data"][0]["name"] == "TestProvider"

    def test_get_ai_service_provider_by_uuid_success(self, mock_auth_service, mock_ai_service_provider):
        """Test successful retrieval of AI service provider by UUID"""
        # Arrange
        encoded_uuid = "encoded-provider-uuid"
        
        with patch('app.routes.v1.ai_service_provider_routes.AiServiceProviderService') as mock_service_class:
            mock_service = Mock()
            mock_service.get_service_provider_by_uuid.return_value = {
                "success": True,
                "data": mock_ai_service_provider.to_dict()
            }
            mock_service_class.return_value = mock_service

            # Act
            response = client.get(
                f"/v1/ai-service-providers/{encoded_uuid}",
                headers={"Authorization": "Bearer test_token"}
            )

            # Assert
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert data["data"]["name"] == "TestProvider"

    def test_create_ai_model_success(self, mock_auth_service, mock_ai_model):
        """Test successful creation of AI model"""
        # Arrange
        model_data = {
            "model_name": "TestModel",
            "capability": "Test capability",
            "input_cost_per_million": "1.00",
            "output_cost_per_million": "2.00",
            "provider": "TestProvider",
            "api_model_name": "test-model",
            "generation_category": ["text"],
            "image_path": "/test/image.png",
            "is_fallback_model": False,
            "is_default_model": True,
            "service_provider_id": 1
        }
        
        with patch('app.routes.v1.ai_model_routes.AiModelService') as mock_service_class:
            mock_service = Mock()
            mock_service.create_model.return_value = {
                "success": True,
                "data": mock_ai_model.to_dict(),
                "message": "AI model 'TestModel' created successfully"
            }
            mock_service_class.return_value = mock_service

            # Act
            response = client.post(
                "/v1/ai-models",
                json=model_data,
                headers={"Authorization": "Bearer test_token"}
            )

            # Assert
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert data["data"]["model_name"] == "TestModel"
            assert data["data"]["is_default_model"] is True

    def test_get_all_ai_models_success(self, mock_auth_service, mock_ai_model):
        """Test successful retrieval of all AI models"""
        # Arrange
        with patch('app.routes.v1.ai_model_routes.AiModelService') as mock_service_class:
            mock_service = Mock()
            mock_service.get_all_models.return_value = {
                "success": True,
                "data": [mock_ai_model.to_dict()]
            }
            mock_service_class.return_value = mock_service

            # Act
            response = client.get(
                "/v1/ai-models",
                headers={"Authorization": "Bearer test_token"}
            )

            # Assert
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert len(data["data"]) == 1
            assert data["data"][0]["model_name"] == "TestModel"

    def test_get_ai_models_by_provider_success(self, mock_auth_service, mock_ai_model):
        """Test successful retrieval of AI models by provider"""
        # Arrange
        provider_name = "TestProvider"
        
        with patch('app.routes.v1.ai_model_routes.AiModelService') as mock_service_class:
            mock_service = Mock()
            mock_service.get_models_by_provider.return_value = {
                "success": True,
                "data": [mock_ai_model.to_dict()]
            }
            mock_service_class.return_value = mock_service

            # Act
            response = client.get(
                f"/v1/ai-models/by-provider/{provider_name}",
                headers={"Authorization": "Bearer test_token"}
            )

            # Assert
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert len(data["data"]) == 1
            assert data["data"][0]["provider"] == "TestProvider"

    def test_get_default_and_fallback_models_success(self, mock_auth_service, mock_ai_model):
        """Test successful retrieval of default and fallback models"""
        # Arrange
        with patch('app.routes.v1.ai_model_routes.AiModelService') as mock_service_class:
            mock_service = Mock()
            mock_service.get_default_and_fallback_models.return_value = {
                "success": True,
                "data": {
                    "TestProvider": {
                        "default": mock_ai_model.to_dict(),
                        "fallback": None
                    }
                }
            }
            mock_service_class.return_value = mock_service

            # Act
            response = client.get(
                "/v1/ai-models/default-and-fallback/models",
                headers={"Authorization": "Bearer test_token"}
            )

            # Assert
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert "TestProvider" in data["data"]
            assert data["data"]["TestProvider"]["default"]["model_name"] == "TestModel"
            assert data["data"]["TestProvider"]["fallback"] is None

    def test_update_ai_model_success(self, mock_auth_service, mock_ai_model):
        """Test successful update of AI model"""
        # Arrange
        encoded_uuid = "encoded-model-uuid"
        update_data = {
            "model_name": "UpdatedModel",
            "capability": "Updated capability"
        }
        
        updated_model = mock_ai_model
        updated_model.to_dict.return_value = {
            **mock_ai_model.to_dict(),
            "model_name": "UpdatedModel",
            "capability": "Updated capability"
        }
        
        with patch('app.routes.v1.ai_model_routes.AiModelService') as mock_service_class:
            mock_service = Mock()
            mock_service.update_model.return_value = {
                "success": True,
                "data": updated_model.to_dict(),
                "message": "AI model 'UpdatedModel' updated successfully"
            }
            mock_service_class.return_value = mock_service

            # Act
            response = client.put(
                f"/v1/ai-models/{encoded_uuid}",
                json=update_data,
                headers={"Authorization": "Bearer test_token"}
            )

            # Assert
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert data["data"]["model_name"] == "UpdatedModel"

    def test_delete_ai_model_success(self, mock_auth_service):
        """Test successful deletion of AI model"""
        # Arrange
        encoded_uuid = "encoded-model-uuid"
        
        with patch('app.routes.v1.ai_model_routes.AiModelService') as mock_service_class:
            mock_service = Mock()
            mock_service.delete_model.return_value = {
                "success": True,
                "message": "AI model 'TestModel' deleted successfully"
            }
            mock_service_class.return_value = mock_service

            # Act
            response = client.delete(
                f"/v1/ai-models/{encoded_uuid}",
                headers={"Authorization": "Bearer test_token"}
            )

            # Assert
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert "message" in data

    def test_api_error_response_format(self, mock_auth_service):
        """Test API returns proper error response format"""
        # Arrange
        provider_data = {
            "name": "TestProvider",
            "api_key": ""  # Empty API key should cause error
        }
        
        with patch('app.routes.v1.ai_service_provider_routes.AiServiceProviderService') as mock_service_class:
            mock_service = Mock()
            mock_service.create_service_provider.return_value = {
                "success": False,
                "error": {
                    "type": "AI_SERVICE_PROVIDER_API_KEY_REQUIRED",
                    "message": "API key is required for AI service provider",
                    "status_code": 400,
                    "error_id": "AI_SERVICE_PROVIDER_CREATE_001"
                }
            }
            mock_service_class.return_value = mock_service

            # Act
            response = client.post(
                "/v1/ai-service-providers",
                json=provider_data,
                headers={"Authorization": "Bearer test_token"}
            )

            # Assert
            assert response.status_code == 400
            data = response.json()
            assert data["success"] is False
            assert data["error"]["type"] == "AI_SERVICE_PROVIDER_API_KEY_REQUIRED"
            assert data["error"]["message"] == "API key is required for AI service provider"
            assert data["error"]["status_code"] == 400
            assert data["error"]["error_id"] == "AI_SERVICE_PROVIDER_CREATE_001"
