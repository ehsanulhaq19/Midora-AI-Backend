from datetime import datetime, timedelta
from typing import Optional, Dict, Any, Union
from sqlalchemy.orm import Session
import requests
import json
from urllib.parse import urlencode

from app.core.config import settings
from app.models.sso_provider import SSOProvider, SSO_PROVIDER_GOOGLE, SSO_PROVIDER_MICROSOFT, SSO_PROVIDER_GITHUB
from app.models.user import User, USER_TYPE_USER
from app.repositories.sso_provider_repository import SSOProviderRepository
from app.repositories.user_repository import UserRepository
from app.services.auth_service import AuthService
from app.services.uuid_service import uuid_service
from app.schemas.sso import SSOProviderInfo, SSOProviderCreate
from app.utils.response_handler import create_error_response
from app.constants.error_types import (
    ERROR_INVALID_INPUT,
    ERROR_USER_NOT_FOUND,
    ERROR_EMAIL_ALREADY_REGISTERED,
    ERROR_EXTERNAL_SERVICE_ERROR,
    ERROR_INTERNAL_SERVER_ERROR,
    ERROR_ACCOUNT_DELETED
)

class SSOService:
    """
    SSO service for handling Single Sign-On authentication with Google and Microsoft.
    
    This service manages OAuth flows, user creation/authentication, and SSO provider management.
    """
    
    def __init__(self, db: Session):
        """
        Initialize SSOService with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.sso_repository = SSOProviderRepository(db)
        self.user_repository = UserRepository(db)
        self.auth_service = AuthService(db)

    def get_google_auth_url(self, state: Optional[str] = None) -> str:
        """
        Generate Google OAuth authorization URL.
        
        Args:
            state: Optional state parameter for CSRF protection
            
        Returns:
            str: Google OAuth authorization URL
        """
        params = {
            'client_id': settings.google_client_id,
            'redirect_uri': settings.google_redirect_uri,
            'scope': 'openid email profile',
            'response_type': 'code',
            'access_type': 'offline',
            'prompt': 'consent'
        }
        
        if state:
            params['state'] = state
            
        base_url = 'https://accounts.google.com/o/oauth2/v2/auth'
        return f"{base_url}?{urlencode(params)}"

    def get_microsoft_auth_url(self, state: Optional[str] = None) -> str:
        """
        Generate Microsoft OAuth authorization URL.
        
        Args:
            state: Optional state parameter for CSRF protection
            
        Returns:
            str: Microsoft OAuth authorization URL
        """
        params = {
            'client_id': settings.microsoft_client_id,
            'response_type': 'code',
            'redirect_uri': settings.microsoft_redirect_uri,
            'scope': 'openid profile email offline_access User.Read',
            'response_mode': 'query',
            'state': state or 'default'
        }
        
        base_url = f'https://login.microsoftonline.com/{settings.microsoft_tenant_id}/oauth2/v2.0/authorize'
        return f"{base_url}?{urlencode(params)}"

    def get_github_auth_url(self, state: Optional[str] = None) -> str:
        """
        Generate GitHub OAuth authorization URL.
        
        Args:
            state: Optional state parameter for CSRF protection
            
        Returns:
            str: GitHub OAuth authorization URL
        """
        params = {
            'client_id': settings.github_client_id,
            'redirect_uri': settings.github_redirect_uri,
            'scope': 'user:email',
            'response_type': 'code',
            'state': state or 'default'
        }
        
        base_url = 'https://github.com/login/oauth/authorize'
        return f"{base_url}?{urlencode(params)}"

    def exchange_google_code_for_token(self, code: str) -> Dict[str, Any]:
        """
        Exchange Google authorization code for access token.
        
        Args:
            code: Authorization code from Google
            
        Returns:
            Dict[str, Any]: Token response from Google
            
        Raises:
            Exception: If token exchange fails
        """
        token_url = 'https://oauth2.googleapis.com/token'
        data = {
            'client_id': settings.google_client_id,
            'client_secret': settings.google_client_secret,
            'code': code,
            'grant_type': 'authorization_code',
            'redirect_uri': settings.google_redirect_uri
        }
        
        response = requests.post(token_url, data=data)
        response.raise_for_status()
        return response.json()

    def exchange_microsoft_code_for_token(self, code: str) -> Dict[str, Any]:
        """
        Exchange Microsoft authorization code for access token.
        
        Args:
            code: Authorization code from Microsoft
            
        Returns:
            Dict[str, Any]: Token response from Microsoft
            
        Raises:
            Exception: If token exchange fails
        """
        token_url = f'https://login.microsoftonline.com/{settings.microsoft_tenant_id}/oauth2/v2.0/token'
        data = {
            'client_id': settings.microsoft_client_id,
            'client_secret': settings.microsoft_client_secret,
            'code': code,
            'grant_type': 'authorization_code',
            'redirect_uri': settings.microsoft_redirect_uri,
            'scope': 'openid profile email offline_access User.Read'
        }

        print("data = ", data)
        print("token_url = ", token_url)
        headers = {"Content-Type": "application/x-www-form-urlencoded"}

        response = requests.post(token_url, data=data, headers=headers)
        print("response = ", response.json())
        response.raise_for_status()
        return response.json()

    def exchange_github_code_for_token(self, code: str) -> Dict[str, Any]:
        """
        Exchange GitHub authorization code for access token.
        
        Args:
            code: Authorization code from GitHub
            
        Returns:
            Dict[str, Any]: Token response from GitHub
            
        Raises:
            Exception: If token exchange fails
        """
        token_url = 'https://github.com/login/oauth/access_token'
        data = {
            'client_id': settings.github_client_id,
            'client_secret': settings.github_client_secret,
            'code': code,
            'redirect_uri': settings.github_redirect_uri
        }
        
        headers = {
            'Accept': 'application/json',
            'Content-Type': 'application/x-www-form-urlencoded'
        }
        
        response = requests.post(token_url, data=data, headers=headers)
        response.raise_for_status()
        return response.json()

    def get_google_user_info(self, access_token: str) -> SSOProviderInfo:
        """
        Get user information from Google using access token.
        
        Args:
            access_token: Google access token
            
        Returns:
            SSOProviderInfo: User information from Google
            
        Raises:
            Exception: If user info retrieval fails
        """
        user_info_url = 'https://www.googleapis.com/oauth2/v2/userinfo'
        headers = {'Authorization': f'Bearer {access_token}'}
        
        response = requests.get(user_info_url, headers=headers)
        response.raise_for_status()
        user_data = response.json()
        
        return SSOProviderInfo(
            provider_user_id=user_data['id'],
            email=user_data['email'],
            name=user_data.get('name'),
            first_name=user_data.get('given_name'),
            last_name=user_data.get('family_name'),
            picture_url=user_data.get('picture'),
            provider_metadata=user_data
        )

    def get_microsoft_user_info(self, access_token: str) -> SSOProviderInfo:
        """
        Get user information from Microsoft using access token.
        
        Args:
            access_token: Microsoft access token
            
        Returns:
            SSOProviderInfo: User information from Microsoft
            
        Raises:
            Exception: If user info retrieval fails
        """
        user_info_url = 'https://graph.microsoft.com/v1.0/me'
        headers = {'Authorization': f'Bearer {access_token}'}
        
        response = requests.get(user_info_url, headers=headers)
        response.raise_for_status()
        user_data = response.json()
        
        return SSOProviderInfo(
            provider_user_id=user_data['id'],
            email=user_data['mail'] or user_data.get('userPrincipalName'),
            name=user_data.get('displayName'),
            first_name=user_data.get('givenName'),
            last_name=user_data.get('surname'),
            picture_url=None,  # Microsoft Graph doesn't provide profile picture in basic profile
            provider_metadata=user_data
        )

    def get_github_user_info(self, access_token: str) -> SSOProviderInfo:
        """
        Get user information from GitHub using access token.
        
        Args:
            access_token: GitHub access token
            
        Returns:
            SSOProviderInfo: User information from GitHub
            
        Raises:
            Exception: If user info retrieval fails
        """
        # Get user profile information
        user_info_url = 'https://api.github.com/user'
        headers = {'Authorization': f'token {access_token}'}
        
        response = requests.get(user_info_url, headers=headers)
        response.raise_for_status()
        user_data = response.json()
        
        # Get user email (GitHub requires separate API call for email)
        email_url = 'https://api.github.com/user/emails'
        email_response = requests.get(email_url, headers=headers)
        email_response.raise_for_status()
        emails = email_response.json()
        
        # Find primary email
        primary_email = None
        for email in emails:
            if email.get('primary', False):
                primary_email = email['email']
                break
        
        # If no primary email found, use the first email
        if not primary_email and emails:
            primary_email = emails[0]['email']
        
        # If still no email, use the email from user profile (might be null)
        if not primary_email:
            primary_email = user_data.get('email')
        
        # Parse name into first and last name
        name = user_data.get('name', '')
        name_parts = name.split(' ', 1) if name else ['', '']
        first_name = name_parts[0] if name_parts else ''
        last_name = name_parts[1] if len(name_parts) > 1 else ''
        
        return SSOProviderInfo(
            provider_user_id=str(user_data['id']),
            email=primary_email,
            name=user_data.get('name'),
            first_name=first_name,
            last_name=last_name,
            picture_url=user_data.get('avatar_url'),
            provider_metadata=user_data
        )

    def authenticate_with_google(self, code: str) -> Dict[str, Any]:
        """
        Authenticate user with Google OAuth.
        
        Args:
            code: Authorization code from Google
            
        Returns:
            Dict[str, Any]: Authentication response with tokens and user info
        """
        try:
            print("code = ", code)
            # Exchange code for token
            token_response = self.exchange_google_code_for_token(code)
            access_token = token_response['access_token']
            print("access_token = ", access_token)
            # Get user info
            user_info = self.get_google_user_info(access_token)
            print("user_info = ", user_info)
            # Process authentication
            return self._process_sso_authentication(SSO_PROVIDER_GOOGLE, user_info)
            
        except requests.RequestException as e:
            return create_error_response(
                error_type=ERROR_EXTERNAL_SERVICE_ERROR,
                custom_message=f"Google authentication failed: {str(e)}",
                error_id="GOOGLE_SSO_001"
            )
        except Exception as e:
            return create_error_response(
                error_type=ERROR_INTERNAL_SERVER_ERROR,
                custom_message=f"Google authentication error: {str(e)}",
                error_id="GOOGLE_SSO_002"
            )

    def authenticate_with_microsoft(self, code: str) -> Dict[str, Any]:
        """
        Authenticate user with Microsoft OAuth.
        
        Args:
            code: Authorization code from Microsoft
            
        Returns:
            Dict[str, Any]: Authentication response with tokens and user info
        """
        try:
            print("code = ", code)
            # Exchange code for token
            token_response = self.exchange_microsoft_code_for_token(code)
            access_token = token_response['access_token']
            print("access_token = ", access_token)
            # Get user info
            user_info = self.get_microsoft_user_info(access_token)
            print("user_info = ", user_info)
            # Process authentication
            return self._process_sso_authentication(SSO_PROVIDER_MICROSOFT, user_info)
            
        except requests.RequestException as e:
            return create_error_response(
                error_type=ERROR_EXTERNAL_SERVICE_ERROR,
                custom_message=f"Microsoft authentication failed: {str(e)}",
                error_id="MICROSOFT_SSO_001"
            )
        except Exception as e:
            return create_error_response(
                error_type=ERROR_INTERNAL_SERVER_ERROR,
                custom_message=f"Microsoft authentication error: {str(e)}",
                error_id="MICROSOFT_SSO_002"
            )

    def authenticate_with_github(self, code: str) -> Dict[str, Any]:
        """
        Authenticate user with GitHub OAuth.
        
        Args:
            code: Authorization code from GitHub
            
        Returns:
            Dict[str, Any]: Authentication response with tokens and user info
        """
        try:
            print("code = ", code)
            # Exchange code for token
            token_response = self.exchange_github_code_for_token(code)
            access_token = token_response['access_token']
            print("access_token = ", access_token)
            # Get user info
            user_info = self.get_github_user_info(access_token)
            print("user_info = ", user_info)
            # Process authentication
            return self._process_sso_authentication(SSO_PROVIDER_GITHUB, user_info)
            
        except requests.RequestException as e:
            return create_error_response(
                error_type=ERROR_EXTERNAL_SERVICE_ERROR,
                custom_message=f"GitHub authentication failed: {str(e)}",
                error_id="GITHUB_SSO_001"
            )
        except Exception as e:
            return create_error_response(
                error_type=ERROR_INTERNAL_SERVER_ERROR,
                custom_message=f"GitHub authentication error: {str(e)}",
                error_id="GITHUB_SSO_002"
            )

    def _process_sso_authentication(self, provider: str, user_info: SSOProviderInfo) -> Dict[str, Any]:
        """
        Process SSO authentication for any provider.
        
        Args:
            provider: SSO provider name
            user_info: User information from provider
            
        Returns:
            Dict[str, Any]: Authentication response with tokens and user info
        """
        try:
            # Check if SSO provider already exists
            existing_sso = self.sso_repository.get_sso_provider_by_provider_user_id(
                provider, user_info.provider_user_id
            )
            
            if existing_sso:
                # User exists, authenticate them
                user = self.user_repository.get_user_by_id(existing_sso.user_id)
                if not user:
                    return create_error_response(
                        error_type=ERROR_USER_NOT_FOUND,
                        error_id="SSO_AUTH_001"
                    )
                
                # Check if user account is deleted
                if user.deleted_at is not None:
                    return create_error_response(
                        error_type=ERROR_ACCOUNT_DELETED,
                        custom_message="Your account has been deleted. Please contact support for assistance.",
                        error_id="SSO_AUTH_004"
                    )
                
                # Update SSO provider info if needed
                self._update_sso_provider_info(existing_sso, user_info)
                
            else:
                # Check if user with this email already exists
                existing_user = self.user_repository.get_user_by_email(user_info.email)
                
                if existing_user:
                    # Check if user account is deleted
                    if existing_user.deleted_at is not None:
                        return create_error_response(
                            error_type=ERROR_ACCOUNT_DELETED,
                            custom_message="Your account has been deleted. Please contact support for assistance.",
                            error_id="SSO_AUTH_005"
                        )
                    
                    # User exists but not linked to this SSO provider
                    # Create SSO provider link
                    sso_data = {
                        'user_id': existing_user.id,
                        'provider': provider,
                        'provider_user_id': user_info.provider_user_id,
                        'email': user_info.email,
                        'name': user_info.name,
                        'first_name': user_info.first_name,
                        'last_name': user_info.last_name,
                        'picture_url': user_info.picture_url,
                        'provider_metadata': user_info.provider_metadata
                    }
                    self.sso_repository.create_sso_provider(sso_data)
                    user = existing_user
                else:
                    # Create new user and SSO provider
                    user = self._create_user_from_sso(user_info)
                    if not user:
                        return create_error_response(
                            error_type=ERROR_INTERNAL_SERVER_ERROR,
                            custom_message="Failed to create user from SSO",
                            error_id="SSO_AUTH_002"
                        )
                    
                    sso_data = {
                        'user_id': user.id,
                        'provider': provider,
                        'provider_user_id': user_info.provider_user_id,
                        'email': user_info.email,
                        'name': user_info.name,
                        'first_name': user_info.first_name,
                        'last_name': user_info.last_name,
                        'picture_url': user_info.picture_url,
                        'provider_metadata': user_info.provider_metadata
                    }
                    self.sso_repository.create_sso_provider(sso_data)
            
            # Generate JWT tokens
            access_token = self.auth_service.create_access_token(data={"sub": user.email})
            refresh_token = self.auth_service.create_refresh_token(data={"sub": user.email})
            
            # Update user tokens
            access_token_hash = self.auth_service.hash_token(access_token)
            refresh_token_hash = self.auth_service.hash_token(refresh_token)
            access_expires = datetime.utcnow() + timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
            refresh_expires = datetime.utcnow() + timedelta(minutes=settings.JWT_REFRESH_EXPIRE_MINUTES)
            
            self.user_repository.update_user_tokens(
                user.id, access_token_hash, refresh_token_hash, access_expires, refresh_expires
            )
            
            # Get SSO provider info for response
            sso_provider = self.sso_repository.get_sso_provider_by_provider_user_id(
                provider, user_info.provider_user_id
            )
            
            # Prepare user response data
            user_dict = user.to_dict()
            sso_provider_dict = sso_provider.to_dict()
            
            return {
                "success": True,
                "data": {
                    "access_token": access_token,
                    "refresh_token": refresh_token,
                    "token_type": "bearer",
                    "user": {
                        "uuid": user_dict["encoded_uuid"],
                        "email": user.email,
                        "username": user.username,
                        "first_name": user.first_name,
                        "last_name": user.last_name,
                        "is_active": user.is_active,
                        "is_verified": user.is_verified,
                        "user_type": "user" if user.user_type == USER_TYPE_USER else "bot",
                        "sso_provider": {
                            "uuid": sso_provider_dict["encoded_uuid"],
                            "provider": sso_provider.provider,
                            "provider_user_id": sso_provider.provider_user_id,
                            "name": sso_provider.name,
                            "first_name": sso_provider.first_name,
                            "last_name": sso_provider.last_name,
                            "picture_url": sso_provider.picture_url,
                            "is_active": sso_provider.is_active
                        }
                    }
                }
            }
            
        except Exception as e:
            return create_error_response(
                error_type=ERROR_INTERNAL_SERVER_ERROR,
                custom_message=f"SSO authentication processing failed: {str(e)}",
                error_id="SSO_AUTH_003"
            )

    def _create_user_from_sso(self, user_info: SSOProviderInfo) -> Optional[User]:
        """
        Create a new user from SSO provider information.
        
        Args:
            user_info: User information from SSO provider
            
        Returns:
            Optional[User]: Created user object or None if creation fails
        """
        try:
            # Generate username from name
            username = self.user_repository.generate_unique_username(
                user_info.first_name or "User",
                user_info.last_name or "Name"
            )
            
            default_password = "Midora@123!"
            
            # Create user data
            user_data = {
                'email': user_info.email,
                'username': username,
                'first_name': user_info.first_name or "User",
                'last_name': user_info.last_name or "Name",
                'hashed_password': self.user_repository.get_password_hash(default_password),
                'is_active': True,
                'is_verified': True,
                'is_onboarded': False,
                'user_type': USER_TYPE_USER,
                'language': DEFAULT_LANGUAGE,
                'meta_data': {
                    'sso_created': True,
                    'created_via': 'sso'
                }
            }
            
            return self.user_repository.create_user_with_data(user_data)
            
        except Exception as e:
            return None

    def _update_sso_provider_info(self, sso_provider: SSOProvider, user_info: SSOProviderInfo) -> None:
        """
        Update SSO provider information if it has changed.
        
        Args:
            sso_provider: Existing SSO provider object
            user_info: Updated user information from provider
        """
        update_data = {}
        
        if sso_provider.name != user_info.name:
            update_data['name'] = user_info.name
        if sso_provider.first_name != user_info.first_name:
            update_data['first_name'] = user_info.first_name
        if sso_provider.last_name != user_info.last_name:
            update_data['last_name'] = user_info.last_name
        if sso_provider.picture_url != user_info.picture_url:
            update_data['picture_url'] = user_info.picture_url
        if sso_provider.provider_metadata != user_info.provider_metadata:
            update_data['provider_metadata'] = user_info.provider_metadata
        
        if update_data:
            self.sso_repository.update_sso_provider(sso_provider.id, update_data)

