from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from projvault.api import activity, clients, drawings, files, projects, search
from projvault.database import get_db
from projvault.models.activity import ActivityLog
from projvault.models.project import Project, ProjectStatus

api_router = APIRouter(prefix="/api")

api_router.include_router(projects.router)
api_router.include_router(drawings.router)
api_router.include_router(clients.router)
api_router.include_router(search.router)
api_router.include_router(activity.router)
api_router.include_router(files.router)


@api_router.get("/stats")
async def dashboard_stats(db: AsyncSession = Depends(get_db)):
    # Counts by status
    result = await db.execute(
        select(Project.status, func.count(Project.id)).group_by(Project.status)
    )
    status_counts = {row[0].value: row[1] for row in result.all()}

    # Total projects
    total = sum(status_counts.values())

    # Recent activity count (last 7 days)
    week_ago = datetime.now(timezone.utc) - timedelta(days=7)
    recent_count = (await db.execute(
        select(func.count(ActivityLog.id)).where(ActivityLog.timestamp >= week_ago)
    )).scalar_one()

    # Stale projects (no activity in 30+ days)
    thirty_ago = datetime.now(timezone.utc) - timedelta(days=30)
    stale_q = (
        select(func.count(Project.id))
        .where(
            Project.status.in_([ProjectStatus.planning, ProjectStatus.in_progress, ProjectStatus.review]),
            Project.updated_at < thirty_ago,
        )
    )
    stale_count = (await db.execute(stale_q)).scalar_one()

    return {
        "total_projects": total,
        "by_status": status_counts,
        "recent_activity_7d": recent_count,
        "stale_projects": stale_count,
    }
