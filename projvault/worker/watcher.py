import asyncio
import logging
import os
from datetime import datetime, timezone

from watchdog.events import FileSystemEventHandler, FileSystemEvent
from watchdog.observers import Observer
from watchdog.observers.polling import PollingObserver

from projvault.config import settings
from projvault.database import async_session
from projvault.models.activity import ActivityLog, EventType
from projvault.models.drawing import Drawing, DrawingFileType
from projvault.models.file_entry import FileEntry
from projvault.models.project import Project
from projvault.utils.hashing import sha256_file
from projvault.utils.paths import extract_project_info, get_file_extension, normalize_path
from projvault.worker.metadata import extract_drawing_metadata, extract_file_metadata
from projvault.worker.indexer import DRAWING_EXTENSIONS

from sqlalchemy import select

logger = logging.getLogger(__name__)


class ProjectEventHandler(FileSystemEventHandler):
    def __init__(self, base_dir: str, loop: asyncio.AbstractEventLoop):
        self.base_dir = base_dir
        self.loop = loop

    def on_created(self, event: FileSystemEvent):
        if not event.is_directory and not os.path.basename(event.src_path).startswith("."):
            self.loop.call_soon_threadsafe(
                asyncio.ensure_future, self._handle_file_event(event.src_path, EventType.created)
            )
        elif event.is_directory:
            # Check if new project directory
            dirname = os.path.basename(event.src_path)
            info = extract_project_info(dirname)
            if info:
                self.loop.call_soon_threadsafe(
                    asyncio.ensure_future, self._handle_new_project(event.src_path, dirname)
                )

    def on_modified(self, event: FileSystemEvent):
        if not event.is_directory and not os.path.basename(event.src_path).startswith("."):
            self.loop.call_soon_threadsafe(
                asyncio.ensure_future, self._handle_file_event(event.src_path, EventType.modified)
            )

    def on_deleted(self, event: FileSystemEvent):
        if not event.is_directory:
            self.loop.call_soon_threadsafe(
                asyncio.ensure_future, self._handle_delete(event.src_path)
            )

    def on_moved(self, event: FileSystemEvent):
        if not event.is_directory:
            self.loop.call_soon_threadsafe(
                asyncio.ensure_future, self._handle_move(event.src_path, event.dest_path)
            )

    async def _find_project_for_path(self, db, file_path: str) -> Project | None:
        """Find which project a file belongs to based on its path."""
        rel = normalize_path(file_path, self.base_dir)
        parts = rel.split(os.sep)
        # Try to find a project folder in the path hierarchy
        for i, part in enumerate(parts):
            info = extract_project_info(part)
            if info:
                result = await db.execute(select(Project).where(Project.project_number == info[0]))
                return result.scalars().first()
        return None

    async def _handle_new_project(self, path: str, dirname: str):
        try:
            info = extract_project_info(dirname)
            if not info:
                return
            number, name = info
            async with async_session() as db:
                existing = await db.execute(select(Project).where(Project.project_number == number))
                if existing.scalars().first():
                    return
                project = Project(project_number=number, name=name, directory_path=path)
                db.add(project)
                await db.commit()
                logger.info("Auto-created project %s from directory", number)
        except Exception as e:
            logger.error("Error creating project from dir %s: %s", dirname, e)

    async def _handle_file_event(self, path: str, event_type: EventType):
        try:
            if not os.path.exists(path):
                return
            async with async_session() as db:
                project = await self._find_project_for_path(db, path)
                if not project:
                    return

                rel_path = normalize_path(path, self.base_dir)
                checksum = sha256_file(path)
                meta = extract_file_metadata(path)
                ext = get_file_extension(path)

                # Upsert file entry
                result = await db.execute(select(FileEntry).where(FileEntry.file_path == rel_path))
                entry = result.scalars().first()
                if entry:
                    if entry.checksum == checksum:
                        return
                    entry.checksum = checksum
                    entry.file_size_bytes = meta["file_size_bytes"]
                    entry.last_modified = meta["last_modified"]
                    entry.last_seen = datetime.now(timezone.utc)
                    entry.is_deleted = False
                else:
                    import mimetypes
                    mime, _ = mimetypes.guess_type(path)
                    entry = FileEntry(
                        project_id=project.id, file_path=rel_path,
                        file_name=os.path.basename(path), file_type=ext,
                        file_size_bytes=meta["file_size_bytes"], mime_type=mime,
                        checksum=checksum, last_modified=meta["last_modified"],
                    )
                    db.add(entry)

                # Activity log
                db.add(ActivityLog(
                    project_id=project.id, file_path=rel_path,
                    event_type=event_type, file_size_bytes=meta["file_size_bytes"],
                ))

                # Drawing handling
                if ext in DRAWING_EXTENSIONS:
                    dwg_meta = extract_drawing_metadata(path)
                    ft = DrawingFileType(ext) if ext in DrawingFileType.__members__ else DrawingFileType.dwg
                    dr = await db.execute(select(Drawing).where(Drawing.file_path == rel_path))
                    drawing = dr.scalars().first()
                    if drawing:
                        drawing.checksum = checksum
                        drawing.file_size_bytes = meta["file_size_bytes"]
                        drawing.last_modified = meta["last_modified"]
                        drawing.dwg_version = dwg_meta.get("dwg_version")
                    else:
                        db.add(Drawing(
                            project_id=project.id, filename=os.path.basename(path),
                            file_path=rel_path, file_type=ft,
                            file_size_bytes=meta["file_size_bytes"], checksum=checksum,
                            last_modified=meta["last_modified"], dwg_version=dwg_meta.get("dwg_version"),
                        ))

                await db.commit()
                logger.debug("Indexed %s event for %s", event_type.value, rel_path)
        except Exception as e:
            logger.error("Error handling %s for %s: %s", event_type.value, path, e)

    async def _handle_delete(self, path: str):
        try:
            rel_path = normalize_path(path, self.base_dir)
            async with async_session() as db:
                result = await db.execute(select(FileEntry).where(FileEntry.file_path == rel_path))
                entry = result.scalars().first()
                if entry:
                    entry.is_deleted = True
                    db.add(ActivityLog(
                        project_id=entry.project_id, file_path=rel_path,
                        event_type=EventType.deleted,
                    ))
                    await db.commit()
        except Exception as e:
            logger.error("Error handling delete for %s: %s", path, e)

    async def _handle_move(self, src: str, dest: str):
        try:
            rel_src = normalize_path(src, self.base_dir)
            rel_dest = normalize_path(dest, self.base_dir)
            async with async_session() as db:
                result = await db.execute(select(FileEntry).where(FileEntry.file_path == rel_src))
                entry = result.scalars().first()
                if entry:
                    entry.file_path = rel_dest
                    entry.file_name = os.path.basename(dest)
                    db.add(ActivityLog(
                        project_id=entry.project_id, file_path=rel_dest,
                        event_type=EventType.moved,
                        details={"from": rel_src, "to": rel_dest},
                    ))
                    await db.commit()
        except Exception as e:
            logger.error("Error handling move %s → %s: %s", src, dest, e)


def start_watcher(loop: asyncio.AbstractEventLoop) -> Observer:
    """Start the file system watcher."""
    path = settings.project_dir
    handler = ProjectEventHandler(path, loop)

    # Use polling observer for network shares, regular for local
    try:
        observer = Observer()
        observer.schedule(handler, path, recursive=True)
        observer.start()
        logger.info("Started native file watcher on %s", path)
    except Exception:
        logger.info("Falling back to polling observer (interval=%ds)", settings.watch_poll_interval)
        observer = PollingObserver(timeout=settings.watch_poll_interval)
        observer.schedule(handler, path, recursive=True)
        observer.start()

    return observer
