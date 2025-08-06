# backend/app/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import os  # Import os module for path handling

# Create FastAPI app first
app = FastAPI(
    title="AskWise AI Chat API",
    description="AI Chat Assistant with Persistence",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://localhost:3000",
        "https://127.0.0.1:3000",
        "http://localhost:3000",
        "http://localhost:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Import and include routers with error handling
routers_loaded = []

# Import routers from app/api/ directory
try:
    from app.api import auth

    app.include_router(auth.router, prefix="/api/auth", tags=["authentication"])
    routers_loaded.append("✅ Auth router included at /api/auth")
except ImportError as e:
    print(f"⚠️ Could not import auth router: {e}")

try:
    from app.api import ai

    app.include_router(ai.router, prefix="/api/ai", tags=["ai"])
    app.include_router(ai.router, prefix="/api/models", tags=["models-compat"])
    routers_loaded.append("✅ AI router included at /api/ai and /api/models")
except ImportError as e:
    print(f"⚠️ Could not import AI router: {e}")

# --- THIS BLOCK HAS BEEN CORRECTED ---
# The prefix now correctly includes /v1 to match the frontend request.
try:
    from app.api import chat

    app.include_router(chat.router, prefix="/api/v1/chat", tags=["chat"])  # <-- FIXED PREFIX
    routers_loaded.append("✅ Chat router included at /api/v1/chat")
except ImportError as e:
    print(f"⚠️ Could not import chat router: {e}")
# --- END CORRECTION ---

# Import routers from app/api/v1/endpoints/ directory
try:
    from app.api.v1.endpoints import models

    app.include_router(models.router, prefix="/api/v1/models", tags=["models"])
    routers_loaded.append("✅ Models router included at /api/v1/models")
except ImportError as e:
    print(f"⚠️ Could not import models router: {e}")

try:
    from app.api.v1.endpoints.chat_persistence import router as chat_persistence_router

    app.include_router(chat_persistence_router, prefix="/api/v1/chat-persistence", tags=["chat-persistence"])
    routers_loaded.append("✅ Chat persistence router included at /api/v1/chat-persistence")
except ImportError as e:
    print(f"⚠️ Could not import chat persistence router: {e}")

# Try to import database functions
database_available = False
try:
    from app.core.database import create_tables, test_connection

    database_available = True
except ImportError as e:
    print(f"⚠️ Could not import database functions: {e}")


@app.on_event("startup")
async def startup_event():
    """Initialize database on startup"""
    print("🚀 Starting AskWise API...")

    for router_msg in routers_loaded:
        print(router_msg)

    print("\n🔍 Registered routes:")
    for route in app.routes:
        if hasattr(route, 'methods') and hasattr(route, 'path'):
            print(f"  {list(route.methods)} {route.path}")

    if database_available:
        if test_connection():
            print("📊 Database connection verified")
            try:
                create_tables()
                print("✅ Database tables ready")
            except Exception as e:
                print(f"⚠️ Database table creation warning: {e}")
        else:
            print("❌ Database connection failed - check your .env configuration")
    else:
        print("⚠️ Database functions not available - running without persistence")


@app.get("/")
async def root():
    return {
        "message": "AskWise AI Chat API",
        "version": "1.0.0",
        "docs": "/docs",
        "status": "running",
        "routers_loaded": len(routers_loaded),
        "database_available": database_available
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    result = {
        "status": "healthy",
        "routers_count": len(routers_loaded)
    }

    if database_available:
        result["database"] = test_connection()
    else:
        result["database"] = "not_available"

    return result


if __name__ == "__main__":
    current_dir = os.path.dirname(os.path.abspath(__file__))
    certs_dir = os.path.join(current_dir, "certs")
    key_file = os.path.join(certs_dir, "localhost+2-key.pem")
    cert_file = os.path.join(certs_dir, "localhost+2.pem")

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8443,
        reload=True,
        ssl_keyfile=key_file,
        ssl_certfile=cert_file
    )