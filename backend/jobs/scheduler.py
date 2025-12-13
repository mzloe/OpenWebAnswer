"""
Background Scheduler
====================
APScheduler configuration and job scheduling.

Manages background cleanup jobs:
- Cache cleanup: Every 6 hours
- Query cleanup: Daily at 2 AM
- Document cleanup: Weekly (Sunday 2 AM)
- Analytics cleanup: Weekly (Sunday 3 AM)
- Vector index rebuild: Weekly (Sunday 4 AM)
- Database vacuum: Weekly (Sunday 5 AM)
- System health check: Every hour

All jobs run asynchronously and log their results.
"""

import logging
from typing import Optional
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.job import Job

from backend.core.config import settings
from backend.jobs.cleanup_scheduler import CleanupScheduler

logger = logging.getLogger(__name__)

# Global scheduler instance
_scheduler: Optional[AsyncIOScheduler] = None
_cleanup_scheduler: Optional[CleanupScheduler] = None


def initialize_scheduler(
    cleanup_scheduler: CleanupScheduler,
    enable_jobs: bool = True
) -> AsyncIOScheduler:
    """
    Initialize APScheduler with cleanup jobs.
    
    Args:
        cleanup_scheduler: Initialized CleanupScheduler instance
        enable_jobs: Whether to enable job scheduling (False for testing)
        
    Returns:
        Configured AsyncIOScheduler instance
        
    Raises:
        Exception: If scheduler initialization fails
    """
    global _scheduler, _cleanup_scheduler
    
    try:
        _cleanup_scheduler = cleanup_scheduler
        
        _scheduler = AsyncIOScheduler()
        
        if not enable_jobs:
            logger.info("Job scheduling disabled")
            return _scheduler
        
        # Job 1: Cache cleanup every 6 hours
        _scheduler.add_job(
            func=cleanup_scheduler.cleanup_cache,
            trigger=IntervalTrigger(hours=6),
            id="cleanup_cache",
            name="Cache Cleanup (every 6 hours)",
            replace_existing=True,
            misfire_grace_time=900,  # 15 minute grace period
            max_instances=1  # Prevent concurrent execution
        )
        logger.info("Registered job: Cache cleanup (every 6 hours)")
        
        # Job 2: Query cleanup daily at 2 AM
        _scheduler.add_job(
            func=cleanup_scheduler.cleanup_expired_queries,
            trigger=CronTrigger(hour=2, minute=0),
            id="cleanup_queries",
            name="Query Cleanup (daily 2 AM)",
            replace_existing=True,
            misfire_grace_time=900,
            max_instances=1
        )
        logger.info("Registered job: Query cleanup (daily 2 AM)")
        
        # Job 3: Document cleanup weekly (Sunday 2 AM)
        _scheduler.add_job(
            func=cleanup_scheduler.cleanup_expired_documents,
            trigger=CronTrigger(day_of_week=6, hour=2, minute=0),  # day_of_week: 6=Sunday
            id="cleanup_documents",
            name="Document Cleanup (weekly Sunday 2 AM)",
            replace_existing=True,
            misfire_grace_time=900,
            max_instances=1
        )
        logger.info("Registered job: Document cleanup (weekly Sunday 2 AM)")
        
        # Job 4: Analytics cleanup weekly (Sunday 3 AM)
        _scheduler.add_job(
            func=cleanup_scheduler.cleanup_old_analytics,
            trigger=CronTrigger(day_of_week=6, hour=3, minute=0),
            id="cleanup_analytics",
            name="Analytics Cleanup (weekly Sunday 3 AM)",
            replace_existing=True,
            misfire_grace_time=900,
            max_instances=1
        )
        logger.info("Registered job: Analytics cleanup (weekly Sunday 3 AM)")
        
        # Job 5: Vector index rebuild weekly (Sunday 4 AM)
        _scheduler.add_job(
            func=cleanup_scheduler.rebuild_vector_index,
            trigger=CronTrigger(day_of_week=6, hour=4, minute=0),
            id="rebuild_vector_index",
            name="Vector Index Rebuild (weekly Sunday 4 AM)",
            replace_existing=True,
            misfire_grace_time=900,
            max_instances=1
        )
        logger.info("Registered job: Vector index rebuild (weekly Sunday 4 AM)")
        
        # Job 6: Database vacuum weekly (Sunday 5 AM)
        _scheduler.add_job(
            func=cleanup_scheduler.vacuum_database,
            trigger=CronTrigger(day_of_week=6, hour=5, minute=0),
            id="vacuum_database",
            name="Database Vacuum (weekly Sunday 5 AM)",
            replace_existing=True,
            misfire_grace_time=900,
            max_instances=1
        )
        logger.info("Registered job: Database vacuum (weekly Sunday 5 AM)")
        
        # Job 7: System health check every hour
        _scheduler.add_job(
            func=cleanup_scheduler.verify_system_health,
            trigger=IntervalTrigger(hours=1),
            id="health_check",
            name="System Health Check (every hour)",
            replace_existing=True,
            misfire_grace_time=600,  # 10 minute grace period
            max_instances=1
        )
        logger.info("Registered job: System health check (every hour)")
        
        logger.info("APScheduler initialized successfully with 7 cleanup jobs")
        return _scheduler
        
    except Exception as e:
        logger.error(f"Failed to initialize scheduler: {str(e)}", exc_info=True)
        raise


