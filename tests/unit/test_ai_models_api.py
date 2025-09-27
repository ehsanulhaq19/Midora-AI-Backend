"""
Unit tests for AI Models API
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
from app.main import app
from app.constants.model_constants import ALL_MODELS

client = TestClient(app)

@pytest.fixture
def mock_auth():
    """Mock authentication for tests"""
    with patch('app.services.auth_service.AuthService.get_current_user') as mock_auth:
        mock_auth.return_value = {
            "id": 1,
            "email": "test@example.com",
            "first_name": "Test",
            "last_name": "User"
        }
        yield mock_auth

@pytest.fixture
def mock_db():
    """Mock database session"""
    with patch('app.core.database.get_db') as mock_db:
        mock_session = MagicMock()
        mock_db.return_value = mock_session
        yield mock_session

class TestAIModelsAPI:
    """Test cases for AI Models API endpoints"""

    def test_get_ai_models_success(self, mock_auth, mock_db):
        """Test successful retrieval of AI models"""
        response = client.get(
            "/api/v1/ai/models",
            headers={"Authorization": "Bearer test-token"}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] is True
        assert "data" in data
        assert isinstance(data["data"], list)
        
        # Check that all providers are included
        providers = set(model["provider_name"] for model in data["data"])
        expected_providers = {"OpenAI", "Gemini", "Claude", "DeepSeek"}
        assert providers == expected_providers
        
        # Check model structure
        for model in data["data"]:
            assert "model_name" in model
            assert "technical_name" in model
            assert "provider_name" in model
            assert "image_path" in model
            assert "capability" in model
            assert "input_cost_per_million" in model
            assert "output_cost_per_million" in model
            assert "generation_category" in model

    def test_get_ai_models_by_provider_success(self, mock_auth, mock_db):
        """Test successful retrieval of AI models by provider"""
        response = client.get(
            "/api/v1/ai/models/OpenAI",
            headers={"Authorization": "Bearer test-token"}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] is True
        assert "data" in data
        assert isinstance(data["data"], list)
        
        # Check that all models are from OpenAI
        for model in data["data"]:
            assert model["provider_name"] == "OpenAI"

    def test_get_ai_models_invalid_provider(self, mock_auth, mock_db):
        """Test error handling for invalid provider"""
        response = client.get(
            "/api/v1/ai/models/InvalidProvider",
            headers={"Authorization": "Bearer test-token"}
        )
        
        assert response.status_code == 400
        data = response.json()
        
        assert data["success"] is False
        assert "error_type" in data
        assert "error_message" in data

    def test_get_ai_models_unauthorized(self, mock_db):
        """Test unauthorized access"""
        with patch('app.services.auth_service.AuthService.get_current_user') as mock_auth:
            mock_auth.return_value = None
            
            response = client.get(
                "/api/v1/ai/models",
                headers={"Authorization": "Bearer invalid-token"}
            )
            
            assert response.status_code == 401
            data = response.json()
            
            assert data["success"] is False
            assert "error_type" in data
            assert "error_message" in data

    def test_get_ai_models_no_token(self, mock_db):
        """Test request without authorization token"""
        response = client.get("/api/v1/ai/models")
        
        assert response.status_code == 403

    def test_model_data_structure(self, mock_auth, mock_db):
        """Test that model data has correct structure and values"""
        response = client.get(
            "/api/v1/ai/models",
            headers={"Authorization": "Bearer test-token"}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Find a specific model to test
        gpt4o_model = next(
            (model for model in data["data"] if model["model_name"] == "GPT-4o"),
            None
        )
        
        assert gpt4o_model is not None
        assert gpt4o_model["technical_name"] == "gpt-4o"
        assert gpt4o_model["provider_name"] == "OpenAI"
        assert gpt4o_model["image_path"] == "/images/providers/openai.png"
        assert gpt4o_model["input_cost_per_million"] == 5.00
        assert gpt4o_model["output_cost_per_million"] == 15.00
        assert "text" in gpt4o_model["generation_category"]

    def test_all_providers_have_models(self, mock_auth, mock_db):
        """Test that all expected providers have models"""
        response = client.get(
            "/api/v1/ai/models",
            headers={"Authorization": "Bearer test-token"}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        providers = set(model["provider_name"] for model in data["data"])
        
        # Check that we have models from all expected providers
        expected_providers = set(ALL_MODELS.keys())
        assert providers == expected_providers
        
        # Check that each provider has at least one model
        for provider in expected_providers:
            provider_models = [m for m in data["data"] if m["provider_name"] == provider]
            assert len(provider_models) > 0, f"Provider {provider} has no models"

    def test_model_costs_are_positive(self, mock_auth, mock_db):
        """Test that all model costs are positive numbers"""
        response = client.get(
            "/api/v1/ai/models",
            headers={"Authorization": "Bearer test-token"}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        for model in data["data"]:
            assert model["input_cost_per_million"] >= 0
            assert model["output_cost_per_million"] >= 0

    def test_model_categories_are_valid(self, mock_auth, mock_db):
        """Test that all models have valid generation categories"""
        response = client.get(
            "/api/v1/ai/models",
            headers={"Authorization": "Bearer test-token"}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        valid_categories = ["text", "image", "code", "audio", "video"]
        
        for model in data["data"]:
            assert isinstance(model["generation_category"], list)
            assert len(model["generation_category"]) > 0
            for category in model["generation_category"]:
                assert category in valid_categories
