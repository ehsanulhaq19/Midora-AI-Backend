from typing import Optional, Union, Dict, Any
from sqlalchemy.orm import Session
from app.repositories.user_repository import UserRepository
from app.repositories.otp_repository import OTPRepository
from app.services.email_service import EmailService
from app.services.uuid_service import uuid_service
from app.schemas.otp import OTPVerificationRequest, OTPVerificationResponse, OTPRegenerationRequest, OTPRegenerationResponse
from app.utils.response_handler import (
    handle_not_found_error,
    handle_validation_error,
    handle_email_service_error
)
from app.constants.error_types import (
    ERROR_USER_NOT_FOUND,
    ERROR_INVALID_OTP,
    ERROR_OTP_ALREADY_VERIFIED,
    ERROR_EMAIL_SEND_FAILED
)
from app.models.verify_token import VERIFY_TOKEN_TYPES
import random
import string
import os
from jinja2 import Template

class OTPService:
    """
    OTP (One-Time Password) service for email verification
    """
    
    def __init__(self, db: Session):
        """
        Initialize OTP service with database session
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.user_repository = UserRepository(db)
        self.otp_repository = OTPRepository(db)
        self.email_service = EmailService(db)

    def generate_otp(self, length: int = 6) -> str:
        """
        Generate a random OTP code
        
        Args:
            length: Length of OTP code (default: 6)
            
        Returns:
            str: Generated OTP code
        """
        return ''.join(random.choices(string.digits, k=length))

    def send_otp_email(self, user_email: str, full_name: str, otp_code: str) -> bool:
        """
        Send OTP verification email to user.
        
        Args:
            user_email: User's email address
            full_name: User's full name
            otp_code: OTP code to send
            
        Returns:
            bool: True if email sent successfully, False otherwise
        """
        try:
            template_path = os.path.join(os.path.dirname(__file__), '..', 'templates', 'emails', 'otp_verification.html')
            
            with open(template_path, 'r') as file:
                template_content = file.read()
            
            template = Template(template_content)
            html_content = template.render(
                full_name=full_name,
                otp_code=otp_code
            )
            
            subject = "Verify Your Email - Midora AI"
            
            return self.email_service.send_email(
                to_email=user_email,
                subject=subject,
                message=html_content
            )
        except Exception as e:
            print(f"Error sending OTP email: {str(e)}")
            return False

    def generate_and_send_otp(self, user_email: str, user_id: int, token_type: int) -> bool:
        """
        Generate OTP code and send it via email
        
        Args:
            user_email: User's email address
            user_id: User's ID
            token_type: Type of verification token
            
        Returns:
            bool: True if OTP generated and sent successfully, False otherwise
        """
        try:
            user = self.user_repository.get_user_by_id(user_id)
            if not user:
                return False
            
            otp_code = self.generate_otp()
            
            # Invalidate any existing tokens for this user and type
            self.otp_repository.invalidate_user_tokens_by_type(user_id, token_type)
            
            self.otp_repository.create_verify_token(
                user_id=user_id,
                otp_code=otp_code,
                token_type=token_type
            )
            
            full_name = f"{user.first_name} {user.last_name}"
            return self.send_otp_email(user_email, full_name, otp_code)
        except Exception as e:
            print(f"Error generating and sending OTP: {str(e)}")
            return False

    def verify_otp(self, verification_request: OTPVerificationRequest, token_type: int) -> Union[OTPVerificationResponse, Dict[str, Any]]:
        """
        Verify OTP code for user.
        
        Args:
            verification_request: OTP verification request data
            token_type: Type of verification token
            
        Returns:
            OTPVerificationResponse or error response: Verification response with encoded user UUID or error response
        """
        user = self.user_repository.get_user_by_email(verification_request.email)
        if not user:
            return handle_not_found_error(
                error_type=ERROR_USER_NOT_FOUND,
                error_id="OTP_VERIFY_001"
            )
        
        verify_token = self.otp_repository.get_valid_verify_token(
            user_id=user.id,
            otp_code=verification_request.otp_code,
            token_type=token_type
        )
        
        if not verify_token:
            return handle_validation_error(
                error_type=ERROR_INVALID_OTP,
                error_id="OTP_VERIFY_002"
            )
        
        self.otp_repository.invalidate_verify_token(verify_token.id)
        
        # Only update verification status for registration tokens
        if token_type == VERIFY_TOKEN_TYPES["REGISTRATION"]:
            self.user_repository.update_user_verification_status(user.id, True)
            message = "Email verified successfully"
        else:
            message = "OTP verified successfully"
        
        return OTPVerificationResponse(
            message=message,
            user_uuid=uuid_service.encode_uuid(user.uuid),
            email=user.email
        )

    def regenerate_otp(self, regeneration_request: OTPRegenerationRequest, token_type: int) -> Union[OTPRegenerationResponse, Dict[str, Any]]:
        """
        Regenerate OTP for registration.
        
        Args:
            regeneration_request: OTP regeneration request data
            token_type: Type of verification token
            
        Returns:
            OTPRegenerationResponse or error response: Regeneration response or error response
        """
        user = self.user_repository.get_user_by_email(regeneration_request.email)
        if not user:
            return handle_not_found_error(
                error_type=ERROR_USER_NOT_FOUND,
                error_id="OTP_REGEN_001"
            )
        
        if user.is_verified:
            return handle_validation_error(
                error_type=ERROR_OTP_ALREADY_VERIFIED,
                error_id="OTP_REGEN_002"
            )
        
        success = self.generate_and_send_otp(
            user_email=user.email,
            user_id=user.id,
            token_type=token_type
        )
        
        if not success:
            return handle_email_service_error(
                error_type=ERROR_EMAIL_SEND_FAILED,
                error_id="OTP_REGEN_003"
            )
        
        return OTPRegenerationResponse(
            message="OTP code regenerated and sent successfully",
            email=user.email
        )

    def send_forgot_password_email(self, user_email: str, full_name: str, otp_code: str) -> bool:
        """
        Send forgot password email to user.
        
        Args:
            user_email: User's email address
            full_name: User's full name
            otp_code: OTP code to send
            
        Returns:
            bool: True if email sent successfully, False otherwise
        """
        try:
            template_path = os.path.join(os.path.dirname(__file__), '..', 'templates', 'emails', 'forgot_password.html')
            
            with open(template_path, 'r') as file:
                template_content = file.read()
            
            template = Template(template_content)
            html_content = template.render(
                full_name=full_name,
                otp_code=otp_code,
                email=user_email
            )
            
            subject = "Reset Your Password - Midora AI"
            
            return self.email_service.send_email(
                to_email=user_email,
                subject=subject,
                message=html_content
            )
        except Exception as e:
            print(f"Error sending forgot password email: {str(e)}")
            return False

    def generate_and_send_forgot_password_otp(self, user_email: str, user_id: int) -> bool:
        """
        Generate OTP code for forgot password and send it via email
        
        Args:
            user_email: User's email address
            user_id: User's ID
            
        Returns:
            bool: True if OTP generated and sent successfully, False otherwise
        """
        try:
            user = self.user_repository.get_user_by_id(user_id)
            if not user:
                return False
            
            otp_code = self.generate_otp()
            
            # Invalidate any existing forgot password tokens for this user
            self.otp_repository.invalidate_user_tokens_by_type(user_id, VERIFY_TOKEN_TYPES["FORGOT_PASSWORD"])
            
            self.otp_repository.create_verify_token(
                user_id=user_id,
                otp_code=otp_code,
                token_type=VERIFY_TOKEN_TYPES["FORGOT_PASSWORD"]
            )
            
            full_name = f"{user.first_name} {user.last_name}"
            return self.send_forgot_password_email(user_email, full_name, otp_code)
        except Exception as e:
            print(f"Error generating and sending forgot password OTP: {str(e)}")
            return False 