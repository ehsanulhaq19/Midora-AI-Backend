"""
Cron Job Scheduler
Schedules and runs cron jobs at specified intervals
"""

import logging
import threading
import time
from app.core.config import settings
from app.commands.cron.run_cron_jobs import run_all_cron_jobs

logger = logging.getLogger(__name__)


class CronScheduler:
    """
    Scheduler class for running cron jobs at specified intervals.
    """
    
    def __init__(self):
        """
        Initialize CronScheduler.
        """
        self.running = False
        self.thread = None
        self.interval_minutes = settings.cron_job_interval_minutes
    
    def start(self):
        """
        Start the cron scheduler.
        """
        if self.running:
            logger.warning("Cron scheduler is already running")
            return
        
        self.running = True
        self.thread = threading.Thread(target=self._run_scheduler, daemon=True)
        self.thread.start()
        logger.info(f"Cron scheduler started with interval: {self.interval_minutes} minutes")
    
    def stop(self):
        """
        Stop the cron scheduler.
        """
        self.running = False
        if self.thread:
            self.thread.join(timeout=5)
        logger.info("Cron scheduler stopped")
    
    def _run_scheduler(self):
        """
        Internal method to run the scheduler loop.
        """
        interval_seconds = self.interval_minutes * 60
        
        while self.running:
            try:
                logger.info("Running scheduled cron jobs...")
                run_all_cron_jobs()
                logger.info(f"Next cron job execution in {self.interval_minutes} minutes")
            except Exception as e:
                logger.error(f"Error in cron scheduler: {str(e)}")
            
            time.sleep(interval_seconds)


cron_scheduler = CronScheduler()



