"""
Startup Commands Runner
Executes all startup commands during application initialization
"""

import logging
from app.commands.startup.create_bot_user import create_bot_user_command
from app.commands.startup.create_admin_user_startup import create_admin_user_startup
from app.commands.startup.seed_ai_models_data import seed_ai_models_data_command
from app.commands.startup.seed_query_category_data import seed_query_category_data_command
from app.commands.startup.seed_subscription_plans_data import seed_subscription_plans_data_command
from app.commands.startup.seed_ai_service_provider_image_path import seed_ai_service_provider_image_paths_command
from app.commands.startup.run_migrations import run_migrations_command, check_migration_status

logger = logging.getLogger(__name__)

def run_startup_commands():
    """
    Run all startup commands for the application.
    This function should be called during application initialization.
    """
    logger.info("Starting application startup commands...")
    
    # Check current migration status
    check_migration_status()
    
    # Run database migrations first
    run_migrations_command()
    
    # Create bot user
    create_bot_user_command()
    
    # Create admin user
    create_admin_user_startup()
    
    # Seed AI models and service providers data
    seed_ai_models_data_command()
    
    # Seed AI service provider image paths
    seed_ai_service_provider_image_paths_command()
    
    # Seed query category data
    seed_query_category_data_command()
    
    # Seed subscription plans and AI model estimates data
    seed_subscription_plans_data_command()
    
    logger.info("Application startup commands completed successfully.") 