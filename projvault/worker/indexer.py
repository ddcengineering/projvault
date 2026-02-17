import logging
import mimetypes
import os
import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from projvault.config import settings
from projvault.database import async_session
from projvault.models.activity import ActivityLog, EventType
from projvault.models.drawing import Drawing, DrawingFileType
from projvault.models.file_entry import FileEntry
from projvault.models.project import Project
from projvault.utils.hashing import sha256_file
from projvault.utils.paths import extract_project_info, get_file_extension, normalize_path
from projvault.worker.metadata import extract_drawing_metadata, extract_file_metadata

logger = logging.getLogger(__name__)

DRAWING_EXTENSIONS = {"dwg", "dxf", "pdf", "dwf"}


async def ensure_project(db: AsyncSession, project_dir: str, dirname: str) -> Project | None:
    """Create or get a project from a directory name."""
    info = extract_project_info(dirname)
    if not info:
        return None
    number, name = info

    result = await db.execute(select(Project).where(Project.project_number == number))
    project = result.scalars().first()
    if project:
        return project

    project = Project(
        project_number=number,
        name=name,
        directory_path=os.path.join(project_dir, dirname),
    )
    db.add(project)
    await db.flush()
    logger.info("Created project %s: %s", number, name)
    return project


async def index_file(db: AsyncSession, project: Project, file_path: str, base_dir: str) -> None:
    """Index a single file into the DB."""
    rel_path = normalize_path(file_path, base_dir)
    ext = get_file_extension(file_path)

    try:
        checksum = sha256_file(file_path)
        meta = extract_file_metadata(file_path)
    except OSError as e:
        logger.warning("Cannot read file %s: %s", file_path, e)
        return

    # Upsert file_entry
    result = await db.execute(select(FileEntry).where(FileEntry.file_path == rel_path))
    entry = result.scalars().first()

    if entry:
        if entry.checksum == checksum:
            entry.last_seen = datetime.now(timezone.utc)
            return
        entry.checksum = checksum
        entry.file_size_bytes = meta["file_size_bytes"]
        entry.last_modified = meta["last_modified"]
        entry.last_seen = datetime.now(timezone.utc)
        entry.is_deleted = False
        event_type = EventType.modified
    else:
        mime, _ = mimetypes.guess_type(file_path)
        entry = FileEntry(
            project_id=project.id,
            file_path=rel_path,
            file_name=os.path.basename(file_path),
            file_type=ext,
            file_size_bytes=meta["file_size_bytes"],
            mime_type=mime,
            checksum=checksum,
            last_modified=meta["last_modified"],
        )
        db.add(entry)
        event_type = EventType.created

    # Log activity
    db.add(ActivityLog(
        project_id=project.id,
        file_path=rel_path,
        event_type=event_type,
        file_size_bytes=meta["file_size_bytes"],
    ))

    # Handle drawing files
    if ext in DRAWING_EXTENSIONS:
        await index_drawing(db, project, file_path, rel_path, ext, checksum, meta)


async def index_drawing(
    db: AsyncSession, project: Project, file_path: str,
    rel_path: str, ext: str, checksum: str, meta: dict,
) -> None:
    result = await db.execute(select(Drawing).where(Drawing.file_path == rel_path))
    drawing = result.scalars().first()

    dwg_meta = extract_drawing_metadata(file_path)
    file_type = DrawingFileType(ext) if ext in DrawingFileType.__members__ else DrawingFileType.dwg

    if drawing:
        if drawing.checksum == checksum:
            return
        drawing.checksum = checksum
        drawing.file_size_bytes = meta["file_size_bytes"]
        drawing.last_modified = meta["last_modified"]
        drawing.dwg_version = dwg_meta.get("dwg_version")
    else:
        drawing = Drawing(
            project_id=project.id,
            filename=os.path.basename(file_path),
            file_path=rel_path,
            file_type=file_type,
            file_size_bytes=meta["file_size_bytes"],
            checksum=checksum,
            last_modified=meta["last_modified"],
            dwg_version=dwg_meta.get("dwg_version"),
        )
        db.add(drawing)


async def full_scan(project_dir: str | None = None) -> dict:
    """Walk the entire project directory and index everything."""
    project_dir = project_dir or settings.project_dir
    stats = {"projects": 0, "files": 0, "drawings": 0, "errors": 0}

    if not os.path.isdir(project_dir):
        logger.error("Project directory does not exist: %s", project_dir)
        return stats

    async with async_session() as db:
        # Walk year directories
        for year_entry in sorted(os.scandir(project_dir), key=lambda e: e.name):
            if not year_entry.is_dir():
                continue

            # Check if this is a year dir or directly a project dir
            entries = [year_entry] if extract_project_info(year_entry.name) else list(os.scandir(year_entry.path))

            for proj_entry in entries:
                if not proj_entry.is_dir():
                    continue
                project = await ensure_project(db, project_dir if extract_project_info(year_entry.name) else year_entry.path, proj_entry.name)
                if not project:
                    continue
                stats["projects"] += 1

                # Walk all files in project
                for root, _, files in os.walk(proj_entry.path):
                    for fname in files:
                        if fname.startswith("."):
                            continue
                        fpath = os.path.join(root, fname)
                        try:
                            await index_file(db, project, fpath, project_dir)
                            stats["files"] += 1
                            if get_file_extension(fpath) in DRAWING_EXTENSIONS:
                                stats["drawings"] += 1
                        except Exception as e:
                            logger.error("Error indexing %s: %s", fpath, e)
                            stats["errors"] += 1

        # Mark deleted files
        result = await db.execute(select(FileEntry).where(FileEntry.is_deleted == False))
        for entry in result.scalars().all():
            full = os.path.join(project_dir, entry.file_path)
            if not os.path.exists(full):
                entry.is_deleted = True
                db.add(ActivityLog(
                    project_id=entry.project_id,
                    file_path=entry.file_path,
                    event_type=EventType.deleted,
                ))

        await db.commit()

    logger.info("Scan complete: %s", stats)
    return stats


async def reindex(project_dir: str | None = None) -> dict:
    """Drop all file entries and drawings, then do a full scan."""
    async with async_session() as db:
        await db.execute(FileEntry.__table__.delete())
        await db.execute(Drawing.__table__.delete())
        await db.commit()
    logger.info("Cleared file entries and drawings, starting fresh scan")
    return await full_scan(project_dir)
