from pydantic import BaseModel
from typing import List, Optional

class OnboardingRequest(BaseModel):
    """
    Onboarding request model for updating user profile information.
    """ 
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    profession: Optional[List[str]] = None

class OnboardingResponse(BaseModel):
    """
    Onboarding response model.
    """
    message: str
    is_onboarded: bool
