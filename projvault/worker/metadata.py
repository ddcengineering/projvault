import os
from datetime import datetime, timezone


def extract_file_metadata(path: str) -> dict:
    """Extract basic metadata from any file."""
    stat = os.stat(path)
    return {
        "file_size_bytes": stat.st_size,
        "last_modified": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc),
    }


def extract_drawing_metadata(path: str) -> dict:
    """Extract metadata from DWG/DXF files. Basic extraction from file headers."""
    meta = extract_file_metadata(path)
    ext = os.path.splitext(path)[1].lower()

    # Try to read DWG version from header
    if ext == ".dwg":
        try:
            with open(path, "rb") as f:
                header = f.read(6)
                version_map = {
                    b"AC1032": "AutoCAD 2018+",
                    b"AC1027": "AutoCAD 2013-2017",
                    b"AC1024": "AutoCAD 2010-2012",
                    b"AC1021": "AutoCAD 2007-2009",
                    b"AC1018": "AutoCAD 2004-2006",
                    b"AC1015": "AutoCAD 2000-2002",
                    b"AC1014": "AutoCAD R14",
                }
                meta["dwg_version"] = version_map.get(header, f"Unknown ({header.decode('ascii', errors='replace')})")
        except Exception:
            meta["dwg_version"] = "Unknown"
    elif ext == ".dxf":
        meta["dwg_version"] = "DXF"

    return meta
