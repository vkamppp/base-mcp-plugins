"""Entry point for running api_connector plugin as MCP server."""

from plugins.api_connector.server import ApiConnectorPlugin

if __name__ == "__main__":
    plugin = ApiConnectorPlugin()
    plugin.start()
