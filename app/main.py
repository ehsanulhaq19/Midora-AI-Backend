from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.openapi.utils import get_openapi
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from fastapi import HTTPException
from app.routes.routes import router
from app.webhooks.stripe_webhook import router as stripe_webhook_router
from app.websocket.routes import router as websocket_router
from app.core.database import init_database
from app.core.migrations import run_database_migrations, check_migration_status
from app.commands.startup.run_startup_commands import run_startup_commands
from app.middleware.logging_middleware import LoggingMiddleware
from app.middleware.token_refresh_middleware import TokenRefreshMiddleware
from app.middleware.soft_deleted_user_middleware import SoftDeletedUserMiddleware
from app.middleware.public_api_domain_middleware import PublicAPIDomainMiddleware
from app.scheduler.cron_scheduler import cron_scheduler

init_database()

logger = __import__('logging').getLogger(__name__)
logger.info("Starting Midora.ai API application...")

if False:
    check_migration_status()
    migration_success = run_database_migrations()
    if not migration_success:
        logger.warning("Database migrations failed, but continuing with application startup")
    run_startup_commands()

app = FastAPI(
    title="Midora.ai API",
    description="A FastAPI application with JWT authentication for Midora.ai",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

app.add_middleware(LoggingMiddleware)
app.add_middleware(TokenRefreshMiddleware)
app.add_middleware(SoftDeletedUserMiddleware)
app.add_middleware(PublicAPIDomainMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api/v1")
app.include_router(stripe_webhook_router, prefix="/api/v1/webhooks", tags=["Webhooks"])
app.include_router(websocket_router)

app.mount("/public", StaticFiles(directory="public"), name="public")

cron_scheduler.start()

# Health check endpoint
@app.get("/")
async def health_check():
    return {"status": "healthy", "message": "Midora.ai API is running"}

@app.get("/health")
async def health():
    return {"status": "healthy", "message": "Midora.ai API is running"}



# Add custom route for /api/docs to serve the same Swagger UI
@app.get("/api/docs", include_in_schema=False)
async def custom_swagger_ui_html():
    return get_swagger_ui_html(
        openapi_url="/openapi.json",
        title=app.title + " - Swagger UI",
        swagger_js_url="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-bundle.js",
        swagger_css_url="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui.css",
    )

# Add custom route for /api/openapi.json to serve the same OpenAPI JSON
@app.get("/api/openapi.json", include_in_schema=False)
async def custom_openapi():
    return get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )
