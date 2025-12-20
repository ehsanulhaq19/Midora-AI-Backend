from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, Email, To, Content
from app.core.config import settings
from typing import Optional
from sqlalchemy.orm import Session
import logging
import json

logger = logging.getLogger(__name__)

class EmailService:
    def __init__(self, db: Optional[Session] = None):
        """
        Initialize EmailService with optional database session for logging.
        
        Args:
            db: Optional SQLAlchemy database session for email logging
        """
        self.sendgrid_client = SendGridAPIClient(api_key=settings.sendgrid_api_key)
        self.from_email = "noreply@midora.ai"
        self.db = db
    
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
        from_address = from_email or self.from_email
        email_log_id = None
        
        if self.db:
            try:
                from app.repositories.email_log_repository import EmailLogRepository
                from app.schemas.email_log import EmailLogCreate
                from app.models.email_log import EmailLogStatus
                
                email_log_repo = EmailLogRepository(self.db)
                email_log_data = EmailLogCreate(
                    to_email=to_email,
                    from_email=from_address,
                    subject=subject,
                    message=message,
                    response=None,
                    status=EmailLogStatus.PENDING.value
                )
                email_log = email_log_repo.create_email_log(email_log_data)
                email_log_id = email_log.id
            except Exception as e:
                logger.error(f"Error creating email log: {str(e)}")
        
        try:
            mail = Mail(
                from_email=from_address,
                to_emails=to_email,
                subject=subject,
                html_content=message
            )
            
            response = self.sendgrid_client.send(mail)
            response_body = None
            try:
                response_body = json.dumps({
                    "status_code": response.status_code,
                    "headers": dict(response.headers) if hasattr(response, 'headers') else None,
                    "body": response.body.decode('utf-8') if hasattr(response, 'body') and response.body else None
                })
            except Exception:
                response_body = f"Status code: {response.status_code}"
            
            if response.status_code in [200, 201, 202]:
                logger.info(f"Email sent successfully to {to_email}")
                if self.db and email_log_id:
                    try:
                        from app.repositories.email_log_repository import EmailLogRepository
                        from app.models.email_log import EmailLogStatus
                        
                        email_log_repo = EmailLogRepository(self.db)
                        email_log_repo.update_email_log(
                            email_log_id,
                            response=response_body,
                            status=EmailLogStatus.SUCCESS.value
                        )
                    except Exception as e:
                        logger.error(f"Error updating email log: {str(e)}")
                return True
            else:
                logger.error(f"Failed to send email to {to_email}. Status code: {response.status_code}")
                if self.db and email_log_id:
                    try:
                        from app.repositories.email_log_repository import EmailLogRepository
                        from app.models.email_log import EmailLogStatus
                        
                        email_log_repo = EmailLogRepository(self.db)
                        email_log_repo.update_email_log(
                            email_log_id,
                            response=response_body,
                            status=EmailLogStatus.FAILED.value
                        )
                    except Exception as e:
                        logger.error(f"Error updating email log: {str(e)}")
                return False
                
        except Exception as e:
            logger.error(f"Error sending email to {to_email}: {str(e)}")
            if self.db and email_log_id:
                try:
                    from app.repositories.email_log_repository import EmailLogRepository
                    from app.models.email_log import EmailLogStatus
                    
                    email_log_repo = EmailLogRepository(self.db)
                    email_log_repo.update_email_log(
                        email_log_id,
                        response=str(e),
                        status=EmailLogStatus.FAILED.value
                    )
                except Exception as log_error:
                    logger.error(f"Error updating email log: {str(log_error)}")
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
        from_address = from_email or self.from_email
        email_log_id = None
        
        if self.db:
            try:
                from app.repositories.email_log_repository import EmailLogRepository
                from app.schemas.email_log import EmailLogCreate
                from app.models.email_log import EmailLogStatus
                
                email_log_repo = EmailLogRepository(self.db)
                email_log_data = EmailLogCreate(
                    to_email=to_email,
                    from_email=from_address,
                    subject=subject,
                    message=message,
                    response=None,
                    status=EmailLogStatus.PENDING.value
                )
                email_log = email_log_repo.create_email_log(email_log_data)
                email_log_id = email_log.id
            except Exception as e:
                logger.error(f"Error creating email log: {str(e)}")
        
        try:
            mail = Mail(
                from_email=from_address,
                to_emails=to_email,
                subject=subject,
                plain_text_content=message
            )
            
            response = self.sendgrid_client.send(mail)
            response_body = None
            try:
                response_body = json.dumps({
                    "status_code": response.status_code,
                    "headers": dict(response.headers) if hasattr(response, 'headers') else None,
                    "body": response.body.decode('utf-8') if hasattr(response, 'body') and response.body else None
                })
            except Exception:
                response_body = f"Status code: {response.status_code}"
            
            if response.status_code in [200, 201, 202]:
                logger.info(f"Plain text email sent successfully to {to_email}")
                if self.db and email_log_id:
                    try:
                        from app.repositories.email_log_repository import EmailLogRepository
                        from app.models.email_log import EmailLogStatus
                        
                        email_log_repo = EmailLogRepository(self.db)
                        email_log_repo.update_email_log(
                            email_log_id,
                            response=response_body,
                            status=EmailLogStatus.SUCCESS.value
                        )
                    except Exception as e:
                        logger.error(f"Error updating email log: {str(e)}")
                return True
            else:
                logger.error(f"Failed to send plain text email to {to_email}. Status code: {response.status_code}")
                if self.db and email_log_id:
                    try:
                        from app.repositories.email_log_repository import EmailLogRepository
                        from app.models.email_log import EmailLogStatus
                        
                        email_log_repo = EmailLogRepository(self.db)
                        email_log_repo.update_email_log(
                            email_log_id,
                            response=response_body,
                            status=EmailLogStatus.FAILED.value
                        )
                    except Exception as e:
                        logger.error(f"Error updating email log: {str(e)}")
                return False
                
        except Exception as e:
            logger.error(f"Error sending plain text email to {to_email}: {str(e)}")
            if self.db and email_log_id:
                try:
                    from app.repositories.email_log_repository import EmailLogRepository
                    from app.models.email_log import EmailLogStatus
                    
                    email_log_repo = EmailLogRepository(self.db)
                    email_log_repo.update_email_log(
                        email_log_id,
                        response=str(e),
                        status=EmailLogStatus.FAILED.value
                    )
                except Exception as log_error:
                    logger.error(f"Error updating email log: {str(log_error)}")
            return False 