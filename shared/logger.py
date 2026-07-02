"""Logging utilities for MCP plugins."""

from __future__ import annotations

import logging
import os
import sys


def get_logger(name: str) -> logging.Logger:
    """Create a configured logger for a plugin.

    Logs go to stderr so they don't interfere with MCP stdio transport.
    """
    logger = logging.getLogger(f"base-mcp.{name}")

    if not logger.handlers:
        handler = logging.StreamHandler(sys.stderr)
        level = os.environ.get("LOG_LEVEL", "INFO").upper()
        handler.setLevel(getattr(logging, level, logging.INFO))

        formatter = logging.Formatter(
            fmt="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        logger.setLevel(getattr(logging, level, logging.INFO))

    return logger
