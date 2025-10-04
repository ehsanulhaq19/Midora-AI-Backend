"""
Feature tests for AI Service Provider Management API
Tests the updated APIs that are accessible by all authenticated users
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch
from app.main import app
from app.models.ai_service_provider import AiServiceProvider
from app.models.ai_model import AiModel
from app.services.auth_service import AuthService
from app.services.ai_service_provider_service import AiServiceProviderService
from app.services.ai_model_service import AiModelService
from app.schemas.ai_service_provider import AiServiceProviderResponse
from app.schemas.ai_model import AiModelResponse

client = TestClient(app)


class TestAiServiceProviderManagementAPI:
    """Feature tests for AI Service Provider Management API endpoints"""

    @pytest.fixture
    def mock_authenticated_user(self):
        """Mock authenticated user for authentication"""
        return {
            "id": 1,
            "uuid": "encoded-user-uuid",
            "email": "user@example.com",
            "username": "testuser",
            "user_type": "user",
            "is_active": True,
            "is_verified": True,
            "roles": ["user"]
        }

    @pytest.fixture
    def mock_admin_user(self):
        """Mock admin user for authentication"""
        return {
            "id": 2,
            "uuid": "encoded-admin-uuid",
            "email": "admin@example.com",
            "username": "admin",
            "user_type": "admin",
            "is_active": True,
            "is_verified": True,
            "roles": ["admin"]
        }

    @pytest.fixture
    def mock_auth_service_authenticated(self, mock_authenticated_user):
        """Mock auth service that returns authenticated user"""
        with patch('app.routes.v1.ai_service_provider_routes.AuthService') as mock_auth_class:
            mock_auth = Mock(spec=AuthService)
            mock_auth.require_authenticated_user.return_value = mock_authenticated_user
            mock_auth_class.return_value = mock_auth
            yield mock_auth

    @pytest.fixture
    def mock_auth_service_admin(self, mock_admin_user):
        """Mock auth service that returns admin user"""
        with patch('app.routes.v1.ai_service_provider_routes.AuthService') as mock_auth_class:
            mock_auth = Mock(spec=AuthService)
            mock_auth.require_authenticated_user.return_value = mock_admin_user
            mock_auth_class.return_value = mock_auth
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
            "id": 1,
            "uuid": "encoded-provider-uuid",
            "name": "TestProvider",
            "api_key": "test_api_key",
            "created_at": "2024-01-01T00:00:00",
            "updated_at": "2024-01-01T00:00:00"
        }
        provider.model_dump.return_value = {
            "id": 1,
            "uuid": "encoded-provider-uuid",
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

    @pytest.fixture
    def mock_service_provider_service_success(self, mock_ai_service_provider):
        """Mock AI service provider service with successful responses"""
        with patch('app.routes.v1.ai_service_provider_routes.AiServiceProviderService') as mock_service_class:
            mock_service = Mock(spec=AiServiceProviderService)
            
            # Mock get_all_service_providers
            mock_service.get_all_service_providers.return_value = {
                "success": True,
                "data": [AiServiceProviderResponse(**mock_ai_service_provider.to_dict())]
            }
            
            # Mock get_service_provider_by_uuid
            mock_service.get_service_provider_by_uuid.return_value = {
                "success": True,
                "data": AiServiceProviderResponse(**mock_ai_service_provider.to_dict())
            }
            
            mock_service_class.return_value = mock_service
            yield mock_service

    @pytest.fixture
    def mock_ai_model_service_success(self, mock_ai_model):
        """Mock AI model service with successful responses"""
        with patch('app.routes.v1.ai_service_provider_routes.AiModelService') as mock_service_class:
            mock_service = Mock(spec=AiModelService)
            
            # Mock get_active_models_by_service_provider_uuid
            mock_service.get_active_models_by_service_provider_uuid.return_value = {
                "success": True,
                "data": [mock_ai_model]
            }
            
            mock_service_class.return_value = mock_service
            yield mock_service

    def test_get_all_service_providers_success(self, mock_auth_service_authenticated, mock_service_provider_service_success):
        """Test successful retrieval of all service providers by authenticated user"""
        response = client.get("/api/v1/ai-service-providers", headers={"Authorization": "Bearer test-token"})
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "data" in data
        assert isinstance(data["data"], list)
        assert len(data["data"]) == 1
        assert data["data"][0]["name"] == "TestProvider"

    def test_get_all_service_providers_admin_access(self, mock_auth_service_admin, mock_service_provider_service_success):
        """Test successful retrieval of all service providers by admin user"""
        response = client.get("/api/v1/ai-service-providers", headers={"Authorization": "Bearer admin-token"})
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "data" in data
        assert isinstance(data["data"], list)

    def test_get_all_service_providers_unauthenticated(self):
        """Test that unauthenticated users cannot access service providers"""
        with patch('app.routes.v1.ai_service_provider_routes.AuthService') as mock_auth_class:
            mock_auth = Mock(spec=AuthService)
            mock_auth.require_authenticated_user.return_value = None
            mock_auth_class.return_value = mock_auth
            
            response = client.get("/api/v1/ai-service-providers", headers={"Authorization": "Bearer invalid-token"})
            
            assert response.status_code == 403
            data = response.json()
            assert data["success"] is False
            assert data["error"]["type"] == "UNAUTHORIZED"

    def test_get_service_provider_by_uuid_success(self, mock_auth_service_authenticated, mock_service_provider_service_success):
        """Test successful retrieval of service provider by UUID"""
        provider_uuid = "encoded-provider-uuid"
        response = client.get(f"/api/v1/ai-service-providers/{provider_uuid}", headers={"Authorization": "Bearer test-token"})
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "data" in data
        assert data["data"]["name"] == "TestProvider"
        assert data["data"]["uuid"] == "encoded-provider-uuid"

    def test_get_service_provider_by_uuid_not_found(self, mock_auth_service_authenticated):
        """Test service provider not found by UUID"""
        with patch('app.routes.v1.ai_service_provider_routes.AiServiceProviderService') as mock_service_class:
            mock_service = Mock(spec=AiServiceProviderService)
            mock_service.get_service_provider_by_uuid.return_value = {
                "success": False,
                "error": {
                    "error_type": "AI_SERVICE_PROVIDER_NOT_FOUND",
                    "message": "AI service provider not found"
                }
            }
            mock_service_class.return_value = mock_service
            
            provider_uuid = "non-existent-uuid"
            response = client.get(f"/api/v1/ai-service-providers/{provider_uuid}", headers={"Authorization": "Bearer test-token"})
            
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is False
            assert data["error_type"] == "AI_SERVICE_PROVIDER_NOT_FOUND"

    def test_get_service_providers_with_active_models_success(self, mock_auth_service_authenticated, mock_service_provider_service_success, mock_ai_model_service_success):
        """Test successful retrieval of service providers with active models"""
        response = client.get("/api/v1/ai-service-providers/with-active-models", headers={"Authorization": "Bearer test-token"})
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "data" in data
        assert "providers" in data["data"]
        assert "count" in data["data"]
        assert len(data["data"]["providers"]) == 1
        assert data["data"]["providers"][0]["name"] == "TestProvider"
        assert "active_models" in data["data"]["providers"][0]
        assert "active_models_count" in data["data"]["providers"][0]

    def test_get_service_providers_with_active_models_unauthenticated(self):
        """Test that unauthenticated users cannot access service providers with active models"""
        with patch('app.routes.v1.ai_service_provider_routes.AuthService') as mock_auth_class:
            mock_auth = Mock(spec=AuthService)
            mock_auth.require_authenticated_user.return_value = None
            mock_auth_class.return_value = mock_auth
            
            response = client.get("/api/v1/ai-service-providers/with-active-models", headers={"Authorization": "Bearer invalid-token"})
            
            assert response.status_code == 403
            data = response.json()
            assert data["success"] is False
            assert data["error"]["type"] == "UNAUTHORIZED"

    def test_service_provider_api_error_handling(self, mock_auth_service_authenticated):
        """Test error handling when service provider service fails"""
        with patch('app.routes.v1.ai_service_provider_routes.AiServiceProviderService') as mock_service_class:
            mock_service = Mock(spec=AiServiceProviderService)
            mock_service.get_all_service_providers.return_value = {
                "success": False,
                "error": {
                    "error_type": "INTERNAL_SERVER_ERROR",
                    "message": "Database connection failed"
                }
            }
            mock_service_class.return_value = mock_service
            
            response = client.get("/api/v1/ai-service-providers", headers={"Authorization": "Bearer test-token"})
            
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is False
            assert data["error_type"] == "INTERNAL_SERVER_ERROR"


class TestAiModelsAPI:
    """Feature tests for AI Models API endpoints"""

    @pytest.fixture
    def mock_authenticated_user(self):
        """Mock authenticated user for authentication"""
        return {
            "id": 1,
            "uuid": "encoded-user-uuid",
            "email": "user@example.com",
            "username": "testuser",
            "user_type": "user",
            "is_active": True,
            "is_verified": True,
            "roles": ["user"]
        }

    @pytest.fixture
    def mock_auth_service_authenticated(self, mock_authenticated_user):
        """Mock auth service that returns authenticated user"""
        with patch('app.routes.v1.ai_model_routes.AuthService') as mock_auth_class:
            mock_auth = Mock(spec=AuthService)
            mock_auth.require_authenticated_user.return_value = mock_authenticated_user
            mock_auth_class.return_value = mock_auth
            yield mock_auth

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

    @pytest.fixture
    def mock_ai_service_provider(self):
        """Mock AI service provider"""
        provider = Mock(spec=AiServiceProvider)
        provider.id = 1
        provider.uuid = "test-provider-uuid"
        provider.name = "TestProvider"
        provider.api_key = "test_api_key"
        provider.to_dict.return_value = {
            "id": 1,
            "uuid": "encoded-provider-uuid",
            "name": "TestProvider",
            "api_key": "test_api_key",
            "created_at": "2024-01-01T00:00:00",
            "updated_at": "2024-01-01T00:00:00"
        }
        provider.model_dump.return_value = {
            "id": 1,
            "uuid": "encoded-provider-uuid",
            "name": "TestProvider",
            "api_key": "test_api_key",
            "created_at": "2024-01-01T00:00:00",
            "updated_at": "2024-01-01T00:00:00"
        }
        return provider

    @pytest.fixture
    def mock_services_success(self, mock_ai_model, mock_ai_service_provider):
        """Mock both AI model and service provider services with successful responses"""
        with patch('app.routes.v1.ai_model_routes.AiModelService') as mock_model_service_class, \
             patch('app.routes.v1.ai_model_routes.AiServiceProviderService') as mock_provider_service_class:
            
            # Mock AI Model Service
            mock_model_service = Mock(spec=AiModelService)
            mock_model_service.get_active_models_by_service_provider_uuid.return_value = {
                "success": True,
                "data": [mock_ai_model]
            }
            
            # Mock AI Service Provider Service
            mock_provider_service = Mock(spec=AiServiceProviderService)
            mock_provider_service.get_all_service_providers.return_value = {
                "success": True,
                "data": [mock_ai_service_provider]
            }
            
            mock_model_service_class.return_value = mock_model_service
            mock_provider_service_class.return_value = mock_provider_service
            
            yield {
                "model_service": mock_model_service,
                "provider_service": mock_provider_service
            }

    def test_get_active_service_providers_with_models_success(self, mock_auth_service_authenticated, mock_services_success):
        """Test successful retrieval of active service providers with their models"""
        response = client.get("/api/v1/ai-models/active-providers-with-models", headers={"Authorization": "Bearer test-token"})
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "data" in data
        assert "providers" in data["data"]
        assert "count" in data["data"]
        assert len(data["data"]["providers"]) == 1
        assert data["data"]["providers"][0]["name"] == "TestProvider"
        assert "active_models" in data["data"]["providers"][0]
        assert "active_models_count" in data["data"]["providers"][0]

    def test_get_active_service_providers_with_models_unauthenticated(self):
        """Test that unauthenticated users cannot access active service providers with models"""
        with patch('app.routes.v1.ai_model_routes.AuthService') as mock_auth_class:
            mock_auth = Mock(spec=AuthService)
            mock_auth.require_authenticated_user.return_value = None
            mock_auth_class.return_value = mock_auth
            
            response = client.get("/api/v1/ai-models/active-providers-with-models", headers={"Authorization": "Bearer invalid-token"})
            
            assert response.status_code == 403
            data = response.json()
            assert data["success"] is False
            assert data["error"]["type"] == "UNAUTHORIZED"

    def test_active_providers_with_models_service_error_handling(self, mock_auth_service_authenticated):
        """Test error handling when service provider service fails"""
        with patch('app.routes.v1.ai_model_routes.AiServiceProviderService') as mock_service_class:
            mock_service = Mock(spec=AiServiceProviderService)
            mock_service.get_all_service_providers.return_value = {
                "success": False,
                "error": {
                    "error_type": "INTERNAL_SERVER_ERROR",
                    "message": "Database connection failed"
                }
            }
            mock_service_class.return_value = mock_service
            
            response = client.get("/api/v1/ai-models/active-providers-with-models", headers={"Authorization": "Bearer test-token"})
            
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is False
            assert data["error_type"] == "INTERNAL_SERVER_ERROR"
