from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime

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

class UserLogin(BaseModel):
    """
    User login model with email and password.
    """
    email: EmailStr
    password: str

class UserResponse(UserBase):
    """
    User response model with UUID instead of ID for security.
    """
    uuid: str
    username: str
    is_active: bool
    is_verified: bool

    class Config:
        from_attributes = True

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
