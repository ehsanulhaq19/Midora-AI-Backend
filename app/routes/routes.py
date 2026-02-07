from fastapi import APIRouter
from app.routes.v1.auth_routes import router as auth_router
from app.routes.v1.user_routes import router as user_router
from app.routes.v1.ai_content import router as ai_content_router
from app.routes.v1.otp_routes import router as otp_router
from app.routes.v1.conversation_routes import router as conversation_router
from app.routes.v1.message_routes import router as message_router
from app.routes.v1.public.message_public_routes import router as public_message_router
from app.routes.v1.public.conversation_public_routes import router as public_conversation_router
from app.routes.v1.user_usage_routes import router as user_usage_router
from app.routes.v1.query_usage_routes import router as query_usage_router
from app.routes.v1.role_routes import router as role_router
from app.routes.v1.marketing_email_routes import router as marketing_email_router
from app.routes.v1.ai_service_provider_routes import router as ai_service_provider_router
from app.routes.v1.ai_model_routes import router as ai_model_router
from app.routes.v1.file_routes import router as file_router
from app.routes.v1.project_routes import router as project_router
from app.routes.v1.subscription_plan_routes import router as subscription_plan_router
from app.routes.v1.user_subscription_checkout_routes import router as user_subscription_checkout_router
from app.routes.v1.subscription_history_routes import router as subscription_history_router
from app.routes.v1.payment_routes import router as payment_router
from app.routes.v1.user_payment_method_routes import router as user_payment_method_router
from app.routes.v1.system_logs_routes import router as system_logs_router
from app.routes.v1.subscription_setting_routes import router as subscription_setting_router
from app.routes.v1.invoice_subscription_routes import router as invoice_subscription_router
from app.routes.v1.admin.user_routes import router as admin_user_router
from app.routes.v1.admin.email_log_routes import router as admin_email_log_router
from app.routes.v1.admin.invoice_subscription_log_routes import router as admin_invoice_subscription_log_router
from app.routes.v1.admin.analytics_routes import router as admin_analytics_router
from app.routes.v1.admin.payment_routes import router as admin_payment_router
from app.routes.v1.admin.app_routes import router as admin_app_router
from app.routes.v1.admin.ai_service_provider_routes import router as admin_ai_service_provider_router
from app.routes.v1.admin.ai_model_routes import router as admin_ai_model_router
from app.routes.v1.admin.report_routes import router as admin_report_router

router = APIRouter()

router.include_router(auth_router, prefix="/auth", tags=["Authentication"])
router.include_router(otp_router, prefix="/otp", tags=["OTP Verification"])
router.include_router(user_router, prefix="/user", tags=["User Management"]) 
router.include_router(ai_content_router, prefix="/ai", tags=["AI Content"])
router.include_router(conversation_router, prefix="/conversations", tags=["Conversations"])
router.include_router(message_router, prefix="/messages", tags=["Messages"])
router.include_router(public_message_router, prefix="/public/messages", tags=["Public - Messages"])
router.include_router(public_conversation_router, prefix="/public/conversations", tags=["Public - Conversations"])
# router.include_router(role_router, prefix="/roles", tags=["Role Management"])


# Marketing Email Routes
router.include_router(marketing_email_router, prefix="/marketing-emails", tags=["Marketing Email Management"])

# AI Service Provider and Model Management Routes (Admin Only)
router.include_router(ai_service_provider_router, prefix="/ai-service-providers", tags=["AI Service Provider Management"])
router.include_router(ai_model_router, prefix="/ai-models", tags=["AI Model Management"])

# File Management Routes
router.include_router(file_router, prefix="/files", tags=["File Management"])

# Project Management Routes
router.include_router(project_router, prefix="/projects", tags=["Project Management"])
router.include_router(subscription_plan_router, prefix="/subscription-plans", tags=["Subscription Plan Management"])
router.include_router(user_subscription_checkout_router, prefix="/user-subscription-checkout", tags=["User Subscription Checkout"])
router.include_router(subscription_history_router, prefix="/subscription-history", tags=["Subscription History"])
router.include_router(payment_router, prefix="/payments", tags=["Payment Management"])
router.include_router(user_payment_method_router, prefix="/user-payment-methods", tags=["User Payment Method Management"])
router.include_router(system_logs_router, prefix="/system-logs", tags=["System Logs"])
router.include_router(subscription_setting_router, tags=["Subscription Setting Management"])
router.include_router(invoice_subscription_router, prefix="/invoice-subscription", tags=["Invoice Subscription Management"])

# # Query Usage Routes
router.include_router(query_usage_router, prefix="/query-usage", tags=["Query Usage Management"])

# User Usage Routes
router.include_router(user_usage_router, prefix="/user-usage", tags=["User Usage Management"])

# Admin Routes
router.include_router(admin_user_router, prefix="/admin", tags=["Admin - User Management"])
router.include_router(admin_email_log_router, prefix="/admin", tags=["Admin - Email Logs"])
router.include_router(admin_invoice_subscription_log_router, prefix="/admin", tags=["Admin - Invoice Subscription Logs"])
router.include_router(admin_analytics_router, prefix="/admin", tags=["Admin - Analytics"])
router.include_router(admin_payment_router, prefix="/admin", tags=["Admin - Payment Management"])
router.include_router(admin_app_router, prefix="/admin", tags=["Admin - App Management"])
router.include_router(admin_ai_service_provider_router, prefix="/admin", tags=["Admin - AI Service Provider Management"])
router.include_router(admin_ai_model_router, prefix="/admin", tags=["Admin - AI Model Management"])
router.include_router(admin_report_router, prefix="/admin/reports", tags=["Admin - Report Management"])
