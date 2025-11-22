from fastapi import APIRouter
from app.routes.v1.auth_routes import router as auth_router
from app.routes.v1.user_routes import router as user_router
from app.routes.v1.ai_content import router as ai_content_router
from app.routes.v1.otp_routes import router as otp_router
from app.routes.v1.conversation_routes import router as conversation_router
from app.routes.v1.message_routes import router as message_router
from app.routes.v1.plan_routes import router as plan_router
from app.routes.v1.plan_allowance_routes import router as plan_allowance_router
from app.routes.v1.custom_plan_pricing_routes import router as custom_plan_pricing_router
from app.routes.v1.custom_plan_rule_routes import router as custom_plan_rule_router
from app.routes.v1.user_subscription_routes import router as user_subscription_router
from app.routes.v1.user_usage_routes import router as user_usage_router
from app.routes.v1.query_usage_routes import router as query_usage_router
from app.routes.v1.subscription_business_routes import router as subscription_business_router
from app.routes.v1.role_routes import router as role_router
from app.routes.v1.marketing_email_routes import router as marketing_email_router
from app.routes.v1.ai_service_provider_routes import router as ai_service_provider_router
from app.routes.v1.ai_model_routes import router as ai_model_router
from app.routes.v1.file_routes import router as file_router
from app.routes.v1.project_routes import router as project_router
from app.websocket.routes import router as websocket_router

router = APIRouter()

router.include_router(auth_router, prefix="/auth", tags=["Authentication"])
router.include_router(otp_router, prefix="/otp", tags=["OTP Verification"])
# router.include_router(user_router, prefix="/users", tags=["Users"]) 
router.include_router(ai_content_router, prefix="/ai", tags=["AI Content"])
router.include_router(conversation_router, prefix="/conversations", tags=["Conversations"])
router.include_router(message_router, prefix="/messages", tags=["Messages"])
# router.include_router(role_router, prefix="/roles", tags=["Role Management"])

# # Subscription Management Routes
# router.include_router(plan_router, prefix="/subscription", tags=["Plan Management"])
# router.include_router(plan_allowance_router, prefix="/subscription", tags=["Plan Allowance Management"])
# router.include_router(custom_plan_pricing_router, prefix="/subscription", tags=["Custom Plan Pricing Management"])
# router.include_router(custom_plan_rule_router, prefix="/subscription", tags=["Custom Plan Rule Management"])
# router.include_router(user_subscription_router, prefix="/subscription", tags=["User Subscription Management"])
# router.include_router(user_usage_router, prefix="/subscription", tags=["User Usage Management"])
# router.include_router(subscription_business_router, prefix="/subscription", tags=["Subscription Business Logic"])

# Marketing Email Routes
router.include_router(marketing_email_router, prefix="/marketing-emails", tags=["Marketing Email Management"])

# AI Service Provider and Model Management Routes (Admin Only)
router.include_router(ai_service_provider_router, prefix="/ai-service-providers", tags=["AI Service Provider Management"])
router.include_router(ai_model_router, prefix="/ai-models", tags=["AI Model Management"])

# File Management Routes
router.include_router(file_router, prefix="/files", tags=["File Management"])

# Project Management Routes
router.include_router(project_router, prefix="/projects", tags=["Project Management"])

# # Query Usage Routes
# router.include_router(query_usage_router, prefix="/v1", tags=["Query Usage Management"])

# WebSocket Routes
router.include_router(websocket_router, tags=["WebSocket"])
