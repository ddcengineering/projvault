from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from projvault.database import get_db
from projvault.models.client import Client, Organization
from projvault.models.drawing import Drawing
from projvault.models.project import Project, ProjectStatus
from projvault.schemas.search import SearchResponse, SearchResult

router = APIRouter(prefix="/search", tags=["search"])


@router.get("", response_model=SearchResponse)
async def global_search(
    db: AsyncSession = Depends(get_db),
    q: str = Query(..., min_length=1),
    type: str | None = None,
    status: ProjectStatus | None = None,
    limit: int = Query(20, ge=1, le=100),
):
    results: list[SearchResult] = []
    pattern = f"%{q}%"

    if not type or type == "project":
        pq = select(Project).where(
            or_(Project.name.ilike(pattern), Project.project_number.ilike(pattern), Project.description.ilike(pattern))
        )
        if status:
            pq = pq.where(Project.status == status)
        pq = pq.limit(limit)
        projects = (await db.execute(pq)).scalars().unique().all()
        for p in projects:
            results.append(SearchResult(
                id=p.id, result_type="project",
                title=f"{p.project_number} — {p.name}",
                subtitle=f"{p.status.value} | {p.project_type.value}",
            ))

    if not type or type == "drawing":
        dq = select(Drawing).where(
            or_(Drawing.filename.ilike(pattern), Drawing.title.ilike(pattern), Drawing.sheet_number.ilike(pattern))
        ).limit(limit)
        drawings = (await db.execute(dq)).scalars().unique().all()
        for d in drawings:
            results.append(SearchResult(
                id=d.id, result_type="drawing",
                title=d.filename,
                subtitle=d.title or d.sheet_number,
            ))

    if not type or type == "client":
        cq = select(Client).where(Client.name.ilike(pattern)).limit(limit)
        clients = (await db.execute(cq)).scalars().all()
        for c in clients:
            results.append(SearchResult(
                id=c.id, result_type="client",
                title=c.name, subtitle=c.client_type.value,
            ))

    if not type or type == "organization":
        oq = select(Organization).where(Organization.name.ilike(pattern)).limit(limit)
        orgs = (await db.execute(oq)).scalars().all()
        for o in orgs:
            results.append(SearchResult(
                id=o.id, result_type="organization",
                title=o.name, subtitle=o.org_type.value,
            ))

    return SearchResponse(query=q, results=results[:limit], total=len(results))
