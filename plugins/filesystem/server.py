"""Filesystem MCP Plugin server."""

from __future__ import annotations

import os
from pathlib import Path

from mcp.server import Server

from plugins.filesystem.config import FilesystemConfig
from shared.base_plugin import BasePlugin
from shared.utils import file_hash, sanitize_path, truncate


class FilesystemPlugin(BasePlugin):
    name = "filesystem"
    version = "0.1.0"
    description = "Safe file system operations with configurable access controls"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.fs_config = FilesystemConfig()

    def _validate_path(self, path_str: str) -> Path:
        """Validate that a path is within allowed directories."""
        target = Path(path_str).resolve()
        for allowed in self.fs_config.allowed_paths:
            allowed_resolved = allowed.resolve()
            if str(target).startswith(str(allowed_resolved)):
                return target
        raise PermissionError(
            f"Access denied: '{path_str}' is outside allowed directories. "
            f"Allowed: {[str(p) for p in self.fs_config.allowed_paths]}"
        )

    def register_tools(self, server: Server) -> None:
        plugin = self

        @server.tool()
        async def read_file(path: str, encoding: str = "utf-8") -> str:
            """Read the contents of a file.

            Args:
                path: Path to the file to read
                encoding: File encoding (default: utf-8)
            """
            validated = plugin._validate_path(path)
            if not validated.exists():
                return f"Error: File not found: {path}"
            if not validated.is_file():
                return f"Error: Not a file: {path}"

            size_mb = validated.stat().st_size / (1024 * 1024)
            if size_mb > plugin.fs_config.max_file_size_mb:
                return f"Error: File too large ({size_mb:.1f}MB > {plugin.fs_config.max_file_size_mb}MB limit)"

            content = validated.read_text(encoding=encoding)
            return truncate(content, max_length=100_000)

        @server.tool()
        async def write_file(path: str, content: str, encoding: str = "utf-8") -> str:
            """Write content to a file. Creates parent directories if needed.

            Args:
                path: Path to write to
                content: Content to write
                encoding: File encoding (default: utf-8)
            """
            if not plugin.fs_config.enable_write:
                return "Error: Write operations are disabled"

            validated = plugin._validate_path(path)
            validated.parent.mkdir(parents=True, exist_ok=True)
            validated.write_text(content, encoding=encoding)
            return f"Successfully wrote {len(content)} chars to {path}"

        @server.tool()
        async def list_directory(path: str = ".", recursive: bool = False, pattern: str = "*") -> str:
            """List files and directories.

            Args:
                path: Directory path to list
                recursive: Whether to list recursively
                pattern: Glob pattern to filter results
            """
            validated = plugin._validate_path(path)
            if not validated.is_dir():
                return f"Error: Not a directory: {path}"

            glob_fn = validated.rglob if recursive else validated.glob
            entries = []
            for entry in sorted(glob_fn(pattern)):
                rel = entry.relative_to(validated)
                kind = "📁" if entry.is_dir() else "📄"
                size = ""
                if entry.is_file():
                    size_bytes = entry.stat().st_size
                    if size_bytes < 1024:
                        size = f" ({size_bytes}B)"
                    elif size_bytes < 1024 * 1024:
                        size = f" ({size_bytes / 1024:.1f}KB)"
                    else:
                        size = f" ({size_bytes / (1024 * 1024):.1f}MB)"
                entries.append(f"{kind} {rel}{size}")
                if len(entries) >= 500:
                    entries.append("... (truncated at 500 entries)")
                    break

            return "\n".join(entries) if entries else "(empty directory)"

        @server.tool()
        async def search_files(
            path: str, query: str, file_pattern: str = "*.txt", max_results: int = 20
        ) -> str:
            """Search for text content within files.

            Args:
                path: Directory to search in
                query: Text to search for
                file_pattern: Glob pattern for files to search
                max_results: Maximum number of results to return
            """
            validated = plugin._validate_path(path)
            if not validated.is_dir():
                return f"Error: Not a directory: {path}"

            results = []
            query_lower = query.lower()

            for file_path in validated.rglob(file_pattern):
                if not file_path.is_file():
                    continue
                try:
                    content = file_path.read_text(errors="ignore")
                    for i, line in enumerate(content.splitlines(), 1):
                        if query_lower in line.lower():
                            rel = file_path.relative_to(validated)
                            results.append(f"{rel}:{i}: {line.strip()}")
                            if len(results) >= max_results:
                                break
                except (OSError, UnicodeDecodeError):
                    continue
                if len(results) >= max_results:
                    break

            if not results:
                return f"No matches found for '{query}' in {path}"
            return "\n".join(results)

        @server.tool()
        async def file_info(path: str) -> str:
            """Get detailed information about a file or directory.

            Args:
                path: Path to inspect
            """
            validated = plugin._validate_path(path)
            if not validated.exists():
                return f"Error: Path not found: {path}"

            stat = validated.stat()
            info = {
                "path": str(validated),
                "type": "directory" if validated.is_dir() else "file",
                "size_bytes": stat.st_size,
                "modified": stat.st_mtime,
                "permissions": oct(stat.st_mode)[-3:],
            }
            if validated.is_file():
                info["hash_sha256"] = file_hash(validated)
                info["extension"] = validated.suffix

            lines = [f"{k}: {v}" for k, v in info.items()]
            return "\n".join(lines)

        @server.tool()
        async def move_file(source: str, destination: str) -> str:
            """Move or rename a file/directory.

            Args:
                source: Source path
                destination: Destination path
            """
            if not plugin.fs_config.enable_write:
                return "Error: Write operations are disabled"

            src = plugin._validate_path(source)
            dst = plugin._validate_path(destination)

            if not src.exists():
                return f"Error: Source not found: {source}"

            dst.parent.mkdir(parents=True, exist_ok=True)
            src.rename(dst)
            return f"Moved {source} → {destination}"

        @server.tool()
        async def create_directory(path: str) -> str:
            """Create a directory (and parents if needed).

            Args:
                path: Directory path to create
            """
            if not plugin.fs_config.enable_write:
                return "Error: Write operations are disabled"

            validated = plugin._validate_path(path)
            validated.mkdir(parents=True, exist_ok=True)
            return f"Directory created: {path}"

        @server.tool()
        async def delete_path(path: str) -> str:
            """Delete a file or empty directory.

            Args:
                path: Path to delete
            """
            if not plugin.fs_config.enable_delete:
                return "Error: Delete operations are disabled. Set ENABLE_DELETE=true to allow."

            validated = plugin._validate_path(path)
            if not validated.exists():
                return f"Error: Path not found: {path}"

            if validated.is_file():
                validated.unlink()
                return f"Deleted file: {path}"
            elif validated.is_dir():
                if any(validated.iterdir()):
                    return "Error: Directory is not empty. Remove contents first."
                validated.rmdir()
                return f"Deleted directory: {path}"
            return f"Error: Unknown path type: {path}"
