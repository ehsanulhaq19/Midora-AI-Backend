import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app.main import app
from app.core.database import get_db
from app.models.marketing_email import MarketingEmail
from datetime import datetime
import uuid

client = TestClient(app)

class TestMarketingEmailAPI:
    """
    Feature tests for Marketing Email API endpoints.
    """
    
    @pytest.fixture
    def db_session(self):
        """
        Database session for testing.
        """
        # This would be replaced with actual test database session
        return None
    
    @pytest.fixture
    def sample_marketing_email_data(self):
        """
        Sample marketing email data for testing.
        """
        return {
            "email": "test@example.com",
            "source": "landing_page",
            "notes": "Test email from landing page"
        }

    def test_create_marketing_email_success(self, sample_marketing_email_data):
        """
        Test successful creation of marketing email (public endpoint).
        """
        # Act
        response = client.post("/marketing-emails/", json=sample_marketing_email_data)
        
        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "Marketing email saved successfully"
        assert data["email"] == "test@example.com"

    def test_create_marketing_email_invalid_email(self):
        """
        Test marketing email creation with invalid email format.
        """
        # Arrange
        invalid_data = {
            "email": "invalid-email",
            "source": "landing_page"
        }
        
        # Act
        response = client.post("/marketing-emails/", json=invalid_data)
        
        # Assert
        assert response.status_code == 422  # Validation error

    def test_create_marketing_email_missing_required_field(self):
        """
        Test marketing email creation with missing required field.
        """
        # Arrange
        incomplete_data = {
            "source": "landing_page"
        }
        
        # Act
        response = client.post("/marketing-emails/", json=incomplete_data)
        
        # Assert
        assert response.status_code == 422  # Validation error

    def test_create_marketing_email_duplicate_email(self, sample_marketing_email_data):
        """
        Test marketing email creation with duplicate email.
        """
        # Arrange - Create first email
        client.post("/marketing-emails/", json=sample_marketing_email_data)
        
        # Act - Try to create duplicate
        response = client.post("/marketing-emails/", json=sample_marketing_email_data)
        
        # Assert
        assert response.status_code == 400
        data = response.json()
        assert data["success"] == False
        assert data["error"]["type"] == "MARKETING_EMAIL_ALREADY_EXISTS"

    def test_create_marketing_email_minimal_data(self):
        """
        Test marketing email creation with minimal required data.
        """
        # Arrange
        minimal_data = {
            "email": "minimal@example.com"
        }
        
        # Act
        response = client.post("/marketing-emails/", json=minimal_data)
        
        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "Marketing email saved successfully"
        assert data["email"] == "minimal@example.com"

    def test_create_marketing_email_with_source(self):
        """
        Test marketing email creation with source tracking.
        """
        # Arrange
        data_with_source = {
            "email": "source@example.com",
            "source": "social_media"
        }
        
        # Act
        response = client.post("/marketing-emails/", json=data_with_source)
        
        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "Marketing email saved successfully"
        assert data["email"] == "source@example.com"

    def test_create_marketing_email_with_notes(self):
        """
        Test marketing email creation with notes.
        """
        # Arrange
        data_with_notes = {
            "email": "notes@example.com",
            "source": "landing_page",
            "notes": "User interested in premium features"
        }
        
        # Act
        response = client.post("/marketing-emails/", json=data_with_notes)
        
        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "Marketing email saved successfully"
        assert data["email"] == "notes@example.com"

    def test_create_marketing_email_empty_strings(self):
        """
        Test marketing email creation with empty string values.
        """
        # Arrange
        data_with_empty = {
            "email": "empty@example.com",
            "source": "",
            "notes": ""
        }
        
        # Act
        response = client.post("/marketing-emails/", json=data_with_empty)
        
        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "Marketing email saved successfully"
        assert data["email"] == "empty@example.com"

    def test_create_marketing_email_special_characters(self):
        """
        Test marketing email creation with special characters in notes.
        """
        # Arrange
        data_with_special = {
            "email": "special@example.com",
            "source": "landing_page",
            "notes": "User with special chars: !@#$%^&*()_+-=[]{}|;':\",./<>?"
        }
        
        # Act
        response = client.post("/marketing-emails/", json=data_with_special)
        
        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "Marketing email saved successfully"
        assert data["email"] == "special@example.com"

    def test_create_marketing_email_long_values(self):
        """
        Test marketing email creation with long values.
        """
        # Arrange
        long_notes = "A" * 1000  # Very long notes
        data_with_long = {
            "email": "long@example.com",
            "source": "very_long_source_name_that_might_be_used_in_some_scenarios",
            "notes": long_notes
        }
        
        # Act
        response = client.post("/marketing-emails/", json=data_with_long)
        
        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "Marketing email saved successfully"
        assert data["email"] == "long@example.com"
