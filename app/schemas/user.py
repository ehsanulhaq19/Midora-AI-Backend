from pydantic import BaseModel, EmailStr
from typing import Optional, Dict, Any
from datetime import datetime
from app.schemas.base import BaseResponseSchema

class UserBase(BaseModel):
    """
    Base user model with common user fields.
    """
    email: EmailStr
    first_name: str
    last_name: str

class UserCreate(UserBase):
    """
    User creation model with password field.
    """
    password: str
    meta_data: Optional[Dict[str, Any]] = None

class UserLogin(BaseModel):
    """
    User login model with email and password.
    """
    email: EmailStr
    password: str

class UserUpdate(BaseModel):
    """
    User update model with optional fields.
    """
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    password: Optional[str] = None
    profile_picture: Optional[str] = None
    language: Optional[str] = None

class UserResponse(UserBase, BaseResponseSchema):
    """
    User response model with automatic UUID encoding.
    """
    uuid: str  # This will automatically contain the encoded UUID
    username: str
    is_active: bool
    is_verified: bool
    is_onboarded: bool = False
    meta_data: Optional[Dict[str, Any]] = None
    profile_picture: Optional[str] = None
    language: Optional[str] = None

class Token(BaseModel):
    """
    Token response model for authentication.
    """
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

class TokenData(BaseModel):
    """
    Token data model for JWT payload.
    """
    email: Optional[str] = None

class RefreshToken(BaseModel):
    """
    Refresh token model for token refresh requests.
    """
    refresh_token: str

class ForgotPasswordRequest(BaseModel):
    """
    Forgot password request model.
    """
    email: EmailStr

class PasswordResetRequest(BaseModel):
    """
    Password reset request model.
    """
    email: EmailStr
    otp_code: str
    new_password: str

class ForgotPasswordResponse(BaseModel):
    """
    Forgot password response model.
    """
    message: str
    email: str

class PasswordResetResponse(BaseModel):
    """
    Password reset response model.
    """
    message: str
    email: str

class EmailCheckRequest(BaseModel):
    """
    Email check request model.
    """
    email: EmailStr

class EmailCheckResponse(BaseModel):
    """
    Email check response model.
    """
    exists: bool
    message: str
