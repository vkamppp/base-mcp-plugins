"""Entry point for running web_search plugin as MCP server."""

from plugins.web_search.server import WebSearchPlugin

if __name__ == "__main__":
    plugin = WebSearchPlugin()
    plugin.start()
