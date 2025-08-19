from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, Email, To, Content
from app.core.config import settings
from typing import Optional
import logging

logger = logging.getLogger(__name__)

class EmailService:
    def __init__(self):
        self.sendgrid_client = SendGridAPIClient(api_key=settings.sendgrid_api_key)
        self.from_email = "noreply@midora.ai"  # You can make this configurable
    
    def send_email(
        self, 
        to_email: str, 
        subject: str, 
        message: str, 
        from_email: Optional[str] = None
    ) -> bool:
        """
        Send an email using SendGrid
        
        Args:
            to_email: Recipient email address
            subject: Email subject
            message: Email message content (HTML or plain text)
            from_email: Sender email address (optional, uses default if not provided)
            
        Returns:
            bool: True if email sent successfully, False otherwise
        """
        try:
            # Create email message
            from_address = from_email or self.from_email
            mail = Mail(
                from_email=from_address,
                to_emails=to_email,
                subject=subject,
                html_content=message
            )
            
            # Send email
            response = self.sendgrid_client.send(mail)
            
            # Check if email was sent successfully
            if response.status_code in [200, 201, 202]:
                logger.info(f"Email sent successfully to {to_email}")
                return True
            else:
                logger.error(f"Failed to send email to {to_email}. Status code: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"Error sending email to {to_email}: {str(e)}")
            return False
    
    def send_plain_text_email(
        self, 
        to_email: str, 
        subject: str, 
        message: str, 
        from_email: Optional[str] = None
    ) -> bool:
        """
        Send a plain text email using SendGrid
        
        Args:
            to_email: Recipient email address
            subject: Email subject
            message: Plain text email message
            from_email: Sender email address (optional, uses default if not provided)
            
        Returns:
            bool: True if email sent successfully, False otherwise
        """
        try:
            # Create email message
            from_address = from_email or self.from_email
            mail = Mail(
                from_email=from_address,
                to_emails=to_email,
                subject=subject,
                plain_text_content=message
            )
            
            # Send email
            response = self.sendgrid_client.send(mail)
            
            # Check if email was sent successfully
            if response.status_code in [200, 201, 202]:
                logger.info(f"Plain text email sent successfully to {to_email}")
                return True
            else:
                logger.error(f"Failed to send plain text email to {to_email}. Status code: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"Error sending plain text email to {to_email}: {str(e)}")
            return False 