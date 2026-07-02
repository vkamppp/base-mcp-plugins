#!/usr/bin/env python3
"""Scaffold a new MCP plugin with proper structure."""

import sys
from pathlib import Path

PLUGIN_DIR = Path(__file__).parent.parent / "plugins"


def scaffold(name: str, description: str) -> None:
    plugin_dir = PLUGIN_DIR / name
    if plugin_dir.exists():
        print(f"Error: Plugin '{name}' already exists at {plugin_dir}")
        sys.exit(1)

    plugin_dir.mkdir(parents=True)

    # __init__.py
    (plugin_dir / "__init__.py").write_text(
        f'"""{description}"""\n\n'
        f"from plugins.{name}.server import {name.title().replace('_', '')}Plugin\n\n"
        f'__all__ = ["{name.title().replace("_", "")}Plugin"]\n'
    )

    # __main__.py
    (plugin_dir / "__main__.py").write_text(
        f'"""Entry point for running {name} plugin as MCP server."""\n\n'
        f"from plugins.{name}.server import {name.title().replace('_', '')}Plugin\n\n"
        f'if __name__ == "__main__":\n'
        f"    plugin = {name.title().replace('_', '')}Plugin()\n"
        f"    plugin.start()\n"
    )

    # config.py
    (plugin_dir / "config.py").write_text(
        f'"""Configuration for {name} plugin."""\n\n'
        f"from pydantic import BaseModel, Field\n\n\n"
        f"class {name.title().replace('_', '')}Config(BaseModel):\n"
        f'    """{description} configuration."""\n\n'
        f"    # Add your config fields here\n"
        f"    pass\n"
    )

    # server.py
    class_name = name.title().replace("_", "") + "Plugin"
    (plugin_dir / "server.py").write_text(
        f'"""{description} — MCP server."""\n\n'
        f"from __future__ import annotations\n\n"
        f"from mcp.server import Server\n\n"
        f"from shared.base_plugin import BasePlugin\n\n\n"
        f"class {class_name}(BasePlugin):\n"
        f'    name = "{name}"\n'
        f'    version = "0.1.0"\n'
        f'    description = "{description}"\n\n'
        f"    def register_tools(self, server: Server) -> None:\n"
        f"        plugin = self\n\n"
        f"        @server.tool()\n"
        f"        async def hello(input: str) -> str:\n"
        f'            """Example tool. Replace with your implementation.\n\n'
        f"            Args:\n"
        f"                input: Input string\n"
        f'            """\n'
        f'            return f"Hello from {name}: {{input}}"\n'
    )

    # README.md
    (plugin_dir / "README.md").write_text(
        f"# {name.replace('_', ' ').title()} Plugin\n\n"
        f"{description}\n\n"
        f"## Tools\n\n"
        f"| Tool | Description |\n"
        f"|------|-------------|\n"
        f"| `hello` | Example tool (replace me) |\n\n"
        f"## Configuration\n\n"
        f"Add your config docs here.\n"
    )

    print(f"✅ Plugin '{name}' scaffolded at {plugin_dir}")
    print(f"   Files created:")
    for f in sorted(plugin_dir.iterdir()):
        print(f"     - {f.name}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python scaffold_plugin.py <plugin_name> <description>")
        sys.exit(1)
    scaffold(sys.argv[1], " ".join(sys.argv[2:]))
