import uuid
from datetime import datetime

from pydantic import BaseModel

from projvault.models.activity import EventType


class ActivityLogResponse(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    file_path: str | None
    event_type: EventType
    file_size_bytes: int | None
    details: dict | None
    timestamp: datetime
    detected_at: datetime

    model_config = {"from_attributes": True}


class ActivityListResponse(BaseModel):
    items: list[ActivityLogResponse]
    total: int
    limit: int
    offset: int
