from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routes.routes import router
from app.core.database import init_database
from app.commands.startup.run_startup_commands import run_startup_commands
from app.middleware.logging_middleware import LoggingMiddleware

init_database()
run_startup_commands()

app = FastAPI(
    title="Midora.ai API",
    description="A FastAPI application with JWT authentication for Midora.ai",
    version="1.0.0"
)

app.add_middleware(LoggingMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api/v1")
