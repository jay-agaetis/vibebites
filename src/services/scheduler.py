"""
Auto-refresh scheduler for periodic summary updates.
Uses APScheduler for background job management.
"""
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from datetime import datetime
from typing import Callable, Dict, Any
import logging


# Configure logging
logging.basicConfig()
logger = logging.getLogger('scheduler')
logger.setLevel(logging.INFO)


class SummaryScheduler:
    """Manages scheduled summary updates."""

    def __init__(self):
        """Initialize the scheduler."""
        self.scheduler = BackgroundScheduler()
        self.scheduler.start()
        self.jobs = {}  # Track active jobs

    def schedule_channel_summary(
        self,
        job_id: str,
        callback: Callable,
        interval_hours: int,
        channel_id: str,
        channel_name: str,
        date_range_type: str = "Yesterday"
    ):
        """
        Schedule periodic summary generation for a channel.

        Args:
            job_id: Unique identifier for this job
            callback: Function to call (should accept channel_id, channel_name, date_range_type)
            interval_hours: Refresh interval in hours (1, 2, or 3)
            channel_id: Slack channel ID
            channel_name: Channel name for display
            date_range_type: "Yesterday", "Today", etc.
        """
        # Remove existing job if present
        if job_id in self.jobs:
            self.cancel_job(job_id)

        # Schedule new job
        trigger = IntervalTrigger(hours=interval_hours)

        job = self.scheduler.add_job(
            func=callback,
            trigger=trigger,
            args=[channel_id, channel_name, date_range_type],
            id=job_id,
            name=f"Summary for #{channel_name}",
            replace_existing=True
        )

        self.jobs[job_id] = {
            "job": job,
            "channel_id": channel_id,
            "channel_name": channel_name,
            "interval_hours": interval_hours,
            "next_run": job.next_run_time,
            "created_at": datetime.now()
        }

        logger.info(f"Scheduled job {job_id} for #{channel_name} every {interval_hours}h")

    def cancel_job(self, job_id: str):
        """Cancel a scheduled job."""
        if job_id in self.jobs:
            try:
                self.scheduler.remove_job(job_id)
                del self.jobs[job_id]
                logger.info(f"Cancelled job {job_id}")
            except Exception as e:
                logger.error(f"Error cancelling job {job_id}: {e}")

    def cancel_all_jobs(self):
        """Cancel all scheduled jobs."""
        for job_id in list(self.jobs.keys()):
            self.cancel_job(job_id)

    def get_active_jobs(self) -> Dict[str, Any]:
        """Get list of active scheduled jobs."""
        active_jobs = {}

        for job_id, job_info in self.jobs.items():
            job = job_info["job"]
            active_jobs[job_id] = {
                "channel_name": job_info["channel_name"],
                "interval_hours": job_info["interval_hours"],
                "next_run": job.next_run_time,
                "created_at": job_info["created_at"]
            }

        return active_jobs

    def is_job_active(self, job_id: str) -> bool:
        """Check if a job is currently scheduled."""
        return job_id in self.jobs

    def shutdown(self):
        """Shutdown the scheduler."""
        self.scheduler.shutdown()
        logger.info("Scheduler shut down")
