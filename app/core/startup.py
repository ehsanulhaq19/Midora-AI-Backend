"""
Application Startup Module
Handles startup tasks and initialization
"""

import logging
from sqlalchemy.orm import Session
from app.core.database import SessionLocal
from app.services.bot_user_service import BotUserService

logger = logging.getLogger(__name__)

def create_bot_user_on_startup():
    """
    Create bot user on application startup if it doesn't exist.
    This function should be called during application initialization.
    """
    try:
        db = SessionLocal()
        bot_service = BotUserService(db)
        
        result = bot_service.create_bot_user_if_not_exists()
        
        if result.get("success"):
            logger.info(f"Bot user initialization: {result.get('message')}")
        else:
            logger.error(f"Bot user initialization failed: {result.get('error')}")
            
    except Exception as e:
        logger.error(f"Error during bot user initialization: {e}")
    finally:
        db.close()

def run_startup_tasks():
    """
    Run all startup tasks for the application.
    This function should be called during application initialization.
    """
    logger.info("Starting application startup tasks...")
    
    # Create bot user
    create_bot_user_on_startup()
    
    logger.info("Application startup tasks completed successfully.") 