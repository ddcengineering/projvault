import logging
import os
import uuid
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select, or_
from sqlalchemy.ext.asyncio import AsyncSession

from projvault.config import settings
from projvault.database import get_db
from projvault.models.activity import ActivityLog
from projvault.models.drawing import Drawing, DrawingReference, ReferenceType
from projvault.models.file_entry import FileEntry
from projvault.models.milestone import ProjectMilestone
from projvault.models.project import Project, ProjectStatus, ProjectType, ProjectSize
from projvault.schemas.activity import ActivityListResponse, ActivityLogResponse
from projvault.schemas.drawing import DrawingListResponse, DrawingResponse
from projvault.schemas.project import (
    LinkDrawingRequest,
    ProjectCreate,
    ProjectListResponse,
    ProjectResponse,
    ProjectUpdate,
    ScaffoldResponse,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/projects", tags=["projects"])


def _project_to_response(p: Project) -> ProjectResponse:
    return ProjectResponse(
        **{c.name: getattr(p, c.name) for c in p.__table__.columns},
        drawing_count=len(p.drawings) if p.drawings else 0,
        file_count=len(p.file_entries) if p.file_entries else 0,
    )


@router.get("", response_model=ProjectListResponse)
async def list_projects(
    db: AsyncSession = Depends(get_db),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    sort_by: str = Query("created_at"),
    sort_dir: str = Query("desc"),
    search: str | None = None,
    status: ProjectStatus | None = None,
    project_type: ProjectType | None = None,
    estimated_size: ProjectSize | None = None,
    client_id: uuid.UUID | None = None,
    org_id: uuid.UUID | None = None,
    start_after: date | None = None,
    start_before: date | None = None,
    tags: str | None = None,
):
    q = select(Project)
    count_q = select(func.count(Project.id))

    if status:
        q = q.where(Project.status == status)
        count_q = count_q.where(Project.status == status)
    if project_type:
        q = q.where(Project.project_type == project_type)
        count_q = count_q.where(Project.project_type == project_type)
    if estimated_size:
        q = q.where(Project.estimated_size == estimated_size)
        count_q = count_q.where(Project.estimated_size == estimated_size)
    if search:
        filt = or_(
            Project.name.ilike(f"%{search}%"),
            Project.project_number.ilike(f"%{search}%"),
            Project.description.ilike(f"%{search}%"),
        )
        q = q.where(filt)
        count_q = count_q.where(filt)
    if start_after:
        q = q.where(Project.start_date >= start_after)
        count_q = count_q.where(Project.start_date >= start_after)
    if start_before:
        q = q.where(Project.start_date <= start_before)
        count_q = count_q.where(Project.start_date <= start_before)
    if tags:
        for tag in tags.split(","):
            q = q.where(Project.tags.any(tag.strip()))
            count_q = count_q.where(Project.tags.any(tag.strip()))
    if client_id:
        from projvault.models.client import ProjectClient
        q = q.join(ProjectClient, ProjectClient.project_id == Project.id).where(ProjectClient.client_id == client_id)
        count_q = count_q.join(ProjectClient, ProjectClient.project_id == Project.id).where(ProjectClient.client_id == client_id)
    if org_id:
        from projvault.models.client import ProjectClient
        q = q.join(ProjectClient, ProjectClient.project_id == Project.id).where(ProjectClient.organization_id == org_id)
        count_q = count_q.join(ProjectClient, ProjectClient.project_id == Project.id).where(ProjectClient.organization_id == org_id)

    sort_col = getattr(Project, sort_by, Project.created_at)
    q = q.order_by(sort_col.desc() if sort_dir == "desc" else sort_col.asc())
    q = q.offset(offset).limit(limit)

    total = (await db.execute(count_q)).scalar_one()
    result = await db.execute(q)
    projects = result.scalars().unique().all()

    return ProjectListResponse(
        items=[_project_to_response(p) for p in projects],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=ProjectResponse, status_code=201)
async def create_project(data: ProjectCreate, db: AsyncSession = Depends(get_db)):
    project = Project(**data.model_dump())
    db.add(project)
    await db.commit()
    await db.refresh(project)
    return _project_to_response(project)


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(project_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalars().unique().first()
    if not project:
        raise HTTPException(404, "Project not found")
    return _project_to_response(project)


@router.put("/{project_id}", response_model=ProjectResponse)
async def update_project(project_id: uuid.UUID, data: ProjectUpdate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalars().unique().first()
    if not project:
        raise HTTPException(404, "Project not found")
    for key, val in data.model_dump(exclude_unset=True).items():
        setattr(project, key, val)
    await db.commit()
    await db.refresh(project)
    return _project_to_response(project)


@router.delete("/{project_id}", status_code=204)
async def delete_project(project_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalars().unique().first()
    if not project:
        raise HTTPException(404, "Project not found")
    await db.delete(project)
    await db.commit()


@router.get("/{project_id}/drawings", response_model=DrawingListResponse)
async def get_project_drawings(
    project_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    total = (await db.execute(select(func.count(Drawing.id)).where(Drawing.project_id == project_id))).scalar_one()
    result = await db.execute(
        select(Drawing).where(Drawing.project_id == project_id).order_by(Drawing.filename).offset(offset).limit(limit)
    )
    drawings = result.scalars().unique().all()
    return DrawingListResponse(
        items=[DrawingResponse.model_validate(d) for d in drawings],
        total=total, limit=limit, offset=offset,
    )


@router.get("/{project_id}/files")
async def get_project_files(
    project_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    total = (await db.execute(
        select(func.count(FileEntry.id)).where(FileEntry.project_id == project_id, FileEntry.is_deleted == False)
    )).scalar_one()
    result = await db.execute(
        select(FileEntry)
        .where(FileEntry.project_id == project_id, FileEntry.is_deleted == False)
        .order_by(FileEntry.file_path)
        .offset(offset).limit(limit)
    )
    files = result.scalars().all()
    return {
        "items": [
            {
                "id": str(f.id),
                "file_path": f.file_path,
                "file_name": f.file_name,
                "file_type": f.file_type,
                "file_size_bytes": f.file_size_bytes,
                "last_modified": f.last_modified.isoformat() if f.last_modified else None,
            }
            for f in files
        ],
        "total": total, "limit": limit, "offset": offset,
    }


@router.get("/{project_id}/activity", response_model=ActivityListResponse)
async def get_project_activity(
    project_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    total = (await db.execute(
        select(func.count(ActivityLog.id)).where(ActivityLog.project_id == project_id)
    )).scalar_one()
    result = await db.execute(
        select(ActivityLog)
        .where(ActivityLog.project_id == project_id)
        .order_by(ActivityLog.timestamp.desc())
        .offset(offset).limit(limit)
    )
    logs = result.scalars().all()
    return ActivityListResponse(
        items=[ActivityLogResponse.model_validate(l) for l in logs],
        total=total, limit=limit, offset=offset,
    )


@router.get("/{project_id}/milestones")
async def get_project_milestones(project_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(ProjectMilestone).where(ProjectMilestone.project_id == project_id).order_by(ProjectMilestone.created_at)
    )
    milestones = result.scalars().all()
    return [
        {
            "id": str(m.id),
            "name": m.name,
            "milestone_type": m.milestone_type.value,
            "trigger_rule": m.trigger_rule,
            "achieved_at": m.achieved_at.isoformat() if m.achieved_at else None,
            "notes": m.notes,
            "created_at": m.created_at.isoformat(),
        }
        for m in milestones
    ]


@router.post("/{project_id}/scaffold", response_model=ScaffoldResponse)
async def scaffold_project(project_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalars().unique().first()
    if not project:
        raise HTTPException(404, "Project not found")

    base = project.directory_path
    subdirs = ["drawings", "images", "specs", "submittals", "correspondence"]
    created = []
    for sub in subdirs:
        path = os.path.join(base, sub)
        os.makedirs(path, exist_ok=True)
        created.append(path)

    # Write project.json
    import json
    meta_path = os.path.join(base, "project.json")
    if not os.path.exists(meta_path):
        meta = {
            "project_number": project.project_number,
            "name": project.name,
            "type": project.project_type.value,
            "status": project.status.value,
        }
        with open(meta_path, "w") as f:
            json.dump(meta, f, indent=2)
        created.append(meta_path)

    return ScaffoldResponse(created_dirs=created)


@router.post("/{project_id}/link-drawing")
async def link_drawing(project_id: uuid.UUID, data: LinkDrawingRequest, db: AsyncSession = Depends(get_db)):
    # Get project's first drawing as source (or create a placeholder concept)
    result = await db.execute(select(Drawing).where(Drawing.project_id == project_id).limit(1))
    source = result.scalars().first()
    if not source:
        raise HTTPException(400, "Project has no drawings to link from")

    target = await db.get(Drawing, data.drawing_id)
    if not target:
        raise HTTPException(404, "Target drawing not found")

    ref = DrawingReference(
        source_drawing_id=source.id,
        target_drawing_id=target.id,
        reference_type=ReferenceType(data.reference_type),
        notes=data.notes,
    )
    db.add(ref)
    await db.commit()
    return {"id": str(ref.id), "status": "linked"}
