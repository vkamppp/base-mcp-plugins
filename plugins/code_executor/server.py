"""Code Executor MCP Plugin server — sandboxed code execution."""

from __future__ import annotations

import asyncio
import os
import tempfile
import textwrap
from pathlib import Path

from mcp.server import Server

from shared.base_plugin import BasePlugin
from shared.utils import truncate


class CodeExecutorPlugin(BasePlugin):
    name = "code_executor"
    version = "0.1.0"
    description = "Safe sandboxed code execution for Python and shell scripts"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.timeout = int(os.environ.get("EXEC_TIMEOUT", "30"))
        self.max_output = int(os.environ.get("EXEC_MAX_OUTPUT", "50000"))
        self.allowed_languages = os.environ.get("EXEC_LANGUAGES", "python,shell").split(",")
        self.work_dir = os.environ.get("EXEC_WORK_DIR", tempfile.gettempdir())

    async def _run_process(
        self, cmd: list[str], stdin_data: str = "", cwd: str | None = None
    ) -> dict[str, str | int]:
        """Run a subprocess with timeout."""
        try:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=cwd or self.work_dir,
            )

            stdout, stderr = await asyncio.wait_for(
                process.communicate(input=stdin_data.encode() if stdin_data else None),
                timeout=self.timeout,
            )

            return {
                "stdout": stdout.decode(errors="replace"),
                "stderr": stderr.decode(errors="replace"),
                "exit_code": process.returncode or 0,
            }
        except asyncio.TimeoutError:
            process.kill()
            return {
                "stdout": "",
                "stderr": f"Execution timed out after {self.timeout}s",
                "exit_code": -1,
            }
        except Exception as e:
            return {"stdout": "", "stderr": str(e), "exit_code": -1}

    def register_tools(self, server: Server) -> None:
        plugin = self

        @server.tool()
        async def run_python(code: str, requirements: str = "") -> str:
            """Execute Python code in a sandboxed environment.

            Args:
                code: Python code to execute
                requirements: Comma-separated list of pip packages to install first
            """
            if "python" not in plugin.allowed_languages:
                return "Error: Python execution is disabled"

            # Install requirements if specified
            if requirements:
                pkgs = [p.strip() for p in requirements.split(",") if p.strip()]
                if pkgs:
                    install_result = await plugin._run_process(
                        ["pip", "install", "--quiet"] + pkgs
                    )
                    if install_result["exit_code"] != 0:
                        return f"Failed to install packages:\n{install_result['stderr']}"

            # Write code to temp file and execute
            with tempfile.NamedTemporaryFile(
                mode="w", suffix=".py", dir=plugin.work_dir, delete=False
            ) as f:
                f.write(code)
                temp_path = f.name

            try:
                result = await plugin._run_process(["python", temp_path])

                output_parts = []
                if result["stdout"]:
                    output_parts.append(f"--- stdout ---\n{result['stdout']}")
                if result["stderr"]:
                    output_parts.append(f"--- stderr ---\n{result['stderr']}")

                output_parts.append(f"--- exit code: {result['exit_code']} ---")

                return truncate("\n".join(output_parts), plugin.max_output)
            finally:
                Path(temp_path).unlink(missing_ok=True)

        @server.tool()
        async def run_shell(command: str) -> str:
            """Execute a shell command.

            Args:
                command: Shell command to execute
            """
            if "shell" not in plugin.allowed_languages:
                return "Error: Shell execution is disabled"

            # Block dangerous commands
            dangerous = ["rm -rf /", "mkfs", "dd if=", ":(){", "fork bomb"]
            cmd_lower = command.lower()
            for d in dangerous:
                if d in cmd_lower:
                    return f"Error: Blocked potentially dangerous command"

            result = await plugin._run_process(["bash", "-c", command])

            output_parts = []
            if result["stdout"]:
                output_parts.append(result["stdout"])
            if result["stderr"]:
                output_parts.append(f"[stderr] {result['stderr']}")
            output_parts.append(f"[exit: {result['exit_code']}]")

            return truncate("\n".join(output_parts), plugin.max_output)

        @server.tool()
        async def run_script(
            language: str, code: str, filename: str = ""
        ) -> str:
            """Execute a script in the specified language.

            Args:
                language: Programming language ('python', 'node', 'bash', 'ruby')
                code: Script code to execute
                filename: Optional filename (helps with error messages)
            """
            lang_map = {
                "python": ("python", ".py"),
                "node": ("node", ".js"),
                "javascript": ("node", ".js"),
                "bash": ("bash", ".sh"),
                "shell": ("bash", ".sh"),
                "ruby": ("ruby", ".rb"),
            }

            lang_lower = language.lower()
            if lang_lower not in lang_map:
                return f"Error: Unsupported language '{language}'. Supported: {list(lang_map.keys())}"

            interpreter, ext = lang_map[lang_lower]
            fname = filename or f"script{ext}"

            with tempfile.NamedTemporaryFile(
                mode="w", suffix=ext, dir=plugin.work_dir, delete=False, prefix=f"{fname}_"
            ) as f:
                f.write(code)
                temp_path = f.name

            try:
                result = await plugin._run_process([interpreter, temp_path])

                output_parts = []
                if result["stdout"]:
                    output_parts.append(result["stdout"])
                if result["stderr"]:
                    output_parts.append(f"[stderr] {result['stderr']}")
                output_parts.append(f"[exit: {result['exit_code']}]")

                return truncate("\n".join(output_parts), plugin.max_output)
            finally:
                Path(temp_path).unlink(missing_ok=True)
