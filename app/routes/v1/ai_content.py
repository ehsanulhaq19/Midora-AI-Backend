"""
AI Content Generation Routes
FastAPI routes for AI content generation with smart model switching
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
    ERROR_INVALID_TOKEN,
    ERROR_COST_ESTIMATION_FAILED
)

router = APIRouter()
security = HTTPBearer()
ai_routing_service = AIRoutingService()

class ContentGenerationRequest(BaseModel):
    """Request model for content generation"""
    query: str


class ContentGenerationResponse(BaseModel):
    """Response model for content generation"""
    content: Optional[str]
    error: Optional[str]
    model_used: str
    query_category: Optional[str]
    category_confidence: Optional[float]
    selected_provider: Optional[str]
    selected_model: Optional[str]
    plan_info: Optional[Dict[str, Any]]
    cost_optimization: Optional[Dict[str, Any]]
    plan_warning: Optional[bool]
    plan_critical: Optional[bool]
    used_fallback: Optional[bool]
    used_cost_effective_fallback: Optional[bool]
    is_unethical: Optional[bool]
    plan_exceeded: Optional[bool]


@router.post("/generate", response_model=ContentGenerationResponse)
async def generate_content(
    request: ContentGenerationRequest,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Generate AI content with intelligent model routing and cost optimization
    
    This endpoint:
    1. Categorizes the user query using DeepSeek
    2. Checks user's subscription plan and usage
    3. Selects the optimal AI model based on category and cost
    4. Generates content with fallback mechanisms
    5. Returns comprehensive response with metadata
    """
    auth_service = AuthService(db)
    current_user = auth_service.get_current_user(credentials.credentials)
    
    if not current_user:
        raise HTTPException(
            status_code=401,
            detail={
                "success": False,
                "error": {
                    "type": ERROR_INVALID_TOKEN,
                    "message": "Invalid or expired token",
                    "status_code": 401,
                    "error_id": "AI_GEN_001"
                }
            }
        )
        
    user_data = {
        "id": current_user.get("id"),
        "email": current_user.get("email"),
        "subscription_plan": current_user.get("subscription_plan", "lite"),
        "current_monthly_usage": current_user.get("current_monthly_usage", 0.0)
    }
    
    result = await ai_routing_service.generate_content(
        user=user_data,
        user_query=request.query,
        max_output_tokens=4000
    )
    
    return ContentGenerationResponse(**result) 