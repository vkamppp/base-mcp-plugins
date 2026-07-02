"""Entry point for running database plugin as MCP server."""

from plugins.database.server import DatabasePlugin

if __name__ == "__main__":
    plugin = DatabasePlugin()
    plugin.start()
