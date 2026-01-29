from .user_routes import router as admin_user_router
from .email_log_routes import router as admin_email_log_router
from .invoice_subscription_log_routes import router as admin_invoice_subscription_log_router
from .analytics_routes import router as admin_analytics_router
from .payment_routes import router as admin_payment_router
from .app_routes import router as admin_app_router

__all__ = ["admin_user_router", "admin_email_log_router", "admin_invoice_subscription_log_router", "admin_analytics_router", "admin_payment_router", "admin_app_router"]

