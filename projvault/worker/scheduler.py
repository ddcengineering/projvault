import asyncio
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from projvault.database import async_session
from projvault.models.project import Project, ProjectStatus
from projvault.worker.indexer import full_scan

logger = logging.getLogger(__name__)


async def check_stale_projects() -> list[str]:
    """Find projects with no updates in 30+ days."""
    threshold = datetime.now(timezone.utc) - timedelta(days=30)
    async with async_session() as db:
        result = await db.execute(
            select(Project).where(
                Project.status.in_([ProjectStatus.planning, ProjectStatus.in_progress, ProjectStatus.review]),
                Project.updated_at < threshold,
            )
        )
        stale = result.scalars().all()
        if stale:
            names = [f"{p.project_number} ({p.name})" for p in stale]
            logger.warning("Stale projects (no activity 30+ days): %s", ", ".join(names))
            return names
    return []


async def hourly_reconciliation():
    """Run full scan for reconciliation."""
    logger.info("Running hourly reconciliation scan")
    stats = await full_scan()
    logger.info("Reconciliation complete: %s", stats)


async def run_scheduler():
    """Run the scheduler loop."""
    logger.info("Scheduler started")
    last_hourly = datetime.now(timezone.utc)

    while True:
        now = datetime.now(timezone.utc)

        # Hourly reconciliation
        if (now - last_hourly) >= timedelta(hours=1):
            try:
                await hourly_reconciliation()
                await check_stale_projects()
            except Exception as e:
                logger.error("Scheduler error: %s", e)
            last_hourly = now

        await asyncio.sleep(60)
