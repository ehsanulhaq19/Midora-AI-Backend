"""
AI Models Routes
FastAPI routes for retrieving available AI models and their metadata
"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any, Union
from app.services.auth_service import AuthService
from app.constants.model_constants import ALL_MODELS
from app.constants.error_types import ERROR_INVALID_TOKEN
from app.utils.response_handler import raise_http_exception
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.core.database import get_db
from sqlalchemy.orm import Session
from app.schemas.response import SuccessResponse

router = APIRouter()
security = HTTPBearer()

class AIModelResponse(BaseModel):
    """Response model for AI model information"""
    model_name: str
    technical_name: str
    provider_name: str
    image_path: str
    capability: str
    input_cost_per_million: Union[float, str]
    output_cost_per_million: Union[float, str]
    generation_category: List[str]

@router.get("/models", response_model=SuccessResponse[List[AIModelResponse]])
async def get_ai_models(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get all available AI models with their metadata
    
    Returns a list of all available AI models from all providers including:
    - Model name and technical name
    - Provider information
    - Image path for provider logo
    - Capability description
    - Cost information
    - Generation categories
    
    Args:
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        List of AI model information
    """
    auth_service = AuthService(db)
    current_user = auth_service.get_current_user(credentials.credentials)
    
    if not current_user:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="AI_MODELS_001"
        )
    
    models = []
    
    for provider, provider_models in ALL_MODELS.items():
        for model in provider_models:
            models.append(AIModelResponse(
                model_name=model["model_name"],
                technical_name=model["api_model_name"],
                provider_name=model["provider"],
                image_path=model["image_path"],
                capability=model["capability"],
                input_cost_per_million=model["input_cost_per_million"],
                output_cost_per_million=model["output_cost_per_million"],
                generation_category=model["generation_category"]
            ))
    
    return {
        "success": True,
        "data": models
    }

@router.get("/models/{provider}", response_model=SuccessResponse[List[AIModelResponse]])
async def get_ai_models_by_provider(
    provider: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get AI models for a specific provider
    
    Args:
        provider: Provider name (OpenAI, Gemini, Claude, DeepSeek)
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        List of AI model information for the specified provider
    """
    auth_service = AuthService(db)
    current_user = auth_service.get_current_user(credentials.credentials)
    
    if not current_user:
        raise_http_exception(
            error_type=ERROR_INVALID_TOKEN,
            custom_message="Invalid or expired token",
            error_id="AI_MODELS_002"
        )
    
    if provider not in ALL_MODELS:
        raise_http_exception(
            error_type="INVALID_PROVIDER",
            custom_message=f"Provider '{provider}' not found",
            error_id="AI_MODELS_003"
        )
    
    models = []
    provider_models = ALL_MODELS[provider]
    
    for model in provider_models:
        models.append(AIModelResponse(
            model_name=model["model_name"],
            technical_name=model["api_model_name"],
            provider_name=model["provider"],
            image_path=model["image_path"],
            capability=model["capability"],
            input_cost_per_million=model["input_cost_per_million"],
            output_cost_per_million=model["output_cost_per_million"],
            generation_category=model["generation_category"]
        ))
    
    return {
        "success": True,
        "data": models
    }
