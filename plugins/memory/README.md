# 🧠 Memory Plugin

Persistent key-value memory and knowledge base with full-text search for Base Agent.

## Tools

| Tool | Description |
|------|-------------|
| `memory_store` | Store a key-value pair with namespace and tags |
| `memory_get` | Retrieve a value by key |
| `memory_search` | Full-text search across memories |
| `memory_delete` | Delete a memory by key |
| `memory_list` | List memory keys with metadata |
| `memory_namespaces` | List all namespaces and counts |
| `memory_export` | Export memories as JSON or CSV |

## Configuration

| Env Variable | Default | Description |
|-------------|---------|-------------|
| `MEMORY_STORE_PATH` | `/data/memory` | Directory for the SQLite memory store |
