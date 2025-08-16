from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime

class OTPVerificationRequest(BaseModel):
    """
    OTP verification request model.
    """
    email: EmailStr
    otp_code: str

class OTPRegenerationRequest(BaseModel):
    """
    OTP regeneration request model.
    """
    email: EmailStr

class OTPVerificationResponse(BaseModel):
    """
    OTP verification response model with user UUID.
    """
    message: str
    user_uuid: str
    email: str

class OTPRegenerationResponse(BaseModel):
    """
    OTP regeneration response model.
    """
    message: str
    email: str 