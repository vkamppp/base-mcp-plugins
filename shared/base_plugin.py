"""Base plugin class that all MCP plugins extend."""

from __future__ import annotations

import asyncio
import sys
from abc import ABC, abstractmethod
from typing import Any

from mcp.server import Server
from mcp.server.stdio import stdio_server

from shared.config import PluginConfig, load_config
from shared.logger import get_logger


class BasePlugin(ABC):
    """Abstract base class for all Base Agent MCP plugins.

    Subclasses must define:
        - name: str
        - version: str
        - description: str
        - register_tools(server): method to register MCP tools
    """

    name: str = "base_plugin"
    version: str = "0.1.0"
    description: str = "Base MCP Plugin"

    def __init__(self, config: PluginConfig | None = None):
        self.config = config or PluginConfig()
        self.logger = get_logger(self.name)
        self._server: Server | None = None

    @abstractmethod
    def register_tools(self, server: Server) -> None:
        """Register all tools with the MCP server."""
        ...

    def register_resources(self, server: Server) -> None:
        """Register resources with the MCP server. Override if needed."""
        pass

    def register_prompts(self, server: Server) -> None:
        """Register prompts with the MCP server. Override if needed."""
        pass

    def create_server(self) -> Server:
        """Create and configure the MCP server."""
        server = Server(self.name)
        self._server = server

        # Register all handlers
        self.register_tools(server)
        self.register_resources(server)
        self.register_prompts(server)

        self.logger.info(
            f"Plugin '{self.name}' v{self.version} initialized with "
            f"{len(self._get_tool_count(server))} tools"
        )
        return server

    def _get_tool_count(self, server: Server) -> list[str]:
        """Get registered tool names (best-effort)."""
        # The MCP SDK manages tool registration internally
        return []

    async def run(self) -> None:
        """Run the plugin as an MCP server over stdio."""
        server = self.create_server()
        self.logger.info(f"Starting {self.name} MCP server...")

        async with stdio_server() as (read_stream, write_stream):
            await server.run(
                read_stream,
                write_stream,
                server.create_initialization_options(),
            )

    def start(self) -> None:
        """Entry point: parse config and start the server."""
        config_path = None
        for i, arg in enumerate(sys.argv):
            if arg == "--config" and i + 1 < len(sys.argv):
                config_path = sys.argv[i + 1]

        if config_path:
            self.config = load_config(config_path)
            self.logger.info(f"Loaded config from {config_path}")

        asyncio.run(self.run())

    @property
    def metadata(self) -> dict[str, Any]:
        """Plugin metadata for discovery."""
        return {
            "name": self.name,
            "version": self.version,
            "description": self.description,
        }
