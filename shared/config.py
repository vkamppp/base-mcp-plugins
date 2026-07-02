"""Configuration loading and validation for plugins."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field


class PluginConfig(BaseModel):
    """Base configuration shared by all plugins."""

    debug: bool = Field(default=False, description="Enable debug logging")
    log_level: str = Field(default="INFO", description="Logging level")
    extra: dict[str, Any] = Field(default_factory=dict, description="Plugin-specific settings")

    def get(self, key: str, default: Any = None) -> Any:
        """Get a config value from extra, falling back to env vars."""
        # Check extra dict first
        if key in self.extra:
            return self.extra[key]
        # Then environment variables (uppercased)
        env_val = os.environ.get(key.upper())
        if env_val is not None:
            return env_val
        return default


def load_config(path: str | Path) -> PluginConfig:
    """Load plugin config from a YAML file."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")

    with open(path) as f:
        data = yaml.safe_load(f) or {}

    # Extract known fields, put the rest in 'extra'
    known_fields = {"debug", "log_level"}
    known = {k: v for k, v in data.items() if k in known_fields}
    extra = {k: v for k, v in data.items() if k not in known_fields}

    return PluginConfig(**known, extra=extra)
