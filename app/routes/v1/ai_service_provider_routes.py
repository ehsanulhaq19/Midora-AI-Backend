from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.auth_service import AuthService
from app.services.ai_service_provider_service import AiServiceProviderService
from app.schemas.ai_service_provider import (
    AiServiceProviderResponse, 
    AiServiceProviderListResponse,
    AiServiceProviderDetailResponse
)
from app.schemas.response import SuccessResponse
from app.constants.error_types import (
    ERROR_ADMIN_ACCESS_REQUIRED,
    ERROR_INVALID_TOKEN,
    ERROR_UNAUTHORIZED,
    ERROR_AI_SERVICE_PROVIDER_NOT_FOUND
)
from app.utils.response_handler import create_error_response, create_success_response

router = APIRouter(tags=["AI Service Provider Management"])
security = HTTPBearer()

@router.get("/with-active-models", summary="Get all service providers with their active models")
async def get_service_providers_with_active_models(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get all AI service providers with their active models.
    Accessible by all authenticated users.
    
    Args:
        credentials: HTTP authorization credentials
        db: Database session
        
    Returns:
        dict: Success response with list of service providers and their active models
    """
    try:
        # Authenticate user (all users can access)
        auth_service = AuthService(db)
        user_info = auth_service.require_authenticated_user(credentials.credentials)
        if not user_info:
            raise HTTPException(
                status_code=403,
                detail={
                    "success": False,
                    "error": {
                        "type": ERROR_UNAUTHORIZED,
                        "message": "Authentication required to get service providers with active models",
                        "status_code": 403,
                        "error_id": "SERVICE_PROVIDER_GET_003"
                    }
                }
            )
        
        # Get all service providers with their active models in a single database operation
        ai_service_provider_service = AiServiceProviderService(db)
        user_id = user_info.get("id") if user_info else None
        providers_result = ai_service_provider_service.get_all_service_providers_with_active_models(user_id=user_id)
        if not providers_result["success"]:
            # Handle different error response formats
            if isinstance(providers_result.get("error"), dict):
                error_type = providers_result["error"].get("error_type", "INTERNAL_SERVER_ERROR")
                error_message = providers_result["error"].get("message", "Unknown error occurred")
            else:
                error_type = "INTERNAL_SERVER_ERROR"
                error_message = str(providers_result.get("error", "Unknown error occurred"))
            
            raise HTTPException(
                status_code=500,
                detail=create_error_response(error_type, error_message)
            )
        
        return create_success_response({
            "providers": providers_result["data"], 
            "count": len(providers_result["data"]),
            "message": "Service providers with active models retrieved successfully"
        })
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=create_error_response("INTERNAL_SERVER_ERROR", f"Failed to retrieve service providers: {str(e)}")
        )