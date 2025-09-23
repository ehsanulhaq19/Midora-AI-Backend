from pydantic import BaseModel, field_validator, EmailStr
from typing import Optional, Dict, Any
from datetime import datetime
from app.schemas.base import BaseModelResponse

class SSOProviderResponse(BaseModelResponse):
    """
    SSO Provider response schema.
    
    This schema represents the response data for SSO provider information.
    """
    provider: str
    provider_user_id: str
    name: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    picture_url: Optional[str] = None
    is_active: bool

class SSOProviderCreate(BaseModel):
    """
    SSO Provider creation schema.
    
    This schema represents the data required to create a new SSO provider.
    """
    user_id: int
    provider: str
    provider_user_id: str
    email: EmailStr
    name: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    picture_url: Optional[str] = None
    provider_metadata: Optional[Dict[str, Any]] = None

    @field_validator('provider')
    @classmethod
    def validate_provider(cls, v):
        """
        Validate provider field.
        
        Args:
            v: Provider value
            
        Returns:
            str: Validated provider value
            
        Raises:
            ValueError: If provider is not supported
        """
        allowed_providers = ['google', 'microsoft', 'github']
        if v not in allowed_providers:
            raise ValueError(f'Provider must be one of: {", ".join(allowed_providers)}')
        return v

class SSOProviderUpdate(BaseModel):
    """
    SSO Provider update schema.
    
    This schema represents the data that can be updated for an SSO provider.
    """
    name: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    picture_url: Optional[str] = None
    is_active: Optional[bool] = None
    provider_metadata: Optional[Dict[str, Any]] = None

class SSOAuthRequest(BaseModel):
    """
    SSO Authentication request schema.
    
    This schema represents the request data for SSO authentication.
    """
    provider: str
    code: Optional[str] = None
    state: Optional[str] = None

    @field_validator('provider')
    @classmethod
    def validate_provider(cls, v):
        """
        Validate provider field.
        
        Args:
            v: Provider value
            
        Returns:
            str: Validated provider value
            
        Raises:
            ValueError: If provider is not supported
        """
        allowed_providers = ['google', 'microsoft', 'github']
        if v not in allowed_providers:
            raise ValueError(f'Provider must be one of: {", ".join(allowed_providers)}')
        return v

class SSOUserResponse(BaseModel):
    """
    SSO User response schema.
    
    This schema represents the user data in SSO authentication response.
    """
    uuid: str
    email: str
    username: str
    first_name: str
    last_name: str
    is_active: bool
    is_verified: bool
    user_type: str
    sso_provider: 'SSOProviderResponse'

class SSOAuthResponse(BaseModel):
    """
    SSO Authentication response schema.
    
    This schema represents the response data for SSO authentication.
    """
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: SSOUserResponse

class SSOProviderInfo(BaseModel):
    """
    SSO Provider information schema.
    
    This schema represents the provider information from external SSO services.
    """
    provider_user_id: str
    email: EmailStr
    name: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    picture_url: Optional[str] = None
    provider_metadata: Optional[Dict[str, Any]] = None

