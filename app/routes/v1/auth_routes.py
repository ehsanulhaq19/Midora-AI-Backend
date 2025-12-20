from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from urllib.parse import urlencode
from app.core.database import get_db
from app.core.config import settings
from app.services.auth_service import AuthService
from app.services.sso_service import SSOService
from app.services.onboarding_service import OnboardingService
from app.schemas.user import UserCreate, UserLogin, UserResponse, Token, RefreshToken
from app.schemas.user import ForgotPasswordRequest, PasswordResetRequest, ForgotPasswordResponse, PasswordResetResponse
from app.schemas.user import EmailCheckRequest, EmailCheckResponse
from app.schemas.sso import SSOAuthRequest, SSOAuthResponse
from app.schemas.onboarding import OnboardingRequest, OnboardingResponse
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

# SSO Routes

@router.get("/google/auth-url")
async def get_google_auth_url(state: str = None):
    """
    Get Google OAuth authorization URL for SSO login.
    
    Args:
        state: Optional state parameter for CSRF protection
        
    Returns:
        dict: Google OAuth authorization URL
    """
    sso_service = SSOService(None)  # We don't need DB for URL generation
    auth_url = sso_service.get_google_auth_url(state)
    
    return create_success_response({
        "auth_url": auth_url,
        "provider": "google"
    })

@router.get("/microsoft/auth-url")
async def get_microsoft_auth_url(state: str = None):
    """
    Get Microsoft OAuth authorization URL for SSO login.
    
    Args:
        state: Optional state parameter for CSRF protection
        
    Returns:
        dict: Microsoft OAuth authorization URL
    """
    sso_service = SSOService(None)  # We don't need DB for URL generation
    auth_url = sso_service.get_microsoft_auth_url(state)
    
    return create_success_response({
        "auth_url": auth_url,
        "provider": "microsoft"
    })

@router.get("/github/auth-url")
async def get_github_auth_url(state: str = None):
    """
    Get GitHub OAuth authorization URL for SSO login.
    
    Args:
        state: Optional state parameter for CSRF protection
        
    Returns:
        dict: GitHub OAuth authorization URL
    """
    sso_service = SSOService(None)  # We don't need DB for URL generation
    auth_url = sso_service.get_github_auth_url(state)
    
    return create_success_response({
        "auth_url": auth_url,
        "provider": "github"
    })

@router.get("/google/callback")
async def google_sso_callback(code: str, state: str = None, db: Session = Depends(get_db)):
    """
    Handle Google OAuth callback and authenticate user.
    
    Args:
        code: Authorization code from Google
        state: Optional state parameter for CSRF protection
        db: Database session
        
    Returns:
        RedirectResponse: Redirect to frontend with tokens in query params
    """
    try:
        sso_service = SSOService(db)
        result = sso_service.authenticate_with_google(code)
        
        # Check if result is an error response
        if isinstance(result, dict) and "success" in result and not result["success"]:
            frontend_url = f"{settings.frontend_web_app_url}/signup"
            query_params = {
                "error": "sso_error",
                "error_type": result.get("error_type", "SSO_ERROR"),
                "error_message": result.get("error_message", "SSO authentication failed")
            }
            redirect_url = f"{frontend_url}?{urlencode(query_params)}"
            return RedirectResponse(url=redirect_url, status_code=302)
        
        # Handle service response and get the data
        auth_data = handle_service_response(result)
        
        # Redirect to frontend with tokens in query parameters
        frontend_url = f"{settings.frontend_web_app_url}/signup"
        query_params = {
            "access_token": auth_data["access_token"],
            "refresh_token": auth_data["refresh_token"],
            "auth_method": "google"
        }
        
        redirect_url = f"{frontend_url}?{urlencode(query_params)}"
        return RedirectResponse(url=redirect_url, status_code=302)
        
    except Exception as e:
        # Redirect to frontend with error
        frontend_url = f"{settings.frontend_web_app_url}/signup"
        query_params = {
            "error": "sso_error",
            "error_type": "SSO_ERROR",
            "error_message": str(e)
        }
        
        redirect_url = f"{frontend_url}?{urlencode(query_params)}"
        return RedirectResponse(url=redirect_url, status_code=302)

