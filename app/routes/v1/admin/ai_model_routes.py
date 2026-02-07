"""
Admin AI Model Routes
Provides administrative endpoints for AI model management.
"""

from fastapi import APIRouter, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.auth_service import AuthService
from app.services.ai_model_service import AiModelService
from app.schemas.ai_model import AiModelUpdate
from app.utils.response_handler import (
    raise_http_exception
)
from app.constants.error_types import (
    ERROR_ADMIN_ACCESS_REQUIRED,
    ERROR_INVALID_ENCODED_UUID,
    ERROR_AI_MODEL_NOT_FOUND
)
import logging

router = APIRouter()
security = HTTPBearer()
logger = logging.getLogger(__name__)


@router.put("/models/{encoded_uuid}")
def update_ai_model(
    encoded_uuid: str,
    update_data: AiModelUpdate,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Update AI model configuration.
    
    This endpoint is restricted to admin users only. Updates AI model settings
    such as activation status. All fields are optional.
    
    Args:
        encoded_uuid: Encoded UUID of the AI model
        update_data: Update data containing optional fields (is_active, etc)
        credentials: HTTP Bearer token for authentication
        db: Database session
        
    Returns:
        Success response with updated AI model data
        
    Raises:
        HTTPException: If authentication fails, user lacks admin privileges, or model not found
    """
    try:
        auth_service = AuthService(db)
        access_token = credentials.credentials
        
        user_info = auth_service.require_admin_access(access_token)
        if not user_info:
            raise_http_exception(
                error_type=ERROR_ADMIN_ACCESS_REQUIRED,
                custom_message="Admin access is required to update AI models."
            )
        
        if not encoded_uuid or encoded_uuid.strip() == "":
            raise_http_exception(
                error_type=ERROR_INVALID_ENCODED_UUID,
                custom_message="Encoded UUID is required."
            )
        
        service = AiModelService(db)
        result = service.update_model(encoded_uuid, update_data)
        
        if result.get("success"):
            return {
                "success": True,
                "data": result.get("data", {})
            }
        else:
            error_info = result.get("error", {})
            raise_http_exception(
                error_type=error_info.get("error_type", "INTERNAL_SERVER_ERROR"),
                custom_message=error_info.get("message", "Failed to update AI model")
            )
    
    except Exception as e:
        logger.error(f"Error updating AI model {encoded_uuid}: {str(e)}", exc_info=True)
        raise_http_exception(
            error_type="INTERNAL_SERVER_ERROR",
            custom_message="Failed to update AI model. Please try again later."
        )

