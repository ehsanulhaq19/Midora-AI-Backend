import logging
import subprocess
import os
from pathlib import Path

logger = logging.getLogger(__name__)

def run_database_migrations():
    """
    Run database migrations using Alembic.
    This function can be called directly from main.py or during startup.
    """
    try:
        project_root = Path(__file__).parent.parent.parent
        
        os.chdir(project_root)
        
        logger.info("Starting database migrations...")
        
        result = subprocess.run(
            ["alembic", "upgrade", "head"],
            capture_output=True,
            text=True,
            cwd=project_root
        )
        
        if result.returncode == 0:
            logger.info("Database migrations completed successfully")
            if result.stdout.strip():
                logger.info(f"Migration output: {result.stdout.strip()}")
            return True
        else:
            logger.error(f"Database migrations failed with return code: {result.returncode}")
            if result.stderr.strip():
                logger.error(f"Migration error: {result.stderr.strip()}")
            if result.stdout.strip():
                logger.error(f"Migration output: {result.stdout.strip()}")
            return False
            
    except Exception as e:
        logger.error(f"Error during database migrations: {str(e)}")
        return False

def check_migration_status():
    """
    Check the current migration status without applying migrations.
    """
    try:
        project_root = Path(__file__).parent.parent.parent
        
        os.chdir(project_root)
        
        result = subprocess.run(
            ["alembic", "current"],
            capture_output=True,
            text=True,
            cwd=project_root
        )
        
        if result.returncode == 0:
            current_revision = result.stdout.strip()
            if current_revision:
                logger.info(f"Current migration status: {current_revision}")
            else:
                logger.info("Database is not initialized (no migrations applied)")
            return current_revision
        else:
            logger.warning(f"Could not check migration status: {result.stderr.strip()}")
            return None
            
    except Exception as e:
        logger.warning(f"Error checking migration status: {str(e)}")
        return None

def create_migration(message: str = "auto_migration"):
    """
    Create a new migration if there are model changes detected.
    """
    try:
        project_root = Path(__file__).parent.parent.parent
        
        os.chdir(project_root)
        
        result = subprocess.run(
            ["alembic", "revision", "--autogenerate", "--message", message],
            capture_output=True,
            text=True,
            cwd=project_root
        )
        
        if result.returncode == 0:
            if "No changes detected" in result.stdout:
                logger.info("ℹNo model changes detected, no new migration created")
                return False
            else:
                logger.info("New migration created successfully")
                if result.stdout.strip():
                    logger.info(f"Migration output: {result.stdout.strip()}")
                return True
        else:
            logger.warning(f"Could not create migration: {result.stderr.strip()}")
            return False
            
    except Exception as e:
        logger.warning(f"Error creating migration: {str(e)}")
        return False

def get_migration_history():
    """
    Get the migration history.
    """
    try:
        project_root = Path(__file__).parent.parent.parent
        
        os.chdir(project_root)
        
        result = subprocess.run(
            ["alembic", "history"],
            capture_output=True,
            text=True,
            cwd=project_root
        )
        
        if result.returncode == 0:
            logger.info("Migration history:")
            for line in result.stdout.strip().split('\n'):
                if line.strip():
                    logger.info(f"  {line.strip()}")
            return result.stdout.strip()
        else:
            logger.warning(f"Could not get migration history: {result.stderr.strip()}")
            return None
            
    except Exception as e:
        logger.warning(f"Error getting migration history: {str(e)}")
        return None