def start_scheduler():
    """
    Start the background scheduler.
    
    Should be called during application startup.
    
    Raises:
        Exception: If scheduler is not initialized or fails to start
    """
    global _scheduler
    
    if _scheduler is None:
        raise RuntimeError("Scheduler not initialized. Call initialize_scheduler() first.")
    
    try:
        _scheduler.start()
        logger.info("Background scheduler started successfully")
    except Exception as e:
        logger.error(f"Failed to start scheduler: {str(e)}", exc_info=True)
        raise


def stop_scheduler():
    """
    Stop the background scheduler.
    
    Should be called during application shutdown.
    Allows running jobs to complete (graceful shutdown).
    """
    global _scheduler, _cleanup_scheduler
    
    try:
        if _scheduler and _scheduler.running:
            _scheduler.shutdown(wait=True)
            logger.info("Background scheduler stopped gracefully")
        
        if _cleanup_scheduler:
            _cleanup_scheduler.shutdown()
            
    except Exception as e:
        logger.error(f"Error stopping scheduler: {str(e)}", exc_info=True)
    finally:
        _scheduler = None
        _cleanup_scheduler = None


def get_scheduler() -> Optional[AsyncIOScheduler]:
    """Get the global scheduler instance."""
    return _scheduler


def get_job(job_id: str) -> Optional[Job]:
    """
    Get a scheduled job by ID.
    
    Args:
        job_id: Job identifier
        
    Returns:
        Job object or None if not found
    """
    if _scheduler:
        return _scheduler.get_job(job_id)
    return None


def list_jobs() -> list:
    """
    List all scheduled jobs.
    
    Returns:
        List of job dictionaries with id, name, next run time, and trigger
    """
    if not _scheduler:
        return []
    
    jobs = []
    for job in _scheduler.get_jobs():
        jobs.append({
            "id": job.id,
            "name": job.name,
            "next_run_time": str(job.next_run_time) if job.next_run_time else "Not scheduled",
            "trigger": str(job.trigger),
            "func": f"{job.func.__module__}.{job.func.__name__}"
        })
    
    return jobs


def pause_job(job_id: str) -> bool:
    """
    Pause a scheduled job.
    
    Args:
        job_id: Job identifier
        
    Returns:
        True if job was paused, False if not found
    """
    if not _scheduler:
        return False
    
    job = _scheduler.get_job(job_id)
    if job:
        job.pause()
        logger.info(f"Job paused: {job_id}")
        return True
    
    logger.warning(f"Job not found: {job_id}")
    return False


def resume_job(job_id: str) -> bool:
    """
    Resume a paused job.
    
    Args:
        job_id: Job identifier
        
    Returns:
        True if job was resumed, False if not found
    """
    if not _scheduler:
        return False
    
    job = _scheduler.get_job(job_id)
    if job:
        job.resume()
        logger.info(f"Job resumed: {job_id}")
        return True
    
    logger.warning(f"Job not found: {job_id}")
    return False


def trigger_job_now(job_id: str) -> bool:
    """
    Trigger a job immediately (ignoring schedule).
    
    Args:
        job_id: Job identifier
        
    Returns:
        True if job was triggered, False if not found
    """
    if not _scheduler:
        return False
    
    job = _scheduler.get_job(job_id)
    if job:
        job.func(*job.args, **job.kwargs)
        logger.info(f"Job triggered immediately: {job_id}")
        return True
    
    logger.warning(f"Job not found: {job_id}")
    return False
