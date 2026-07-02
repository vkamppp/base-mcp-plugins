"""Common utility functions shared across plugins."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def now_utc() -> datetime:
    """Get current UTC datetime."""
    return datetime.now(timezone.utc)


def timestamp_iso() -> str:
    """Get current UTC timestamp in ISO format."""
    return now_utc().isoformat()


def safe_json(data: Any, indent: int = 2) -> str:
    """Safely serialize data to JSON string."""
    try:
        return json.dumps(data, indent=indent, default=str, ensure_ascii=False)
    except (TypeError, ValueError) as e:
        return json.dumps({"error": f"Serialization failed: {e}"})


def truncate(text: str, max_length: int = 4000, suffix: str = "...[truncated]") -> str:
    """Truncate text to max_length, adding suffix if truncated."""
    if len(text) <= max_length:
        return text
    return text[: max_length - len(suffix)] + suffix


def file_hash(path: Path, algorithm: str = "sha256") -> str:
    """Compute hash of a file."""
    h = hashlib.new(algorithm)
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def sanitize_path(base: Path, requested: str) -> Path:
    """Resolve a path and ensure it stays within the base directory.

    Raises ValueError if the resolved path escapes the base.
    """
    resolved = (base / requested).resolve()
    base_resolved = base.resolve()

    if not str(resolved).startswith(str(base_resolved)):
        raise ValueError(f"Path '{requested}' escapes allowed base directory")

    return resolved
