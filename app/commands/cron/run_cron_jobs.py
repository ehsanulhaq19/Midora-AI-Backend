"""
Cron Jobs Runner
Runs all scheduled cron jobs
"""

import logging
from app.commands.cron.subscription_payment_reminders import subscription_payment_reminders_command
from app.commands.cron.subscription_past_due_updater import subscription_past_due_updater_command
from app.commands.cron.subscription_overdue_reminders import subscription_overdue_reminders_command
from app.commands.cron.subscription_future_complete_finalizer import subscription_future_complete_finalizer_command
from app.commands.cron.websocket_message_sender import websocket_message_sender_command

logger = logging.getLogger(__name__)


def run_all_cron_jobs():
    """
    Run all cron jobs.
    """
    logger.info("Starting cron jobs execution...")
    
    try:
        subscription_payment_reminders_command()
    except Exception as e:
        logger.error(f"Error in payment reminders cron job: {str(e)}")
    
    try:
        subscription_past_due_updater_command()
    except Exception as e:
        logger.error(f"Error in past due updater cron job: {str(e)}")
    
    try:
        subscription_overdue_reminders_command()
    except Exception as e:
        logger.error(f"Error in overdue reminders cron job: {str(e)}")
    
    try:
        subscription_future_complete_finalizer_command()
    except Exception as e:
        logger.error(f"Error in future complete finalizer cron job: {str(e)}")
    
    try:
        websocket_message_sender_command()
    except Exception as e:
        logger.error(f"Error in WebSocket message sender cron job: {str(e)}")
    
    logger.info("Cron jobs execution completed")



