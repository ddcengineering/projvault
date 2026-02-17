import enum
import uuid
from datetime import date, datetime

from sqlalchemy import Date, DateTime, Enum, Index, String, Text, Numeric, func
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from projvault.database import Base


class ProjectStatus(str, enum.Enum):
    planning = "planning"
    in_progress = "in_progress"
    review = "review"
    submitted = "submitted"
    complete = "complete"
    archived = "archived"


class ProjectType(str, enum.Enum):
    hvac = "hvac"
    plumbing = "plumbing"
    piping = "piping"
    fire_protection = "fire_protection"
    mechanical = "mechanical"
    multi_discipline = "multi_discipline"
    other = "other"


class ProjectSize(str, enum.Enum):
    small = "small"
    medium = "medium"
    large = "large"
    xl = "xl"


class ProjectPriority(str, enum.Enum):
    low = "low"
    normal = "normal"
    high = "high"
    urgent = "urgent"


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_number: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(500))
    description: Mapped[str | None] = mapped_column(Text)
    project_type: Mapped[ProjectType] = mapped_column(Enum(ProjectType), index=True, default=ProjectType.other)
    status: Mapped[ProjectStatus] = mapped_column(Enum(ProjectStatus), index=True, default=ProjectStatus.planning)
    priority: Mapped[ProjectPriority] = mapped_column(Enum(ProjectPriority), default=ProjectPriority.normal)
    directory_path: Mapped[str] = mapped_column(Text)
    estimated_size: Mapped[ProjectSize | None] = mapped_column(Enum(ProjectSize))
    actual_hours: Mapped[float | None] = mapped_column(Numeric(10, 2))
    start_date: Mapped[date | None] = mapped_column(Date)
    due_date: Mapped[date | None] = mapped_column(Date)
    completed_date: Mapped[date | None] = mapped_column(Date)
    tags: Mapped[list[str] | None] = mapped_column(ARRAY(String))
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    drawings = relationship("Drawing", back_populates="project", lazy="selectin")
    file_entries = relationship("FileEntry", back_populates="project", lazy="selectin")
    activity_logs = relationship("ActivityLog", back_populates="project", lazy="noload")
    milestones = relationship("ProjectMilestone", back_populates="project", lazy="noload")
    project_clients = relationship("ProjectClient", back_populates="project", lazy="noload")

    __table_args__ = (
        Index("ix_projects_created_at", "created_at"),
        Index("ix_projects_updated_at", "updated_at"),
    )
