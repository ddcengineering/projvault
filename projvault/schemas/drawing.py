import uuid
from datetime import date, datetime

from pydantic import BaseModel

from projvault.models.drawing import Discipline, DrawingFileType, ReferenceType


class DrawingCreate(BaseModel):
    project_id: uuid.UUID
    filename: str
    file_path: str
    file_type: DrawingFileType
    file_size_bytes: int | None = None
    title: str | None = None
    sheet_number: str | None = None
    discipline: Discipline | None = None
    revision: str | None = None
    revision_date: date | None = None
    dwg_version: str | None = None
    checksum: str | None = None


class DrawingReferenceResponse(BaseModel):
    id: uuid.UUID
    source_drawing_id: uuid.UUID
    target_drawing_id: uuid.UUID
    reference_type: ReferenceType
    notes: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class DrawingResponse(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    filename: str
    file_path: str
    file_type: DrawingFileType
    file_size_bytes: int | None
    title: str | None
    sheet_number: str | None
    discipline: Discipline | None
    revision: str | None
    revision_date: date | None
    dwg_version: str | None
    thumbnail_path: str | None
    checksum: str | None
    last_modified: datetime | None
    created_at: datetime
    updated_at: datetime
    references: list[DrawingReferenceResponse] = []

    model_config = {"from_attributes": True}


class DrawingListResponse(BaseModel):
    items: list[DrawingResponse]
    total: int
    limit: int
    offset: int
