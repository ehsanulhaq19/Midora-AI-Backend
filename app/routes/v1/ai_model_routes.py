from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.auth_service import AuthService
from app.services.ai_model_service import AiModelService
from app.services.ai_service_provider_service import AiServiceProviderService
from app.constants.error_types import (
    ERROR_UNAUTHORIZED
)
from app.utils.response_handler import create_error_response, create_success_response

router = APIRouter(tags=["AI Model Management"])
security = HTTPBearer()