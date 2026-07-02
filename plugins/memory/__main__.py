"""Entry point for running memory plugin as MCP server."""

from plugins.memory.server import MemoryPlugin

if __name__ == "__main__":
    plugin = MemoryPlugin()
    plugin.start()
