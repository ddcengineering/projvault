import enum
import uuid
from datetime import date, datetime

from sqlalchemy import BigInteger, Date, DateTime, Enum, ForeignKey, Index, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from projvault.database import Base


class DrawingFileType(str, enum.Enum):
    dwg = "dwg"
    dxf = "dxf"
    pdf = "pdf"
    dwf = "dwf"


class Discipline(str, enum.Enum):
    mechanical = "mechanical"
    plumbing = "plumbing"
    fire = "fire"
    electrical = "electrical"
    arch = "arch"


class ReferenceType(str, enum.Enum):
    xref = "xref"
    copy = "copy"
    inspiration = "inspiration"
    supersedes = "supersedes"


class Drawing(Base):
    __tablename__ = "drawings"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    filename: Mapped[str] = mapped_column(String(500))
    file_path: Mapped[str] = mapped_column(Text)
    file_type: Mapped[DrawingFileType] = mapped_column(Enum(DrawingFileType))
    file_size_bytes: Mapped[int | None] = mapped_column(BigInteger)
    title: Mapped[str | None] = mapped_column(String(500))
    sheet_number: Mapped[str | None] = mapped_column(String(50))
    discipline: Mapped[Discipline | None] = mapped_column(Enum(Discipline))
    revision: Mapped[str | None] = mapped_column(String(50))
    revision_date: Mapped[date | None] = mapped_column(Date)
    dwg_version: Mapped[str | None] = mapped_column(String(100))
    thumbnail_path: Mapped[str | None] = mapped_column(Text)
    checksum: Mapped[str | None] = mapped_column(String(64))
    last_modified: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    project = relationship("Project", back_populates="drawings")
    source_references = relationship("DrawingReference", foreign_keys="DrawingReference.source_drawing_id", back_populates="source_drawing", lazy="selectin")
    target_references = relationship("DrawingReference", foreign_keys="DrawingReference.target_drawing_id", back_populates="target_drawing", lazy="selectin")

    __table_args__ = (
        Index("ix_drawings_filename", "filename"),
    )


class DrawingReference(Base):
    __tablename__ = "drawing_references"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_drawing_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("drawings.id", ondelete="CASCADE"), index=True)
    target_drawing_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("drawings.id", ondelete="CASCADE"), index=True)
    reference_type: Mapped[ReferenceType] = mapped_column(Enum(ReferenceType))
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    source_drawing = relationship("Drawing", foreign_keys=[source_drawing_id], back_populates="source_references")
    target_drawing = relationship("Drawing", foreign_keys=[target_drawing_id], back_populates="target_references")
