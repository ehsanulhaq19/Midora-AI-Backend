from fastapi import APIRouter
from app.routes.v1.auth_routes import router as auth_router
from app.routes.v1.user_routes import router as user_router
from app.routes.v1.ai_content import router as ai_content_router
from app.routes.v1.otp_routes import router as otp_router

router = APIRouter()

router.include_router(auth_router, prefix="/auth", tags=["Authentication"])
router.include_router(otp_router, prefix="/otp", tags=["OTP Verification"])
# router.include_router(user_router, prefix="/users", tags=["Users"]) 
router.include_router(ai_content_router, prefix="/ai", tags=["AI Content"])
