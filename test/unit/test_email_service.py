import pytest
from unittest.mock import Mock, patch
from app.services.email_service import EmailService
from app.core.config import settings

class TestEmailService:
    
    def setup_method(self):
        """Setup method to initialize email service for each test"""
        self.email_service = EmailService()
    
    @patch('app.services.email_service.SendGridAPIClient')
    def test_send_email_success(self, mock_sendgrid_client):
        """Test successful email sending"""
        # Mock the SendGrid client
        mock_client_instance = Mock()
        mock_response = Mock()
        mock_response.status_code = 202
        mock_client_instance.send.return_value = mock_response
        mock_sendgrid_client.return_value = mock_client_instance
        
        # Test data
        to_email = "test@example.com"
        subject = "Test Subject"
        message = "<h1>Test Message</h1>"
        
        # Send email
        result = self.email_service.send_email(to_email, subject, message)
        
        # Assertions
        assert result is True
        mock_client_instance.send.assert_called_once()
        
        # Verify the mail object was created correctly
        call_args = mock_client_instance.send.call_args[0][0]
        assert call_args.from_email == self.email_service.from_email
        assert call_args.to_emails == to_email
        assert call_args.subject == subject
        assert call_args.html_content == message
    
    @patch('app.services.email_service.SendGridAPIClient')
    def test_send_plain_text_email_success(self, mock_sendgrid_client):
        """Test successful plain text email sending"""
        # Mock the SendGrid client
        mock_client_instance = Mock()
        mock_response = Mock()
        mock_response.status_code = 200
        mock_client_instance.send.return_value = mock_response
        mock_sendgrid_client.return_value = mock_client_instance
        
        # Test data
        to_email = "test@example.com"
        subject = "Test Subject"
        message = "Test Message"
        
        # Send email
        result = self.email_service.send_plain_text_email(to_email, subject, message)
        
        # Assertions
        assert result is True
        mock_client_instance.send.assert_called_once()
        
        # Verify the mail object was created correctly
        call_args = mock_client_instance.send.call_args[0][0]
        assert call_args.from_email == self.email_service.from_email
        assert call_args.to_emails == to_email
        assert call_args.subject == subject
        assert call_args.plain_text_content == message
    
    @patch('app.services.email_service.SendGridAPIClient')
    def test_send_email_failure(self, mock_sendgrid_client):
        """Test email sending failure"""
        # Mock the SendGrid client to return error status
        mock_client_instance = Mock()
        mock_response = Mock()
        mock_response.status_code = 400
        mock_client_instance.send.return_value = mock_response
        mock_sendgrid_client.return_value = mock_client_instance
        
        # Test data
        to_email = "test@example.com"
        subject = "Test Subject"
        message = "Test Message"
        
        # Send email
        result = self.email_service.send_email(to_email, subject, message)
        
        # Assertions
        assert result is False
    
    @patch('app.services.email_service.SendGridAPIClient')
    def test_send_email_exception(self, mock_sendgrid_client):
        """Test email sending with exception"""
        # Mock the SendGrid client to raise exception
        mock_client_instance = Mock()
        mock_client_instance.send.side_effect = Exception("SendGrid API error")
        mock_sendgrid_client.return_value = mock_client_instance
        
        # Test data
        to_email = "test@example.com"
        subject = "Test Subject"
        message = "Test Message"
        
        # Send email
        result = self.email_service.send_email(to_email, subject, message)
        
        # Assertions
        assert result is False
    
    def test_email_service_initialization(self):
        """Test email service initialization"""
        assert self.email_service.sendgrid_client is not None
        assert self.email_service.from_email == "noreply@midora.ai" 