import pytest
from unittest.mock import Mock, patch
from sqlalchemy.orm import Session
from app.services.marketing_email_service import MarketingEmailService
from app.schemas.marketing_email import MarketingEmailCreate, MarketingEmailResponse
from app.models.marketing_email import MarketingEmail
from app.constants.error_types import (
    ERROR_MARKETING_EMAIL_ALREADY_EXISTS,
    ERROR_MARKETING_EMAIL_CREATION_FAILED
)
from datetime import datetime
import uuid

class TestMarketingEmailService:
    """
    Unit tests for MarketingEmailService.
    """
    
    @pytest.fixture
    def mock_db(self):
        """
        Mock database session.
        """
        return Mock(spec=Session)
    
    @pytest.fixture
    def mock_repository(self):
        """
        Mock marketing email repository.
        """
        return Mock()
    
    @pytest.fixture
    def service(self, mock_db, mock_repository):
        """
        MarketingEmailService instance with mocked dependencies.
        """
        with patch('app.services.marketing_email_service.MarketingEmailRepository', return_value=mock_repository):
            service = MarketingEmailService(mock_db)
            return service
    
    @pytest.fixture
    def sample_marketing_email_data(self):
        """
        Sample marketing email creation data.
        """
        return MarketingEmailCreate(
            email="test@example.com",
            source="landing_page",
            notes="Test email from landing page"
        )
    
    @pytest.fixture
    def sample_marketing_email_model(self):
        """
        Sample marketing email model instance.
        """
        marketing_email = MarketingEmail(
            email="test@example.com",
            source="landing_page",
            notes="Test email from landing page"
        )
        marketing_email.id = 1
        marketing_email.uuid = str(uuid.uuid4())
        marketing_email.is_active = True
        marketing_email.created_at = datetime.now()
        marketing_email.updated_at = datetime.now()
        return marketing_email

    def test_create_marketing_email_success(self, service, mock_repository, sample_marketing_email_data, sample_marketing_email_model):
        """
        Test successful creation of marketing email.
        """
        # Arrange
        mock_repository.get_marketing_email_by_email.return_value = None
        mock_repository.create_marketing_email.return_value = sample_marketing_email_model
        
        # Act
        result = service.create_marketing_email(sample_marketing_email_data)
        
        # Assert
        assert result["success"] == True
        assert result["message"] == "Marketing email saved successfully"
        assert result["data"]["email"] == "test@example.com"
        assert result["data"]["source"] == "landing_page"
        assert result["data"]["notes"] == "Test email from landing page"
        
        # Verify repository calls
        mock_repository.get_marketing_email_by_email.assert_called_once_with("test@example.com")
        mock_repository.create_marketing_email.assert_called_once_with(sample_marketing_email_data)

    def test_create_marketing_email_duplicate_email(self, service, mock_repository, sample_marketing_email_data, sample_marketing_email_model):
        """
        Test creation with duplicate email.
        """
        # Arrange
        mock_repository.get_marketing_email_by_email.return_value = sample_marketing_email_model
        
        # Act
        result = service.create_marketing_email(sample_marketing_email_data)
        
        # Assert
        assert result["success"] == False
        assert result["error"]["type"] == ERROR_MARKETING_EMAIL_ALREADY_EXISTS
        assert "already registered for marketing updates" in result["error"]["message"]
        assert result["error"]["status_code"] == 400
        
        # Verify repository calls
        mock_repository.get_marketing_email_by_email.assert_called_once_with("test@example.com")
        mock_repository.create_marketing_email.assert_not_called()

    def test_create_marketing_email_database_error(self, service, mock_repository, sample_marketing_email_data):
        """
        Test creation when database error occurs.
        """
        # Arrange
        mock_repository.get_marketing_email_by_email.return_value = None
        mock_repository.create_marketing_email.side_effect = Exception("Database connection error")
        
        # Act
        result = service.create_marketing_email(sample_marketing_email_data)
        
        # Assert
        assert result["success"] == False
        assert result["error"]["type"] == ERROR_MARKETING_EMAIL_CREATION_FAILED
        assert "Failed to create marketing email" in result["error"]["message"]
        assert result["error"]["status_code"] == 500
        
        # Verify repository calls
        mock_repository.get_marketing_email_by_email.assert_called_once_with("test@example.com")
        mock_repository.create_marketing_email.assert_called_once_with(sample_marketing_email_data)

    def test_create_marketing_email_minimal_data(self, service, mock_repository, sample_marketing_email_model):
        """
        Test creation with minimal required data.
        """
        # Arrange
        minimal_data = MarketingEmailCreate(email="minimal@example.com")
        minimal_model = MarketingEmail(email="minimal@example.com")
        minimal_model.id = 2
        minimal_model.uuid = str(uuid.uuid4())
        minimal_model.is_active = True
        minimal_model.created_at = datetime.now()
        minimal_model.updated_at = datetime.now()
        
        mock_repository.get_marketing_email_by_email.return_value = None
        mock_repository.create_marketing_email.return_value = minimal_model
        
        # Act
        result = service.create_marketing_email(minimal_data)
        
        # Assert
        assert result["success"] == True
        assert result["message"] == "Marketing email saved successfully"
        assert result["data"]["email"] == "minimal@example.com"
        assert result["data"]["source"] is None
        assert result["data"]["notes"] is None
        
        # Verify repository calls
        mock_repository.get_marketing_email_by_email.assert_called_once_with("minimal@example.com")
        mock_repository.create_marketing_email.assert_called_once_with(minimal_data)

    def test_create_marketing_email_with_source_only(self, service, mock_repository, sample_marketing_email_model):
        """
        Test creation with source but no notes.
        """
        # Arrange
        source_data = MarketingEmailCreate(
            email="source@example.com",
            source="social_media"
        )
        source_model = MarketingEmail(
            email="source@example.com",
            source="social_media"
        )
        source_model.id = 3
        source_model.uuid = str(uuid.uuid4())
        source_model.is_active = True
        source_model.created_at = datetime.now()
        source_model.updated_at = datetime.now()
        
        mock_repository.get_marketing_email_by_email.return_value = None
        mock_repository.create_marketing_email.return_value = source_model
        
        # Act
        result = service.create_marketing_email(source_data)
        
        # Assert
        assert result["success"] == True
        assert result["message"] == "Marketing email saved successfully"
        assert result["data"]["email"] == "source@example.com"
        assert result["data"]["source"] == "social_media"
        assert result["data"]["notes"] is None
        
        # Verify repository calls
        mock_repository.get_marketing_email_by_email.assert_called_once_with("source@example.com")
        mock_repository.create_marketing_email.assert_called_once_with(source_data)

    def test_create_marketing_email_with_notes_only(self, service, mock_repository, sample_marketing_email_model):
        """
        Test creation with notes but no source.
        """
        # Arrange
        notes_data = MarketingEmailCreate(
            email="notes@example.com",
            notes="User interested in premium features"
        )
        notes_model = MarketingEmail(
            email="notes@example.com",
            notes="User interested in premium features"
        )
        notes_model.id = 4
        notes_model.uuid = str(uuid.uuid4())
        notes_model.is_active = True
        notes_model.created_at = datetime.now()
        notes_model.updated_at = datetime.now()
        
        mock_repository.get_marketing_email_by_email.return_value = None
        mock_repository.create_marketing_email.return_value = notes_model
        
        # Act
        result = service.create_marketing_email(notes_data)
        
        # Assert
        assert result["success"] == True
        assert result["message"] == "Marketing email saved successfully"
        assert result["data"]["email"] == "notes@example.com"
        assert result["data"]["source"] is None
        assert result["data"]["notes"] == "User interested in premium features"
        
        # Verify repository calls
        mock_repository.get_marketing_email_by_email.assert_called_once_with("notes@example.com")
        mock_repository.create_marketing_email.assert_called_once_with(notes_data)
