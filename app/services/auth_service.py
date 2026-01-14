from datetime import datetime, timedelta
from typing import Optional, Union, Dict, Any
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session
from app.core.config import settings
from app.models.verify_token import VERIFY_TOKEN_TYPES
from app.models.user import User, USER_TYPE_USER
from app.repositories.user_repository import UserRepository
from app.repositories.role_repository import RoleRepository
from app.services.otp_service import OTPService
from app.services.uuid_service import uuid_service
from app.services.email_service import EmailService
from app.constants.user import DEFAULT_LANGUAGE
from app.schemas.user import UserCreate, UserLogin, Token, RefreshToken, EmailCheckRequest, EmailCheckResponse
from app.utils.response_handler import (
    handle_validation_error, 
    handle_authentication_error, 
    handle_verification_error,
    handle_email_service_error,
    create_error_response
)
from app.constants.error_types import (
    ERROR_EMAIL_ALREADY_REGISTERED,
    ERROR_INVALID_CREDENTIALS,
    ERROR_ACCOUNT_DISABLED,
    ERROR_ACCOUNT_DELETED,
    ERROR_NOT_VERIFIED_USER,
    ERROR_EMAIL_SEND_FAILED,
    ERROR_INVALID_TOKEN,
    ERROR_USER_NOT_FOUND,
    ERROR_INVALID_INPUT,
    ERROR_PASSWORD_TOO_WEAK,
    ERROR_EMAIL_NOT_FOUND,
    ERROR_PASSWORD_RESET_FAILED,
    ERROR_INSUFFICIENT_PERMISSIONS,
    ERROR_ADMIN_ACCESS_REQUIRED,
    ERROR_INTERNAL_SERVER_ERROR,
    ERROR_ROLE_NOT_FOUND,
    ERROR_ROLE_ASSIGNMENT_FAILED
)
import hashlib
from app.schemas.otp import OTPVerificationRequest

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class AuthService:
    """
    Authentication service for user registration, login, and token management.
    
    This service handles user authentication, JWT token creation and validation,
    and integrates with the UUID service for secure user identification.
    """
    
    def __init__(self, db: Session):
        """
        Initialize the AuthService with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.user_repository = UserRepository(db)
        self.role_repository = RoleRepository(db)
        self.otp_service = OTPService(db)
        self.email_service = EmailService(db)

    def create_access_token(self, data: dict, expires_delta: Optional[timedelta] = None) -> str:
        """
        Create JWT access token.
        
        Args:
            data: Token payload data
            expires_delta: Optional expiration time delta
            
        Returns:
            str: Encoded JWT access token
        """
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
        return encoded_jwt

    def create_refresh_token(self, data: dict) -> str:
        """
        Create JWT refresh token.
        
        Args:
            data: Token payload data
            
        Returns:
            str: Encoded JWT refresh token
        """
        to_encode = data.copy()
        expire = datetime.utcnow() + timedelta(minutes=settings.JWT_REFRESH_EXPIRE_MINUTES)
        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
        return encoded_jwt

    def verify_token(self, token: str) -> Optional[dict]:
        """
        Verify JWT token and return payload.
        
        Args:
            token: JWT token to verify
            
        Returns:
            Optional[dict]: Token payload if valid, None otherwise
        """
        try:
            payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
            return payload
        except JWTError:
            return None

    def hash_token(self, token: str) -> str:
        """
        Hash token for storage.
        
        Args:
            token: Token to hash
            
        Returns:
            str: SHA256 hash of the token
        """
        return hashlib.sha256(token.encode()).hexdigest()

    def authenticate_user(self, email: str, password: str) -> Optional[dict]:
        """
        Authenticate user with email and password.
        
        Args:
            email: User email
            password: User password
            
        Returns:
            Optional[dict]: User information if authentication successful, None otherwise
        """
        user = self.user_repository.get_user_by_email(email)
        if not user:
            return None
        if not self.user_repository.verify_password(password, user.hashed_password):
            return None
        
        return {
            "id": user.id,
            "email": user.email,
            "username": user.username,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "is_active": user.is_active,
            "is_verified": user.is_verified
        }
            
    def register_user(self, user_data: UserCreate) -> Dict[str, Any]:
        """
        Register a new user and send verification OTP.
        
        Args:
            user_data: User registration data
            
        Returns:
            dict: Registration response with encoded UUID or error response
        """
        if self.user_repository.get_user_by_email(user_data.email):
            return create_error_response(
                error_type=ERROR_EMAIL_ALREADY_REGISTERED,
                error_id="REG_001"
            )

        # Validate password strength
        password_validation = self.validate_password(user_data.password)
        if password_validation is not True:
            return password_validation

        user_data.first_name = user_data.first_name.title() if user_data.first_name else ""
        user_data.last_name = user_data.last_name.title() if user_data.last_name else ""
        user = self.user_repository.create_user(user_data)
        
        # Assign "user" role to the newly registered user
        user_role = self.role_repository.get_role_by_name("user")
        if not user_role:
            # If "user" role doesn't exist, create it
            user_role = self.role_repository.create_role(
                name="user",
                description="Standard user role with basic access"
            )
        
        # Assign the role to the user
        assigned_role = self.role_repository.assign_role_to_user(user.id, user_role.id)
        if not assigned_role:
            # Role assignment failed or already exists, log but don't fail registration
            # This is a non-critical error, user can still be registered
            pass
        
        # Create free plan subscription for new user
        from app.repositories.subscription_plan_repository import SubscriptionPlanRepository
        from app.repositories.subscription_repository import SubscriptionRepository
        from app.models.subscription import SubscriptionStatus, BillingCycle
        from app.schemas.subscription import SubscriptionCreate
        from datetime import datetime, timedelta
        
        plan_repo = SubscriptionPlanRepository(self.db)
        subscription_repo = SubscriptionRepository(self.db)
        
        free_plan = plan_repo.get_plan_by_name("Free")
        if free_plan:
            current_time = datetime.utcnow()
            free_subscription_data = SubscriptionCreate(
                user_id=user.id,
                plan_id=free_plan.id,
                status=SubscriptionStatus.ACTIVE.value,
                billing_cycle=BillingCycle.MONTHLY.value,
                current_period_start=current_time,
                current_period_end=current_time + timedelta(days=365),  # Free plan can be long term
                cancel_at_period_end=False,
                canceled_at=None,
                stripe_subscription_id=None,
                stripe_customer_id=None
            )
            free_subscription = subscription_repo.create_subscription(free_subscription_data)
            
            # Create user credits for free plan
            from app.repositories.user_credits_repository import UserCreditsRepository
            from app.schemas.user_credits import UserCreditsCreate
            
            credits_repo = UserCreditsRepository(self.db)
            credits_per_month = int(free_plan.credits_per_month) if free_plan.credits_per_month else 0
            credits_data = UserCreditsCreate(
                user_id=user.id,
                subscription_id=free_subscription.id,
                credits_available=float(credits_per_month),
                credits_used=0.0
            )
            credits_repo.create_credits(credits_data)
        
        otp_sent = self.otp_service.generate_and_send_otp(
            user_email=user.email,
            user_id=user.id,
            token_type=VERIFY_TOKEN_TYPES["REGISTRATION"]
        )
        
        if not otp_sent:
            return handle_email_service_error(
                error_type=ERROR_EMAIL_SEND_FAILED,
                error_id="REG_002"
            )
        
        return {
            "success": True,
            "data": {
                "uuid": uuid_service.encode_uuid(user.uuid),
                "email": user.email,
                "username": user.username,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "is_active": user.is_active,
                "is_verified": user.is_verified,
                "created_at": user.created_at.isoformat() if user.created_at else None,
                "message": "Registration successful. Please check your email for verification code."
            }
        }

    def login_user(self, user_data: UserLogin) -> Dict[str, Any]:
        """
        Login user and return access and refresh tokens.
        
        Args:
            user_data: User login credentials
            
        Returns:
            dict: Access and refresh tokens or error response
        """
        user_info = self.authenticate_user(user_data.email, user_data.password)
        
        if not user_info:
            return create_error_response(
                error_type=ERROR_INVALID_CREDENTIALS,
                error_id="LOGIN_001"
            )

        user = self.user_repository.get_user_by_id(user_info["id"])
        if not user.is_active:
            return create_error_response(
                error_type=ERROR_ACCOUNT_DISABLED,
                error_id="LOGIN_002"
            )

        if user.deleted_at is not None:
            return create_error_response(
                error_type=ERROR_ACCOUNT_DELETED,
                error_id="LOGIN_005"
            )

        if not user.is_verified:
            return create_error_response(
                error_type=ERROR_NOT_VERIFIED_USER,
                error_id="LOGIN_003"
            )

        if user.user_type != USER_TYPE_USER:
            return create_error_response(
                error_type=ERROR_INSUFFICIENT_PERMISSIONS,
                error_id="LOGIN_004"
            )

        access_token = self.create_access_token(data={"sub": user.email})
        refresh_token = self.create_refresh_token(data={"sub": user.email})

        access_token_hash = self.hash_token(access_token)
        refresh_token_hash = self.hash_token(refresh_token)

        access_expires = datetime.utcnow() + timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
        refresh_expires = datetime.utcnow() + timedelta(minutes=settings.JWT_REFRESH_EXPIRE_MINUTES)

        self.user_repository.update_user_tokens(
            user.id, access_token_hash, refresh_token_hash, access_expires, refresh_expires
        )
        
        return {
            "success": True,
            "data": {
                "access_token": access_token,
                "refresh_token": refresh_token,
                "token_type": "bearer"
            }
        }

    def refresh_access_token(self, refresh_token_data: RefreshToken) -> Dict[str, Any]:
        """
        Refresh access token using refresh token.
        
        Args:
            refresh_token_data: Refresh token data
            
        Returns:
            dict: New access and refresh tokens or error response
        """
        payload = self.verify_token(refresh_token_data.refresh_token)
        if not payload:
            return create_error_response(
                error_type=ERROR_INVALID_TOKEN,
                error_id="REFRESH_001"
            )

        email = payload.get("sub")
        if not email:
            return create_error_response(
                error_type=ERROR_INVALID_TOKEN,
                error_id="REFRESH_002"
            )

        refresh_token_hash = self.hash_token(refresh_token_data.refresh_token)
        user = self.user_repository.get_user_by_refresh_token(refresh_token_hash)
        
        if not user:
            return create_error_response(
                error_type=ERROR_INVALID_TOKEN,
                error_id="REFRESH_003"
            )

        if user.deleted_at is not None:
            return create_error_response(
                error_type=ERROR_ACCOUNT_DELETED,
                error_id="REFRESH_004"
            )

        new_access_token = self.create_access_token(data={"sub": user.email})
        new_refresh_token = self.create_refresh_token(data={"sub": user.email})

        new_access_token_hash = self.hash_token(new_access_token)
        new_refresh_token_hash = self.hash_token(new_refresh_token)

        access_expires = datetime.utcnow() + timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
        refresh_expires = datetime.utcnow() + timedelta(minutes=settings.JWT_REFRESH_EXPIRE_MINUTES)

        self.user_repository.update_user_tokens(
            user.id, new_access_token_hash, new_refresh_token_hash, access_expires, refresh_expires
        )

        return {
            "success": True,
            "data": {
                "access_token": new_access_token,
                "refresh_token": new_refresh_token,
                "token_type": "bearer"
            }
        }

    def logout_user(self, access_token: str) -> Dict[str, Any]:
        """
        Logout user by clearing tokens.
        
        Args:
            access_token: User's access token
            
        Returns:
            dict: Success response or error response
        """
        payload = self.verify_token(access_token)
        if not payload:
            return create_error_response(
                error_type=ERROR_INVALID_TOKEN,
                error_id="LOGOUT_001"
            )

        email = payload.get("sub")
        if not email:
            return create_error_response(
                error_type=ERROR_INVALID_TOKEN,
                error_id="LOGOUT_002"
            )

        user = self.user_repository.get_user_by_email(email)
        if not user:
            return create_error_response(
                error_type=ERROR_USER_NOT_FOUND,
                error_id="LOGOUT_003"
            )

        if user.deleted_at is not None:
            return create_error_response(
                error_type=ERROR_ACCOUNT_DELETED,
                error_id="LOGOUT_005"
            )

        success = self.user_repository.clear_user_tokens(user.id)
        if success:
            return {
                "success": True,
                "data": {
                    "message": "Successfully logged out"
                }
            }
        else:
            return create_error_response(
                error_type=ERROR_INTERNAL_SERVER_ERROR,
                custom_message="Failed to logout user",
                error_id="LOGOUT_004"
            )

    def get_current_user(self, access_token: str) -> Optional[dict]:
        """
        Get current user from access token.
        
        Args:
            access_token: User's access token
            
        Returns:
            Optional[dict]: User information with encoded UUID if valid, None otherwise
        """
        payload = self.verify_token(access_token)
        if not payload:
            return None

        email = payload.get("sub")
        if not email:
            return None

        user = self.user_repository.get_user_by_email(email)
        if not user:
            return None

        return {
            "id": user.id,
            "uuid": uuid_service.encode_uuid(user.uuid),
            "email": user.email,
            "username": user.username,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "is_active": user.is_active,
            "is_verified": user.is_verified,
            "profile_picture": user.profile_picture,
            "language": user.language,
            "meta_data": user.meta_data,
        }

    def get_current_user_with_roles(self, access_token: str) -> Optional[dict]:
        """
        Get current user from access token with role information.
        
        Args:
            access_token: User's access token
            
        Returns:
            Optional[dict]: User information with roles if valid, None otherwise
        """
        user_info = self.get_current_user(access_token)
        if not user_info:
            return None
        
        # Get user roles
        roles = self.role_repository.get_user_role_names(user_info["id"])
        user_info["roles"] = roles
        
        return user_info

    def authenticate_and_authorize(self, access_token: str, required_roles: list = None) -> Optional[dict]:
        """
        Authenticate user and check authorization for specific roles.
        
        Args:
            access_token: User's access token
            required_roles: List of required roles (optional)
            
        Returns:
            Optional[dict]: User information with roles if authorized, None otherwise
        """
        user_info = self.get_current_user_with_roles(access_token)
        if not user_info:
            return None
        
        # If no specific roles required, return user info
        if not required_roles:
            return user_info
        
        # Check if user has any of the required roles
        user_roles = user_info.get("roles", [])
        has_required_role = any(role in user_roles for role in required_roles)
        
        if not has_required_role:
            return None
        
        return user_info

    def require_admin_access(self, access_token: str) -> Optional[dict]:
        """
        Authenticate user and require admin role access.
        
        Args:
            access_token: User's access token
            
        Returns:
            Optional[dict]: User information if admin, None otherwise
        """
        return self.authenticate_and_authorize(access_token, required_roles=["admin"])

    def require_user_access(self, access_token: str) -> Optional[dict]:
        """
        Authenticate user and require user role access.
        
        Args:
            access_token: User's access token
            
        Returns:
            Optional[dict]: User information if user, None otherwise
        """
        return self.authenticate_and_authorize(access_token, required_roles=["user"])

    def require_admin_or_user_access(self, access_token: str) -> Optional[dict]:
        """
        Authenticate user and require either admin or user role access.
        
        Args:
            access_token: User's access token
            
        Returns:
            Optional[dict]: User information if admin or user, None otherwise
        """
        return self.authenticate_and_authorize(access_token, required_roles=["admin", "user"])

    def require_authenticated_user(self, access_token: str) -> Optional[dict]:
        """
        Authenticate user without role restrictions.
        
        Args:
            access_token: User's access token
            
        Returns:
            Optional[dict]: User information if authenticated, None otherwise
        """
        return self.get_current_user_with_roles(access_token)

    def validate_password(self, password: str) -> Union[bool, Dict[str, Any]]:
        """
        Validate password strength according to security requirements.
        
        Password must meet the following criteria:
        - Minimum 8 characters
        - At least one uppercase letter
        - At least one lowercase letter
        - At least one digit
        - At least one special character (!@#$%^&*()_+-=[]{}|;:,.<>?)
        
        Args:
            password: Password to validate
            
        Returns:
            bool or error response: True if password is valid, error response otherwise
        """
        if len(password) < 8:
            return create_error_response(
                error_type=ERROR_PASSWORD_TOO_WEAK,
                custom_message="Password must be at least 8 characters long",
                error_id="PWD_001"
            )
        
        if not any(c.isupper() for c in password):
            return create_error_response(
                error_type=ERROR_PASSWORD_TOO_WEAK,
                custom_message="Password must contain at least one uppercase letter",
                error_id="PWD_002"
            )
        
        if not any(c.islower() for c in password):
            return create_error_response(
                error_type=ERROR_PASSWORD_TOO_WEAK,
                custom_message="Password must contain at least one lowercase letter",
                error_id="PWD_003"
            )
        
        if not any(c.isdigit() for c in password):
            return create_error_response(
                error_type=ERROR_PASSWORD_TOO_WEAK,
                custom_message="Password must contain at least one digit",
                error_id="PWD_004"
            )
        
        special_chars = "!@#$%^&*()_+-=[]{}|;:,.<>?"
        if not any(c in special_chars for c in password):
            return create_error_response(
                error_type=ERROR_PASSWORD_TOO_WEAK,
                custom_message=f"Password must contain at least one special character ({special_chars})",
                error_id="PWD_005"
            )
        
        return True

    def check_email_exists(self, email: str) -> Dict[str, Any]:
        """
        Check if email already exists in the system.
        
        Args:
            email: Email address to check
            
        Returns:
            dict: Response indicating if email exists or not
        """
        email_exists = self.user_repository.check_email_exists(email)
        
        if email_exists:
            return {
                "success": True,
                "data": {
                    "exists": True,
                    "message": "Email already exists in the system"
                }
            }
        else:
            return {
                "success": True,
                "data": {
                    "exists": False,
                    "message": "Email is available for registration"
                }
            }

    def soft_delete_user(self, user_id: int) -> Dict[str, Any]:
        """
        Soft delete a user account and cancel all active subscriptions.
        
        Args:
            user_id: User's internal ID
            
        Returns:
            dict: Success response or error response
        """
        user = self.user_repository.get_user_by_id(user_id)
        if not user:
            return create_error_response(
                error_type=ERROR_USER_NOT_FOUND,
                error_id="DELETE_001"
            )

        if user.deleted_at is not None:
            return create_error_response(
                error_type=ERROR_ACCOUNT_DELETED,
                custom_message="Account is already deleted",
                error_id="DELETE_002"
            )

        from app.repositories.subscription_repository import SubscriptionRepository
        from app.models.subscription import SubscriptionStatus
        from app.services.payment_gateway.payment_service import PaymentService
        from app.models.payment import PaymentProvider
        from datetime import datetime
        import logging

        logger = logging.getLogger(__name__)

        subscription_repo = SubscriptionRepository(self.db)
        payment_service = PaymentService()

        active_subscriptions = subscription_repo.get_subscriptions_by_user_id(user_id)
        
        for subscription in active_subscriptions:
            if subscription.status == SubscriptionStatus.ACTIVE:
                if subscription.stripe_subscription_id:
                    try:
                        cancel_result = payment_service.cancel_subscription(
                            provider=PaymentProvider.STRIPE,
                            subscription_id=subscription.stripe_subscription_id,
                            cancel_at_period_end=False
                        )
                        
                        if not cancel_result.get("success"):
                            logger.warning(
                                f"Failed to cancel Stripe subscription {subscription.stripe_subscription_id}: "
                                f"{cancel_result.get('error')}"
                            )
                    except Exception as e:
                        logger.error(f"Error canceling Stripe subscription: {str(e)}")
                
                subscription.status = SubscriptionStatus.CANCELED
                subscription.canceled_at = datetime.utcnow()
                subscription.cancel_at_period_end = False
                self.db.commit()

        success = self.user_repository.soft_delete_user(user_id)
        if not success:
            return create_error_response(
                error_type=ERROR_INTERNAL_SERVER_ERROR,
                custom_message="Failed to delete user account",
                error_id="DELETE_003"
            )

        self.user_repository.clear_user_tokens(user_id)

        try:
            self._send_account_deletion_email(user)
        except Exception as e:
            logger.warning(f"Failed to send account deletion email: {str(e)}")

        return {
            "success": True,
            "data": {
                "message": "Account has been successfully deleted"
            }
        }

    def _send_account_deletion_email(self, user: User) -> bool:
        """
        Send account deletion confirmation email to user.
        
        Args:
            user: User object
            
        Returns:
            bool: True if email sent successfully, False otherwise
        """
        try:
            import os
            import logging
            from jinja2 import Template
            from datetime import datetime
            
            logger = logging.getLogger(__name__)
            
            template_path = os.path.join(
                os.path.dirname(__file__),
                '..',
                'templates',
                'emails',
                'account_deleted.html'
            )
            
            if not os.path.exists(template_path):
                logger.warning(f"Account deletion email template not found: {template_path}")
                return False
            
            with open(template_path, 'r', encoding='utf-8') as file:
                template_content = file.read()
            
            template = Template(template_content)
            user_name = f"{user.first_name} {user.last_name}".strip() or user.email
            
            html_content = template.render(
                user_name=user_name,
                year=datetime.now().year
            )
            
            subject = "Account Deletion Confirmation - Midora AI"
            
            email_sent = self.email_service.send_email(
                to_email=user.email,
                subject=subject,
                message=html_content
            )
            
            if email_sent:
                logger.info(f"Account deletion email sent successfully to {user.email}")
            else:
                logger.warning(f"Failed to send account deletion email to {user.email}")
            
            return email_sent
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Error sending account deletion email: {str(e)}")
            return False

    def forgot_password(self, email: str) -> Dict[str, Any]:
        """
        Initiate forgot password process by sending OTP to user's email.
        
        Args:
            email: User's email address
            
        Returns:
            dict: Success response or error response
        """
        user = self.user_repository.get_user_by_email(email)
        if not user:
            return create_error_response(
                error_type=ERROR_EMAIL_NOT_FOUND,
                error_id="FP_001"
            )
        
        otp_sent = self.otp_service.generate_and_send_forgot_password_otp(
            user_email=user.email,
            user_id=user.id
        )
        
        if not otp_sent:
            return create_error_response(
                error_type=ERROR_EMAIL_SEND_FAILED,
                error_id="FP_002"
            )
        
        return {
            "success": True,
            "data": {
                "message": "Password reset code has been sent to your email address.",
                "email": user.email
            }
        }

    def reset_password(self, email: str, otp_code: str, new_password: str) -> Dict[str, Any]:
        """
        Reset user password using OTP verification.
        
        Args:
            email: User's email address
            otp_code: OTP code for verification
            new_password: New password to set
            
        Returns:
            dict: Success response or error response
        """
        user = self.user_repository.get_user_by_email(email)
        if not user:
            return create_error_response(
                error_type=ERROR_USER_NOT_FOUND,
                error_id="RP_001"
            )
        
        password_validation = self.validate_password(new_password)
        if password_validation is not True:
            return password_validation
        
        verification_request = OTPVerificationRequest(email=email, otp_code=otp_code)
        otp_result = self.otp_service.verify_otp(verification_request, VERIFY_TOKEN_TYPES["FORGOT_PASSWORD"])
        
        if "success" in otp_result and not otp_result["success"]:
            return otp_result
        
        success = self.user_repository.update_user_password(user.id, new_password)
        if not success:
            return create_error_response(
                error_type=ERROR_PASSWORD_RESET_FAILED,
                error_id="RP_002"
            )
        
        return {
            "success": True,
            "data": {
                "message": "Password has been successfully reset.",
                "email": user.email
            }
        }

    def activate_user(self, encoded_uuid: str) -> Dict[str, Any]:
        """
        Activate a user account and their most recent subscription.
        
        Args:
            encoded_uuid: Encoded user UUID
            
        Returns:
            dict: Success response or error response
        """
        try:
            decoded_uuid = uuid_service.decode_uuid(encoded_uuid)
            if not decoded_uuid:
                return create_error_response(
                    "INVALID_ENCODED_UUID",
                    "Invalid encoded UUID provided",
                    error_id="ACTIVATE_001"
                )

            user = self.user_repository.get_user_by_uuid(decoded_uuid)
            if not user:
                return create_error_response(
                    ERROR_USER_NOT_FOUND,
                    "User not found",
                    error_id="ACTIVATE_002"
                )

            if user.deleted_at is None and user.is_active:
                return create_error_response(
                    ERROR_INVALID_INPUT,
                    "User is already active",
                    error_id="ACTIVATE_003"
                )

            success = self.user_repository.activate_user(user.id)
            if not success:
                return create_error_response(
                    ERROR_INTERNAL_SERVER_ERROR,
                    "Failed to activate user",
                    error_id="ACTIVATE_004"
                )

            from app.repositories.user_credits_repository import UserCreditsRepository
            from app.repositories.subscription_repository import SubscriptionRepository
            from app.models.subscription import SubscriptionStatus

            credits_repo = UserCreditsRepository(self.db)
            subscription_repo = SubscriptionRepository(self.db)

            most_recent_credits = credits_repo.get_most_recent_credits_by_user_id(user.id)
            if most_recent_credits and most_recent_credits.subscription_id:
                subscription = subscription_repo.get_subscription_by_id(most_recent_credits.subscription_id)
                if subscription:
                    subscription.status = SubscriptionStatus.ACTIVE.value
                    subscription.canceled_at = None
                    subscription.cancel_at_period_end = False
                    self.db.commit()

                    if most_recent_credits.deleted_at:
                        most_recent_credits.deleted_at = None
                        self.db.commit()

            try:
                self._send_account_activation_email(user)
            except Exception as e:
                import logging
                logger = logging.getLogger(__name__)
                logger.warning(f"Failed to send account activation email: {str(e)}")

            return {
                "success": True,
                "data": {
                    "message": "User account has been successfully activated",
                    "uuid": uuid_service.encode_uuid(user.uuid),
                    "email": user.email
                }
            }
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Error activating user: {str(e)}")
            return create_error_response(
                ERROR_INTERNAL_SERVER_ERROR,
                f"Failed to activate user: {str(e)}",
                error_id="ACTIVATE_005"
            )

    def _send_account_activation_email(self, user: User) -> bool:
        """
        Send account activation confirmation email to user.
        
        Args:
            user: User object
            
        Returns:
            bool: True if email sent successfully, False otherwise
        """
        try:
            import os
            import logging
            from jinja2 import Template
            from datetime import datetime
            
            logger = logging.getLogger(__name__)
            
            template_path = os.path.join(
                os.path.dirname(__file__),
                '..',
                'templates',
                'emails',
                'account_activated.html'
            )
            
            if not os.path.exists(template_path):
                logger.warning(f"Account activation email template not found: {template_path}")
                return False
            
            with open(template_path, 'r', encoding='utf-8') as file:
                template_content = file.read()
            
            template = Template(template_content)
            user_name = f"{user.first_name} {user.last_name}".strip() or user.email
            
            html_content = template.render(
                user_name=user_name,
                year=datetime.now().year
            )
            
            subject = "Account Activated - Midora AI"
            
            email_sent = self.email_service.send_email(
                to_email=user.email,
                subject=subject,
                message=html_content
            )
            
            if email_sent:
                logger.info(f"Account activation email sent successfully to {user.email}")
            else:
                logger.warning(f"Failed to send account activation email to {user.email}")
            
            return email_sent
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Error sending account activation email: {str(e)}")
            return False

    def admin_delete_user(self, encoded_uuid: str, admin_user: dict) -> Dict[str, Any]:
        """
        Admin delete (deactivate) a user account.
        
        Args:
            encoded_uuid: Encoded user UUID
            admin_user: Admin user information
            
        Returns:
            dict: Success response or error response
        """
        try:
            decoded_uuid = uuid_service.decode_uuid(encoded_uuid)
            if not decoded_uuid:
                return create_error_response(
                    "INVALID_ENCODED_UUID",
                    "Invalid encoded UUID provided",
                    error_id="ADMIN_DELETE_001"
                )

            user = self.user_repository.get_user_by_uuid(decoded_uuid)
            if not user:
                return create_error_response(
                    ERROR_USER_NOT_FOUND,
                    "User not found",
                    error_id="ADMIN_DELETE_002"
                )

            if user.deleted_at is not None:
                return create_error_response(
                    ERROR_ACCOUNT_DELETED,
                    "User account is already deleted",
                    error_id="ADMIN_DELETE_003"
                )

            success = self.user_repository.soft_delete_user(user.id)
            if not success:
                return create_error_response(
                    ERROR_INTERNAL_SERVER_ERROR,
                    "Failed to delete user account",
                    error_id="ADMIN_DELETE_004"
                )

            try:
                self._send_admin_user_deletion_notification(admin_user, user)
            except Exception as e:
                import logging
                logger = logging.getLogger(__name__)
                logger.warning(f"Failed to send admin notification email: {str(e)}")

            return {
                "success": True,
                "data": {
                    "message": "User account has been successfully deactivated",
                    "uuid": uuid_service.encode_uuid(user.uuid),
                    "email": user.email
                }
            }
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Error deleting user (admin): {str(e)}")
            return create_error_response(
                ERROR_INTERNAL_SERVER_ERROR,
                f"Failed to delete user: {str(e)}",
                error_id="ADMIN_DELETE_005"
            )

    def _send_admin_user_deletion_notification(self, admin_user: dict, deleted_user: User) -> bool:
        """
        Send notification email to admin about user deletion.
        
        Args:
            admin_user: Admin user information
            deleted_user: Deleted user object
            
        Returns:
            bool: True if email sent successfully, False otherwise
        """
        try:
            import os
            import logging
            from jinja2 import Template
            from datetime import datetime
            
            logger = logging.getLogger(__name__)
            
            template_path = os.path.join(
                os.path.dirname(__file__),
                '..',
                'templates',
                'emails',
                'admin_user_deleted.html'
            )
            
            if not os.path.exists(template_path):
                logger.warning(f"Admin user deletion notification template not found: {template_path}")
                return False
            
            with open(template_path, 'r', encoding='utf-8') as file:
                template_content = file.read()
            
            template = Template(template_content)
            admin_name = admin_user.get("first_name", "") or admin_user.get("email", "Admin")
            deleted_user_name = f"{deleted_user.first_name} {deleted_user.last_name}".strip() or deleted_user.email
            
            html_content = template.render(
                admin_name=admin_name,
                deleted_user_name=deleted_user_name,
                deleted_user_email=deleted_user.email,
                year=datetime.now().year
            )
            
            subject = f"User Account Deactivated - {deleted_user.email}"
            
            email_sent = self.email_service.send_email(
                to_email=admin_user.get("email"),
                subject=subject,
                message=html_content
            )
            
            if email_sent:
                logger.info(f"Admin notification email sent successfully to {admin_user.get('email')}")
            else:
                logger.warning(f"Failed to send admin notification email to {admin_user.get('email')}")
            
            return email_sent
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Error sending admin notification email: {str(e)}")
            return False

    def get_all_users_paginated(self, page: int = 1, limit: int = 20, email_search: Optional[str] = None, status: Optional[str] = None, order_by: str = "-created_at") -> Dict[str, Any]:
        """
        Get all users with pagination, optional email search, status filtering, and ordering.
        
        Args:
            page: Page number (1-based)
            limit: Number of records per page
            email_search: Optional email search term
            status: Optional status filter ('active', 'inactive', 'deleted', 'unverified', 'verified')
            order_by: Field to order by (e.g., "id", "-id", "email", "-email", "created_at", "-created_at")
            
        Returns:
            dict: Paginated list of users or error response
        """
        try:
            skip = (page - 1) * limit
            users, total = self.user_repository.get_users_paginated(skip=skip, limit=limit, email_search=email_search, status=status, order_by=order_by)
            
            user_responses = []
            for user in users:
                user_dict = user.to_dict()
                user_responses.append({
                    "uuid": user_dict["encoded_uuid"],
                    "email": user.email,
                    "username": user.username,
                    "first_name": user.first_name,
                    "last_name": user.last_name,
                    "is_active": user.is_active,
                    "is_verified": user.is_verified,
                    "deleted_at": user_dict.get("deleted_at"),
                    "created_at": user_dict.get("created_at"),
                    "updated_at": user_dict.get("updated_at")
                })
            
            total_pages = (total + limit - 1) // limit if total > 0 else 0
            
            return {
                "success": True,
                "data": user_responses,
                "total": total,
                "page": page,
                "limit": limit,
                "total_pages": total_pages
            }
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Error getting users: {str(e)}")
            return create_error_response(
                ERROR_INTERNAL_SERVER_ERROR,
                f"Failed to retrieve users: {str(e)}",
                error_id="GET_USERS_001"
            )