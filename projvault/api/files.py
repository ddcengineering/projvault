import os

from fastapi import APIRouter, Query

from projvault.config import settings

router = APIRouter(prefix="/files", tags=["files"])


@router.get("/browse")
async def browse_directory(path: str = Query("", description="Relative path within project dir")):
    base = settings.project_dir
    full_path = os.path.normpath(os.path.join(base, path))

    # Prevent directory traversal
    if not full_path.startswith(os.path.normpath(base)):
        return {"error": "Invalid path"}

    if not os.path.exists(full_path):
        return {"error": "Path not found", "path": path}

    if os.path.isfile(full_path):
        stat = os.stat(full_path)
        return {
            "type": "file",
            "name": os.path.basename(full_path),
            "path": path,
            "size": stat.st_size,
            "modified": stat.st_mtime,
        }

    entries = []
    for entry in sorted(os.scandir(full_path), key=lambda e: (not e.is_dir(), e.name.lower())):
        stat = entry.stat()
        entries.append({
            "type": "directory" if entry.is_dir() else "file",
            "name": entry.name,
            "path": os.path.relpath(entry.path, base),
            "size": stat.st_size if entry.is_file() else None,
            "modified": stat.st_mtime,
        })
    return {"type": "directory", "path": path, "entries": entries}
