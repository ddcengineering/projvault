from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from projvault.database import get_db
from projvault.models.activity import ActivityLog
from projvault.schemas.activity import ActivityListResponse, ActivityLogResponse

router = APIRouter(prefix="/activity", tags=["activity"])


@router.get("/recent", response_model=ActivityListResponse)
async def recent_activity(
    db: AsyncSession = Depends(get_db),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    total = (await db.execute(select(func.count(ActivityLog.id)))).scalar_one()
    result = await db.execute(
        select(ActivityLog).order_by(ActivityLog.timestamp.desc()).offset(offset).limit(limit)
    )
    logs = result.scalars().all()
    return ActivityListResponse(
        items=[ActivityLogResponse.model_validate(l) for l in logs],
        total=total, limit=limit, offset=offset,
    )