@router.get("/microsoft/callback")
async def microsoft_sso_callback(code: str, state: str = None, db: Session = Depends(get_db)):
    """
    Handle Microsoft OAuth callback and authenticate user.
    
    Args:
        code: Authorization code from Microsoft
        state: Optional state parameter for CSRF protection
        db: Database session
        
    Returns:
        RedirectResponse: Redirect to frontend with tokens in query params
    """
    try:
        sso_service = SSOService(db)
        result = sso_service.authenticate_with_microsoft(code)
        
        # Check if result is an error response
        if isinstance(result, dict) and "success" in result and not result["success"]:
            frontend_url = f"{settings.frontend_web_app_url}/signup"
            query_params = {
                "error": "sso_error",
                "error_type": result.get("error_type", "SSO_ERROR"),
                "error_message": result.get("error_message", "SSO authentication failed")
            }
            redirect_url = f"{frontend_url}?{urlencode(query_params)}"
            return RedirectResponse(url=redirect_url, status_code=302)
        
        # Handle service response and get the data
        auth_data = handle_service_response(result)
        
        # Redirect to frontend with tokens in query parameters
        frontend_url = f"{settings.frontend_web_app_url}/signup"
        query_params = {
            "access_token": auth_data["access_token"],
            "refresh_token": auth_data["refresh_token"],
            "auth_method": "microsoft"
        }
        
        redirect_url = f"{frontend_url}?{urlencode(query_params)}"
        return RedirectResponse(url=redirect_url, status_code=302)
        
    except Exception as e:
        # Redirect to frontend with error
        frontend_url = f"{settings.frontend_web_app_url}/signup"
        query_params = {
            "error": "sso_error",
            "error_type": "SSO_ERROR",
            "error_message": str(e)
        }
        
        redirect_url = f"{frontend_url}?{urlencode(query_params)}"
        return RedirectResponse(url=redirect_url, status_code=302)

@router.get("/github/callback")
async def github_sso_callback(code: str, state: str = None, db: Session = Depends(get_db)):
    """
    Handle GitHub OAuth callback and authenticate user.
    
    Args:
        code: Authorization code from GitHub
        state: Optional state parameter for CSRF protection
        db: Database session
        
    Returns:
        RedirectResponse: Redirect to frontend with tokens in query params
    """
    try:
        sso_service = SSOService(db)
        result = sso_service.authenticate_with_github(code)
        
        # Check if result is an error response
        if isinstance(result, dict) and "success" in result and not result["success"]:
            frontend_url = f"{settings.frontend_web_app_url}/signup"
            query_params = {
                "error": "sso_error",
                "error_type": result.get("error_type", "SSO_ERROR"),
                "error_message": result.get("error_message", "SSO authentication failed")
            }
            redirect_url = f"{frontend_url}?{urlencode(query_params)}"
            return RedirectResponse(url=redirect_url, status_code=302)
        
        # Handle service response and get the data
        auth_data = handle_service_response(result)
        
        # Redirect to frontend with tokens in query parameters
        frontend_url = f"{settings.frontend_web_app_url}/signup"
        query_params = {
            "access_token": auth_data["access_token"],
            "refresh_token": auth_data["refresh_token"],
            "auth_method": "github"
        }
        
        redirect_url = f"{frontend_url}?{urlencode(query_params)}"
        return RedirectResponse(url=redirect_url, status_code=302)
        
    except Exception as e:
        # Redirect to frontend with error
        frontend_url = f"{settings.frontend_web_app_url}/signup"
        query_params = {
            "error": "sso_error",
            "error_type": "SSO_ERROR",
            "error_message": str(e)
        }
        
        redirect_url = f"{frontend_url}?{urlencode(query_params)}"
        return RedirectResponse(url=redirect_url, status_code=302)

@router.post("/onboard", response_model=SuccessResponse[OnboardingResponse])
async def onboard_user(
    onboarding_data: OnboardingRequest,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Complete user onboarding by updating profile information.
    
    Args:
        onboarding_data: User onboarding data (full name and profession)
        credentials: JWT access token
        db: Database session
        
    Returns:
        SuccessResponse[OnboardingResponse]: Onboarding completion response
    """
    onboarding_service = OnboardingService(db)
    result = onboarding_service.onboard_user(credentials.credentials, onboarding_data)
    
    # Handle service response and get the data
    onboarding_data = handle_service_response(result)
    
    return create_success_response(onboarding_data)

@router.delete("/delete-account", response_model=SimpleSuccessResponse)
async def delete_account(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Soft delete the current user's account and cancel all active subscriptions.
    
    Args:
        credentials: JWT access token
        db: Database session
        
    Returns:
        SimpleSuccessResponse: Success response indicating account deletion
    """
    auth_service = AuthService(db)
    user_info = auth_service.get_current_user(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="DELETE_004"
        )
    
    result = auth_service.soft_delete_user(user_info["id"])
    
    delete_data = handle_service_response(result)
    
    return create_success_response(delete_data)
