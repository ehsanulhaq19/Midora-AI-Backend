from datetime import datetime, timedelta
from typing import Optional, Union, Dict, Any
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session
from app.core.config import settings
from app.models.verify_token import VERIFY_TOKEN_TYPES
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.services.otp_service import OTPService
from app.services.uuid_service import uuid_service
from app.schemas.user import UserCreate, UserLogin, Token, RefreshToken
from app.utils.error_handler import (
    handle_validation_error, 
    handle_authentication_error, 
    handle_verification_error,
    handle_email_service_error
)
from app.constants.error_types import (
    ERROR_EMAIL_ALREADY_REGISTERED,
    ERROR_INVALID_CREDENTIALS,
    ERROR_ACCOUNT_DISABLED,
    ERROR_NOT_VERIFIED_USER,
    ERROR_EMAIL_SEND_FAILED,
    ERROR_INVALID_TOKEN,
    ERROR_USER_NOT_FOUND,
    ERROR_INVALID_INPUT
)
import hashlib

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
        self.otp_service = OTPService(db)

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
            
    def register_user(self, user_data: UserCreate) -> Union[Dict[str, Any], Dict[str, Any]]:
        """
        Register a new user and send verification OTP.
        
        Args:
            user_data: User registration data
            
        Returns:
            dict or error response: Registration response with encoded UUID or error response
        """
        if self.user_repository.get_user_by_email(user_data.email):
            return handle_validation_error(
                error_type=ERROR_EMAIL_ALREADY_REGISTERED,
                error_id="REG_001"
            )

        user_data.first_name = user_data.first_name.title() if user_data.first_name else ""
        user_data.last_name = user_data.last_name.title() if user_data.last_name else ""
        user = self.user_repository.create_user(user_data)
        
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

    def login_user(self, user_data: UserLogin) -> Union[Token, Dict[str, Any]]:
        """
        Login user and return access and refresh tokens.
        
        Args:
            user_data: User login credentials
            
        Returns:
            Token or error response: Access and refresh tokens or error response
        """
        user_info = self.authenticate_user(user_data.email, user_data.password)
        
        if not user_info:
            return handle_authentication_error(
                error_type=ERROR_INVALID_CREDENTIALS,
                error_id="LOGIN_001"
            )

        user = self.user_repository.get_user_by_id(user_info["id"])
        if not user.is_active:
            return handle_authentication_error(
                error_type=ERROR_ACCOUNT_DISABLED,
                error_id="LOGIN_002"
            )

        if not user.is_verified:
            return handle_verification_error(
                error_type=ERROR_NOT_VERIFIED_USER,
                error_id="LOGIN_003"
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

        return Token(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer"
        )

    def refresh_access_token(self, refresh_token_data: RefreshToken) -> Union[Token, Dict[str, Any]]:
        """
        Refresh access token using refresh token.
        
        Args:
            refresh_token_data: Refresh token data
            
        Returns:
            Token or error response: New access and refresh tokens or error response
        """
        payload = self.verify_token(refresh_token_data.refresh_token)
        if not payload:
            return handle_authentication_error(
                error_type=ERROR_INVALID_TOKEN,
                error_id="REFRESH_001"
            )

        email = payload.get("sub")
        if not email:
            return handle_authentication_error(
                error_type=ERROR_INVALID_TOKEN,
                error_id="REFRESH_002"
            )

        refresh_token_hash = self.hash_token(refresh_token_data.refresh_token)
        user = self.user_repository.get_user_by_refresh_token(refresh_token_hash)
        
        if not user:
            return handle_authentication_error(
                error_type=ERROR_INVALID_TOKEN,
                error_id="REFRESH_003"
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

        return Token(
            access_token=new_access_token,
            refresh_token=new_refresh_token,
            token_type="bearer"
        )

    def logout_user(self, access_token: str) -> Union[bool, Dict[str, Any]]:
        """
        Logout user by clearing tokens.
        
        Args:
            access_token: User's access token
            
        Returns:
            bool or error response: True if logout successful or error response
        """
        payload = self.verify_token(access_token)
        if not payload:
            return handle_authentication_error(
                error_type=ERROR_INVALID_TOKEN,
                error_id="LOGOUT_001"
            )

        email = payload.get("sub")
        if not email:
            return handle_authentication_error(
                error_type=ERROR_INVALID_TOKEN,
                error_id="LOGOUT_002"
            )

        user = self.user_repository.get_user_by_email(email)
        if not user:
            return handle_authentication_error(
                error_type=ERROR_USER_NOT_FOUND,
                error_id="LOGOUT_003"
            )

        return self.user_repository.clear_user_tokens(user.id)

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
        } 