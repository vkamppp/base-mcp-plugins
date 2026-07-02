"""Custom exceptions for MCP plugins."""


class PluginError(Exception):
    """Base exception for all plugin errors."""

    def __init__(self, message: str, plugin_name: str = "unknown"):
        self.plugin_name = plugin_name
        super().__init__(f"[{plugin_name}] {message}")


class ToolError(PluginError):
    """Error raised during tool execution."""

    def __init__(self, message: str, tool_name: str = "unknown", plugin_name: str = "unknown"):
        self.tool_name = tool_name
        super().__init__(f"Tool '{tool_name}': {message}", plugin_name)


class ValidationError(PluginError):
    """Error raised for invalid inputs or configuration."""

    pass


class PermissionError(PluginError):
    """Error raised when an operation is not permitted."""

    pass
