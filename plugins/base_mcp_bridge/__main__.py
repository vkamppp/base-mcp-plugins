"""Entry point for running base_mcp_bridge plugin as MCP server."""

from plugins.base_mcp_bridge.server import BaseMcpBridgePlugin

if __name__ == "__main__":
    plugin = BaseMcpBridgePlugin()
    plugin.start()
