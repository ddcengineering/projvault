import uuid
from datetime import date, datetime

from pydantic import BaseModel, Field

from projvault.models.project import ProjectPriority, ProjectSize, ProjectStatus, ProjectType


class ProjectCreate(BaseModel):
    project_number: str
    name: str
    description: str | None = None
    project_type: ProjectType = ProjectType.other
    status: ProjectStatus = ProjectStatus.planning
    priority: ProjectPriority = ProjectPriority.normal
    directory_path: str
    estimated_size: ProjectSize | None = None
    actual_hours: float | None = None
    start_date: date | None = None
    due_date: date | None = None
    tags: list[str] | None = None
    notes: str | None = None


class ProjectUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    project_type: ProjectType | None = None
    status: ProjectStatus | None = None
    priority: ProjectPriority | None = None
    estimated_size: ProjectSize | None = None
    actual_hours: float | None = None
    start_date: date | None = None
    due_date: date | None = None
    completed_date: date | None = None
    tags: list[str] | None = None
    notes: str | None = None


class ProjectResponse(BaseModel):
    id: uuid.UUID
    project_number: str
    name: str
    description: str | None
    project_type: ProjectType
    status: ProjectStatus
    priority: ProjectPriority
    directory_path: str
    estimated_size: ProjectSize | None
    actual_hours: float | None
    start_date: date | None
    due_date: date | None
    completed_date: date | None
    tags: list[str] | None
    notes: str | None
    created_at: datetime
    updated_at: datetime
    drawing_count: int = 0
    file_count: int = 0

    model_config = {"from_attributes": True}


class ProjectListResponse(BaseModel):
    items: list[ProjectResponse]
    total: int
    limit: int
    offset: int


class LinkDrawingRequest(BaseModel):
    drawing_id: uuid.UUID
    reference_type: str = "xref"
    notes: str | None = None


class ScaffoldResponse(BaseModel):
    created_dirs: list[str]
