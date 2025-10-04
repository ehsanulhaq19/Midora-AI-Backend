import logging
import subprocess
import sys
import os
from pathlib import Path

logger = logging.getLogger(__name__)

def run_migrations_command():
    """
    Run database migrations using Alembic.
    This command should be called during application initialization.
    """
    try:
        # Get the project root directory
        project_root = Path(__file__).parent.parent.parent.parent
        
        # Change to the project root directory
        os.chdir(project_root)
        
        logger.info("Starting database migrations...")
        
        # Run alembic upgrade head command
        result = subprocess.run(
            ["alembic", "upgrade", "head"],
            capture_output=True,
            text=True,
            cwd=project_root
        )
        
        if result.returncode == 0:
            logger.info("Database migrations completed successfully")
            logger.info(f"Migration output: {result.stdout}")
        else:
            logger.error(f"Database migrations failed with return code: {result.returncode}")
            logger.error(f"Migration error: {result.stderr}")
            logger.error(f"Migration output: {result.stdout}")
            
            # Don't exit the application, just log the error
            # This allows the application to start even if migrations fail
            # (useful for development environments)
            logger.warning("Application will continue to start despite migration failure")
            
    except Exception as e:
        logger.error(f"Error during database migrations: {str(e)}")
        # Don't exit the application, just log the error
        logger.warning("Application will continue to start despite migration error")

def check_migration_status():
    """
    Check the current migration status without applying migrations.
    This is useful for logging the current state.
    """
    try:
        # Get the project root directory
        project_root = Path(__file__).parent.parent.parent.parent
        
        # Change to the project root directory
        os.chdir(project_root)
        
        # Check current migration status
        result = subprocess.run(
            ["alembic", "current"],
            capture_output=True,
            text=True,
            cwd=project_root
        )
        
        if result.returncode == 0:
            logger.info(f"Current migration status: {result.stdout.strip()}")
        else:
            logger.warning(f"Could not check migration status: {result.stderr}")
            
    except Exception as e:
        logger.warning(f"Error checking migration status: {str(e)}")

def create_migration_if_needed():
    """
    Create a new migration if there are model changes detected.
    This is useful for development environments.
    """
    try:
        # Get the project root directory
        project_root = Path(__file__).parent.parent.parent.parent
        
        # Change to the project root directory
        os.chdir(project_root)
        
        # Check if there are any pending changes
        result = subprocess.run(
            ["alembic", "revision", "--autogenerate", "--message", "auto_migration"],
            capture_output=True,
            text=True,
            cwd=project_root
        )
        
        if result.returncode == 0:
            if "No changes detected" in result.stdout:
                logger.info("No model changes detected, no new migration created")
            else:
                logger.info("New migration created successfully")
                logger.info(f"Migration output: {result.stdout}")
        else:
            logger.warning(f"Could not create migration: {result.stderr}")
            
    except Exception as e:
        logger.warning(f"Error creating migration: {str(e)}")
