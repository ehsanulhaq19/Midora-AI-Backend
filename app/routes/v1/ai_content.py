"""
AI Content Generation Routes
FastAPI routes for AI content generation with simplified routing
"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any
from app.services.ai_routing_service import AIRoutingService
from app.services.auth_service import AuthService
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.core.database import get_db
from sqlalchemy.orm import Session
from app.constants.error_types import (
    ERROR_CONTENT_GENERATION_FAILED, 
    ERROR_INVALID_TOKEN
)
from app.utils.error_handler import create_error_response

router = APIRouter()
security = HTTPBearer()
ai_routing_service = AIRoutingService()

class ContentGenerationRequest(BaseModel):
    """Request model for content generation"""
    query: str


class ContentGenerationResponse(BaseModel):
    """Response model for content generation"""
    success: bool
    content: Optional[str]
    error: Optional[str]
    model_used: str
    query_category: Optional[str]
    category_confidence: Optional[float]
    selected_provider: Optional[str]
    selected_model: Optional[str]


@router.post("/generate", response_model=ContentGenerationResponse)
async def generate_content(
    request: ContentGenerationRequest,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Generate AI content with simplified routing
    
    This endpoint:
    1. Categorizes the user query using query category service
    2. Routes to appropriate AI provider based on category
    3. Uses default models for each provider
    4. Returns generated content with metadata
    """
    auth_service = AuthService(db)
    current_user = auth_service.get_current_user(credentials.credentials)
    
    if not current_user:
        raise HTTPException(
            status_code=401,
            detail=create_error_response(
                ERROR_INVALID_TOKEN,
                "Invalid or expired token",
                error_id="AI_GEN_001"
            )
        )
    
    result = await ai_routing_service.generate_content(
        user_query=request.query,
        max_output_tokens=4000
    )
    
    if result.get("error"):
        raise HTTPException(
            status_code=400,
            detail=result
        )
    
    return ContentGenerationResponse(**result) 