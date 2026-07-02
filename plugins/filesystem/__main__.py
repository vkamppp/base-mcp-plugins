"""Entry point for running filesystem plugin as MCP server."""

from plugins.filesystem.server import FilesystemPlugin

if __name__ == "__main__":
    plugin = FilesystemPlugin()
    plugin.start()
