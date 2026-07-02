# 🧩 base-mcp-plugins

> Collection of custom MCP (Model Context Protocol) plugins for the **Base Agent** ecosystem.

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
[![MCP SDK](https://img.shields.io/badge/MCP-1.0-green.svg)](https://modelcontextprotocol.io)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## 📋 Overview

**base-mcp-plugins** is a monorepo containing modular MCP server plugins designed to extend the capabilities of Base Agent. Each plugin is a self-contained MCP server that can be registered independently.

## 🏗️ Architecture

```
base-mcp-plugins/
├── plugins/
│   ├── base_mcp_bridge/  # 🔗 Base MCP integration — calldata encoding, on-chain reads, DeFi helpers
│   ├── filesystem/       # File system operations (read, write, search, watch)
│   ├── web_search/       # Web search & scraping via multiple providers
│   ├── database/         # SQL database connector (SQLite, PostgreSQL, MySQL)
│   ├── api_connector/    # Universal REST/GraphQL API connector
│   ├── memory/           # Persistent key-value memory & knowledge base
│   └── code_executor/    # Safe sandboxed code execution
├── shared/               # Shared utilities, types, and base classes
├── tests/                # Test suite
├── examples/             # Usage examples & demo configs
└── scripts/              # Development & deployment scripts
```

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) (recommended) or pip

### Installation

```bash
# Clone the repository
git clone https://github.com/your-org/base-mcp-plugins.git
cd base-mcp-plugins

# Install with uv
uv sync

# Or with pip
pip install -e ".[dev]"
```

### Running a Plugin

Each plugin can run as a standalone MCP server:

```bash
# Run the filesystem plugin
python -m plugins.filesystem

# Run the web search plugin
python -m plugins.web_search

# Run with custom config
python -m plugins.database --config config/database.yaml
```

### Register with Base Agent

Add plugins to your Base Agent MCP config (`mcp_config.json`):

```json
{
  "mcpServers": {
    "filesystem": {
      "command": "python",
      "args": ["-m", "plugins.filesystem"],
      "env": {
        "ALLOWED_PATHS": "/data,/workspace"
      }
    },
    "web_search": {
      "command": "python",
      "args": ["-m", "plugins.web_search"],
      "env": {
        "SEARCH_PROVIDER": "duckduckgo"
      }
    },
    "database": {
      "command": "python",
      "args": ["-m", "plugins.database"],
      "env": {
        "DATABASE_URL": "sqlite:///data/base.db"
      }
    },
    "memory": {
      "command": "python",
      "args": ["-m", "plugins.memory"],
      "env": {
        "MEMORY_STORE_PATH": "/data/memory"
      }
    }
  }
}
```

## 📦 Plugins

| Plugin | Description | Tools | Status |
|--------|-------------|-------|--------|
| **base_mcp_bridge** | Bridge utilities for Base MCP custom plugins — encode calldata, read on-chain state, interact with Base DeFi | 8 | ✅ Ready |
| **filesystem** | File system operations with safety controls | 8 | ✅ Ready |
| **web_search** | Web search & page scraping | 4 | ✅ Ready |
| **database** | SQL database connector | 6 | ✅ Ready |
| **api_connector** | Universal REST/GraphQL API client | 5 | ✅ Ready |
| **memory** | Persistent memory & knowledge base | 7 | ✅ Ready |
| **code_executor** | Sandboxed code execution | 3 | ✅ Ready |

## 🔧 Plugin Development

### Creating a New Plugin

```bash
# Use the scaffolding script
python scripts/scaffold_plugin.py my_new_plugin "Description of the plugin"
```

This generates:

```
plugins/my_new_plugin/
├── __init__.py
├── __main__.py
├── server.py          # MCP server definition
├── tools.py           # Tool implementations
├── config.py          # Configuration schema
└── README.md          # Plugin documentation
```

### Plugin Base Class

All plugins extend `BasePlugin` from `shared/`:

```python
from shared.base_plugin import BasePlugin
from mcp.server import Server

class MyPlugin(BasePlugin):
    name = "my_plugin"
    version = "0.1.0"
    description = "My custom plugin"

    def register_tools(self, server: Server):
        @server.tool()
        async def my_tool(input: str) -> str:
            \"\"\"My tool description.\"\"\"
            return f"Result: {input}"
```

## 🧪 Testing

```bash
# Run all tests
pytest tests/ -v

# Run tests for a specific plugin
pytest tests/test_filesystem.py -v

# Run with coverage
pytest tests/ --cov=plugins --cov-report=html
```

## 📝 Configuration

Each plugin supports configuration via:
1. **Environment variables** (highest priority)
2. **YAML config file** (`--config path/to/config.yaml`)
3. **Default values** (lowest priority)

See `examples/config/` for sample configurations.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feat/new-plugin`)
3. Write tests for your plugin
4. Ensure all tests pass (`pytest`)
5. Submit a pull request

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.
