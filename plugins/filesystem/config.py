"""Filesystem plugin configuration."""

from __future__ import annotations

import os
from pathlib import Path

from pydantic import BaseModel, Field


class FilesystemConfig(BaseModel):
    """Configuration for the filesystem plugin."""

    allowed_paths: list[Path] = Field(
        default_factory=lambda: _default_paths(),
        description="List of directories the plugin is allowed to access",
    )
    max_file_size_mb: int = Field(
        default=50, description="Maximum file size in MB for read/write operations"
    )
    enable_write: bool = Field(default=True, description="Allow write operations")
    enable_delete: bool = Field(default=False, description="Allow delete operations")


def _default_paths() -> list[Path]:
    env = os.environ.get("ALLOWED_PATHS", "")
    if env:
        return [Path(p.strip()) for p in env.split(",") if p.strip()]
    return [Path.cwd()]
