import os
import re

PROJECT_PATTERN = re.compile(r"^(\d{4}-\d{3})_(.+)$")


def extract_project_info(dirname: str) -> tuple[str, str] | None:
    """Extract (project_number, name) from a folder name like '2024-001_SchoolBoard-HVAC'."""
    m = PROJECT_PATTERN.match(dirname)
    if m:
        number = m.group(1)
        raw_name = m.group(2).replace("-", " ").replace("_", " ")
        return number, raw_name
    return None


def normalize_path(path: str, base: str) -> str:
    """Return path relative to base, normalized."""
    return os.path.relpath(os.path.normpath(path), os.path.normpath(base))


def get_file_extension(path: str) -> str:
    return os.path.splitext(path)[1].lstrip(".").lower()
