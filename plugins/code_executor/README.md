# ⚡ Code Executor Plugin

Safe sandboxed code execution for Python, shell, and other languages.

## Tools

| Tool | Description |
|------|-------------|
| `run_python` | Execute Python code with optional pip dependencies |
| `run_shell` | Execute shell commands with safety checks |
| `run_script` | Execute scripts in any supported language |

## Supported Languages

- Python
- Node.js / JavaScript
- Bash / Shell
- Ruby

## Configuration

| Env Variable | Default | Description |
|-------------|---------|-------------|
| `EXEC_TIMEOUT` | `30` | Execution timeout in seconds |
| `EXEC_MAX_OUTPUT` | `50000` | Maximum output characters |
| `EXEC_LANGUAGES` | `python,shell` | Comma-separated allowed languages |
| `EXEC_WORK_DIR` | `/tmp` | Working directory for execution |

## Security

- Commands are executed with a timeout to prevent hanging
- Dangerous shell patterns are blocked
- Temp files are cleaned up after execution
- Language allowlist prevents unauthorized interpreters
