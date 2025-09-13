from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.auth_service import AuthService
from app.schemas.user import UserCreate, UserLogin, UserResponse, Token, RefreshToken
from app.schemas.user import ForgotPasswordRequest, PasswordResetRequest, ForgotPasswordResponse, PasswordResetResponse
from app.schemas.user import EmailCheckRequest, EmailCheckResponse
from app.schemas.response import SuccessResponse, SimpleSuccessResponse
from app.utils.response_handler import (
    handle_service_response, 
    create_message_response, 
    raise_http_exception,
    create_success_response
)
from app.constants.error_types import ERROR_INVALID_TOKEN

router = APIRouter()
security = HTTPBearer()

@router.post("/check-email", response_model=SuccessResponse[EmailCheckResponse])
async def check_email(request: EmailCheckRequest, db: Session = Depends(get_db)):
    """Check if email already exists in the system"""
    auth_service = AuthService(db)
    result = auth_service.check_email_exists(request.email)
    
    # Handle service response and get the data
    email_check_data = handle_service_response(result)
    
    return create_success_response(email_check_data)

@router.post("/register", response_model=SuccessResponse[UserResponse])
async def register(user_data: UserCreate, db: Session = Depends(get_db)):
    """Register a new user"""
    auth_service = AuthService(db)
    result = auth_service.register_user(user_data)
    
    # Handle service response and get the data
    user_data = handle_service_response(result)
    
    return create_success_response(user_data)

@router.post("/login", response_model=SuccessResponse[Token])
async def login(user_data: UserLogin, db: Session = Depends(get_db)):
    """Login user and return access and refresh tokens"""
    auth_service = AuthService(db)
    result = auth_service.login_user(user_data)
    
    # Handle service response and get the data
    token_data = handle_service_response(result)
    
    return create_success_response(token_data)

@router.post("/refresh", response_model=SuccessResponse[Token])
async def refresh_token(refresh_token_data: RefreshToken, db: Session = Depends(get_db)):
    """Refresh access token using refresh token"""
    auth_service = AuthService(db)
    result = auth_service.refresh_access_token(refresh_token_data)
    
    # Handle service response and get the data
    token_data = handle_service_response(result)
    
    return create_success_response(token_data)

@router.post("/logout", response_model=SimpleSuccessResponse)
async def logout(credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    """Logout user by clearing tokens"""
    auth_service = AuthService(db)
    result = auth_service.logout_user(credentials.credentials)
    
    # Handle service response and get the data
    logout_data = handle_service_response(result)
    
    return create_success_response(logout_data)

@router.get("/me", response_model=SuccessResponse[UserResponse])
async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    """Get current user information"""
    auth_service = AuthService(db)
    user_info = auth_service.get_current_user(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="USER_001"
        )
    
    user = auth_service.user_repository.get_user_by_id(user_info["id"])
    user_dict = user.to_dict()
    user_response = UserResponse(**user_dict)
    
    return create_success_response(user_response)

@router.post("/forgot-password", response_model=SuccessResponse[ForgotPasswordResponse])
async def forgot_password(request: ForgotPasswordRequest, db: Session = Depends(get_db)):
    """Initiate forgot password process by sending OTP to user's email"""
    auth_service = AuthService(db)
    result = auth_service.forgot_password(request.email)
    
    # Handle service response and get the data
    forgot_password_data = handle_service_response(result)
    
    return create_success_response(forgot_password_data)

@router.post("/reset-password", response_model=SuccessResponse[PasswordResetResponse])
async def reset_password(request: PasswordResetRequest, db: Session = Depends(get_db)):
    """Reset user password using OTP verification"""
    auth_service = AuthService(db)
    result = auth_service.reset_password(request.email, request.otp_code, request.new_password)
    
    # Handle service response and get the data
    reset_password_data = handle_service_response(result)
    
    return create_success_response(reset_password_data)
