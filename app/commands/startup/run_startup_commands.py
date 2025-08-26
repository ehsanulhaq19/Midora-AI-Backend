"""
Startup Commands Runner
Executes all startup commands during application initialization
"""

import logging
from app.commands.startup.create_bot_user import create_bot_user_command
from app.commands.startup.seed_subscription_data import seed_subscription_data_command
from app.commands.startup.create_admin_user_startup import create_admin_user_startup

logger = logging.getLogger(__name__)

def run_startup_commands():
    """
    Run all startup commands for the application.
    This function should be called during application initialization.
    """
    logger.info("Starting application startup commands...")
    
    # Create bot user
    create_bot_user_command()
    
    # Seed subscription data
    seed_subscription_data_command()
    
    # Create admin user
    create_admin_user_startup()
    
    logger.info("Application startup commands completed successfully.") 