from pydantic import BaseModel
from typing import Optional, List

class SSOOnboardingRequest(BaseModel):
    """
    SSO onboarding request model for updating user profile information.
    """
    full_name: str
    profession: List[str]

class SSOOnboardingResponse(BaseModel):
    """
    SSO onboarding response model.
    """
    message: str
    is_onboarded: bool
