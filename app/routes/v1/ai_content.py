"""
AI Content Generation Routes
FastAPI routes for AI content generation with simplified routing
"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any
from app.services.ai_routing_service import AIRoutingService
from app.services.auth_service import AuthService
from app.services.conversation_service import ConversationService
from app.services.message_service import MessageService
from app.services.bot_user_service import BotUserService
from app.services.uuid_service import UUIDService
from app.services.query_usage_service import QueryUsageService
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.core.database import get_db
from sqlalchemy.orm import Session
from app.constants.error_types import (
    ERROR_CONTENT_GENERATION_FAILED, 
    ERROR_INVALID_TOKEN,
    ERROR_BOT_USER_NOT_FOUND,
    ERROR_CONVERSATION_CREATION_FAILED,
    ERROR_MESSAGE_CREATION_FAILED,
    ERROR_INVALID_CONVERSATION_UUID,
    ERROR_UNETHICAL_CONTENT
)
from app.models.query_usage import STATUS_SUCCESS, STATUS_FAILURE, STATUS_DECLINED
from app.utils.error_handler import create_error_response

router = APIRouter()
security = HTTPBearer()
ai_routing_service = AIRoutingService()
uuid_service = UUIDService()

class ContentGenerationRequest(BaseModel):
    """Request model for content generation"""
    query: str
    conversation_uuid: Optional[str] = None


class ContentGenerationResponse(BaseModel):
    """Response model for content generation"""
    success: bool
    content: Optional[str]
    error: Optional[str]
    model_used: str
    query_category: Optional[str]
    # category_confidence: Optional[float]
    selected_provider: Optional[str]
    selected_model: Optional[str]
    conversation_uuid: Optional[str] = None


@router.post("/generate", response_model=ContentGenerationResponse)
async def generate_content(
    request: ContentGenerationRequest,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Generate AI content with simplified routing and conversation management
    
    This endpoint:
    1. Authenticates the user
    2. Creates a new conversation if conversation_uuid is not provided
    3. Categorizes the user query using query category service
    4. Routes to appropriate AI provider based on category
    5. Uses default models for each provider
    6. Saves user query and AI response as messages
    7. Returns generated content with metadata and conversation_uuid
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
    
    conversation_service = ConversationService(db)
    message_service = MessageService(db)
    bot_service = BotUserService(db)
    
    bot_user = bot_service.get_bot_user()
    if not bot_user:
        raise HTTPException(
            status_code=500,
            detail=create_error_response(
                ERROR_BOT_USER_NOT_FOUND,
                "Bot user not found in the system",
                error_id="AI_GEN_002"
            )
        )
    
    from app.repositories.user_repository import UserRepository
    user_repo = UserRepository(db)
    bot_user_obj = user_repo.get_user_by_email("bot@midora.ai")
    if not bot_user_obj:
        raise HTTPException(
            status_code=500,
            detail=create_error_response(
                ERROR_BOT_USER_NOT_FOUND,
                "Bot user not found in the system",
                error_id="AI_GEN_002"
            )
        )
    
    conversation_uuid = request.conversation_uuid
    conversation_original_uuid = None
    
    if not conversation_uuid:
        conversation_name = f"AI Chat - {request.query[:50]}..." if len(request.query) > 50 else f"AI Chat - {request.query}"
        
        conversation_result = conversation_service.create_conversation(
            name=conversation_name,
            created_by=current_user["id"],
            user_ids=[bot_user_obj.id]
        )
        
        if not conversation_result.get("success"):
            raise HTTPException(
                status_code=500,
                detail=create_error_response(
                    ERROR_CONVERSATION_CREATION_FAILED,
                    "Failed to create conversation",
                    error_id="AI_GEN_003"
                )
            )
        
        conversation_original_uuid = conversation_result["data"]["uuid"]
        conversation_uuid = conversation_result["data"]["encoded_uuid"]
    else:
        try:
            conversation_original_uuid = uuid_service.decode_uuid(conversation_uuid)
            from app.repositories.conversation_repository import ConversationRepository
            conv_repo = ConversationRepository(db)
            conversation = conv_repo.get_conversation_by_uuid(conversation_original_uuid)
            if not conversation:
                raise HTTPException(
                    status_code=404,
                    detail=create_error_response(
                        ERROR_INVALID_CONVERSATION_UUID,
                        "Conversation not found",
                        error_id="AI_GEN_004"
                    )
                )
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail=create_error_response(
                    ERROR_INVALID_CONVERSATION_UUID,
                    "Invalid conversation UUID format",
                    error_id="AI_GEN_005"
                )
            )
    
    user_message_result = message_service.create_message(
        content=request.query,
        sender_id=current_user["id"],
        conversation_uuid=conversation_original_uuid
    )
    
    if not user_message_result.get("success"):
        raise HTTPException(
            status_code=500,
            detail=create_error_response(
                ERROR_MESSAGE_CREATION_FAILED,
                "Failed to save user message",
                error_id="AI_GEN_006"
            )
        )
    
    result = await ai_routing_service.generate_content(
        user_query=request.query,
        max_output_tokens=4000
    )
    
    # Initialize query usage service
    query_usage_service = QueryUsageService(db)
    
    # Determine status based on result
    if result.get("error"):
        status = STATUS_FAILURE
    elif result.get("is_unethical"):
        status = STATUS_DECLINED
    else:
        status = STATUS_SUCCESS
    
    if result.get("error"):
        raise HTTPException(
            status_code=400,
            detail=result
        )
    
    ai_message_result = message_service.create_message(
        content=result.get("content", ""),
        sender_id=bot_user_obj.id,
        conversation_uuid=conversation_original_uuid
    )
    
    print("user_message_result = ", user_message_result, user_message_result.get("data"))
    # Create query usage record after AI message is created
    query_usage_result = query_usage_service.create_query_usage_record(
        user_id=current_user["id"],
        input_content=request.query,
        output_content=result.get("content", ""),
        selected_model=result.get("selected_model", "unknown"),
        selected_provider=result.get("selected_provider", "unknown"),
        query_category=result.get("query_category", "unknown"),
        model_selection_type=0,  # Auto selection
        input_message_id=user_message_result.get("data", {}).get("id"),
        output_message_id=ai_message_result.get("data", {}).get("id") if ai_message_result.get("success") else None,
        status=status
    )
    
    result["conversation_uuid"] = conversation_uuid
    
    if result.get("is_unethical"):
        raise HTTPException(
            status_code=400,
            detail=create_error_response(
                ERROR_UNETHICAL_CONTENT,
                "Unethical content detected",
                error_id="AI_GEN_007"
            )
        )
    
    return ContentGenerationResponse(**result) 