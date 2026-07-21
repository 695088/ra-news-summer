"""APScheduler: run pipeline every 2 hours when PIPELINE_ENABLED=true."""

from __future__ import annotations

import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.config import get_settings
from app.pipeline.run import run_cycle

logger = logging.getLogger(__name__)

_scheduler: AsyncIOScheduler | None = None


def get_scheduler() -> AsyncIOScheduler:
    global _scheduler
    if _scheduler is None:
        _scheduler = AsyncIOScheduler()
    return _scheduler


def start_scheduler() -> None:
    settings = get_settings()
    if not settings.pipeline_enabled:
        logger.info("PIPELINE_ENABLED=false; scheduler not started")
        return

    scheduler = get_scheduler()
    if scheduler.running:
        return

    scheduler.add_job(
        run_cycle,
        trigger="interval",
        hours=2,
        id="pipeline_cycle",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    scheduler.start()
    logger.info("Pipeline scheduler started (every 2 hours)")


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("Pipeline scheduler stopped")
    _scheduler = None
