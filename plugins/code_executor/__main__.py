"""Entry point for running code_executor plugin as MCP server."""

from plugins.code_executor.server import CodeExecutorPlugin

if __name__ == "__main__":
    plugin = CodeExecutorPlugin()
    plugin.start()
