# 📁 Filesystem Plugin

Safe file system operations with configurable access controls.

## Tools

| Tool | Description |
|------|-------------|
| `read_file` | Read file contents |
| `write_file` | Write content to a file |
| `list_directory` | List directory contents with glob support |
| `search_files` | Search text within files |
| `file_info` | Get file/directory metadata |
| `move_file` | Move or rename files |
| `create_directory` | Create directories |
| `delete_path` | Delete files or empty directories |

## Configuration

| Env Variable | Default | Description |
|-------------|---------|-------------|
| `ALLOWED_PATHS` | `.` (cwd) | Comma-separated allowed directories |
| `MAX_FILE_SIZE_MB` | `50` | Max file size for operations |
| `ENABLE_WRITE` | `true` | Allow write operations |
| `ENABLE_DELETE` | `false` | Allow delete operations |

## Example

```json
{
  "mcpServers": {
    "filesystem": {
      "command": "python",
      "args": ["-m", "plugins.filesystem"],
      "env": {
        "ALLOWED_PATHS": "/data,/workspace",
        "ENABLE_DELETE": "false"
      }
    }
  }
}
```
