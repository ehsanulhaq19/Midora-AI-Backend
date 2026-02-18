from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.otp_service import OTPService
from app.schemas.otp import OTPVerificationRequest, OTPRegenerationRequest, OTPVerificationResponse, OTPRegenerationResponse
from app.schemas.response import SuccessResponse
from app.utils.response_handler import handle_service_response
from app.models.verify_token import VERIFY_TOKEN_TYPES

router = APIRouter()

@router.post("/registration/verify", response_model=SuccessResponse[OTPVerificationResponse])
async def verify_otp(verification_request: OTPVerificationRequest, db: Session = Depends(get_db)):
    """Verify OTP code for email verification"""
    otp_service = OTPService(db)
    result = otp_service.verify_otp(verification_request, VERIFY_TOKEN_TYPES["REGISTRATION"])
    
    # Handle service response and get the data
    verification_data = handle_service_response(result)
    
    return {
        "success": True,
        "data": verification_data
    }

@router.post("/registration/regenerate", response_model=SuccessResponse[OTPRegenerationResponse])
async def regenerate_otp(regeneration_request: OTPRegenerationRequest, db: Session = Depends(get_db)):
    """Regenerate OTP code for email verification"""
    otp_service = OTPService(db)
    result = otp_service.regenerate_otp(regeneration_request, VERIFY_TOKEN_TYPES["REGISTRATION"])
    
    # Handle service response and get the data
    regeneration_data = handle_service_response(result)
    
    return {
        "success": True,
        "data": regeneration_data
    } 