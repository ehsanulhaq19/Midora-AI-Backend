from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.auth_service import AuthService
from app.services.subscription_plan_service import SubscriptionPlanService
from app.schemas.subscription_plan import SubscriptionPlanListResponse
from app.schemas.ai_model_estimate import AiModelEstimateListResponse
from app.schemas.response import SuccessResponse
from app.constants.error_types import (
    ERROR_INVALID_TOKEN,
    ERROR_UNAUTHORIZED,
    ERROR_ADMIN_ACCESS_REQUIRED
)
from app.utils.response_handler import (
    handle_service_response,
    create_success_response,
    raise_http_exception
)

router = APIRouter()
security = HTTPBearer()


@router.get("/", response_model=SuccessResponse[list])
async def get_all_subscription_plans(
    active_only: bool = Query(False, description="Only return active plans"),
    db: Session = Depends(get_db)
):
    """
    Get all subscription plans.
    
    Args:
        active_only: If True, only return active plans
        db: Database session
        
    Returns:
        SuccessResponse: List of subscription plans
    """
    subscription_plan_service = SubscriptionPlanService(db)
    result = subscription_plan_service.get_all_plans(active_only=active_only)
    
    plans_data = handle_service_response(result)
    
    return create_success_response(plans_data)


@router.get("/{plan_uuid}/model-estimates", response_model=SuccessResponse[list])
async def get_model_estimates_by_plan(
    plan_uuid: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Get AI model estimates for a specific subscription plan.
    
    Only admin users can access this endpoint.
    
    Args:
        plan_uuid: Encoded UUID of the subscription plan
        credentials: HTTP Bearer token credentials
        db: Database session
        
    Returns:
        SuccessResponse: List of AI model estimates for the plan
    """
    auth_service = AuthService(db)
    user_info = auth_service.require_admin_access(credentials.credentials)
    
    if not user_info:
        raise_http_exception(
            error_type=ERROR_ADMIN_ACCESS_REQUIRED,
            custom_message="Admin access required to view model estimates",
            error_id="SUBSCRIPTION_PLAN_ESTIMATES_001"
        )
    
    subscription_plan_service = SubscriptionPlanService(db)
    result = subscription_plan_service.get_model_estimates_by_plan_uuid(plan_uuid)
    
    estimates_data = handle_service_response(result)
    
    return create_success_response(estimates_data)

