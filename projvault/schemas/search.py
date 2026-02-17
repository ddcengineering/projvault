import uuid
from datetime import datetime

from pydantic import BaseModel


class SearchResult(BaseModel):
    id: uuid.UUID
    result_type: str  # "project", "drawing", "client", "organization"
    title: str
    subtitle: str | None = None
    matched_field: str | None = None
    score: float = 0.0


class SearchResponse(BaseModel):
    query: str
    results: list[SearchResult]
    total: int
