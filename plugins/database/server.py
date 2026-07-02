"""Database MCP Plugin server — SQL database operations."""

from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path

from mcp.server import Server

from shared.base_plugin import BasePlugin
from shared.utils import safe_json, truncate


class DatabasePlugin(BasePlugin):
    name = "database"
    version = "0.1.0"
    description = "SQL database connector supporting SQLite, PostgreSQL, and MySQL"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.db_url = os.environ.get("DATABASE_URL", "sqlite:///data/base.db")
        self.max_rows = int(os.environ.get("MAX_QUERY_ROWS", "1000"))
        self.read_only = os.environ.get("DB_READ_ONLY", "false").lower() == "true"

    def _get_sqlite_path(self) -> str:
        """Extract file path from sqlite:// URL."""
        if self.db_url.startswith("sqlite:///"):
            return self.db_url[len("sqlite:///"):]
        elif self.db_url.startswith("sqlite://"):
            return self.db_url[len("sqlite://"):]
        return self.db_url

    def _connect_sqlite(self) -> sqlite3.Connection:
        """Create a SQLite connection."""
        db_path = self._get_sqlite_path()
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def register_tools(self, server: Server) -> None:
        plugin = self

        @server.tool()
        async def query(sql: str, params: str = "[]") -> str:
            """Execute a SQL query and return results.

            Args:
                sql: SQL query to execute
                params: JSON array of query parameters
            """
            try:
                param_list = json.loads(params)
            except json.JSONDecodeError:
                param_list = []

            try:
                conn = plugin._connect_sqlite()
                cursor = conn.execute(sql, param_list)

                if cursor.description:
                    columns = [d[0] for d in cursor.description]
                    rows = cursor.fetchmany(plugin.max_rows)
                    results = [dict(zip(columns, row)) for row in rows]
                    total = len(results)
                    output = f"Rows: {total}\n\n{safe_json(results)}"
                else:
                    conn.commit()
                    output = f"Query executed. Rows affected: {cursor.rowcount}"

                conn.close()
                return truncate(output, max_length=50_000)
            except Exception as e:
                return f"Database error: {e}"

        @server.tool()
        async def execute(sql: str, params: str = "[]") -> str:
            """Execute a SQL statement (INSERT, UPDATE, DELETE, CREATE, etc.).

            Args:
                sql: SQL statement to execute
                params: JSON array of parameters
            """
            if plugin.read_only:
                return "Error: Database is in read-only mode"

            try:
                param_list = json.loads(params)
            except json.JSONDecodeError:
                param_list = []

            try:
                conn = plugin._connect_sqlite()
                cursor = conn.execute(sql, param_list)
                conn.commit()
                result = f"Executed successfully. Rows affected: {cursor.rowcount}"
                if cursor.lastrowid:
                    result += f"\nLast inserted ID: {cursor.lastrowid}"
                conn.close()
                return result
            except Exception as e:
                return f"Database error: {e}"

        @server.tool()
        async def list_tables() -> str:
            """List all tables in the database."""
            try:
                conn = plugin._connect_sqlite()
                cursor = conn.execute(
                    "SELECT name, type FROM sqlite_master "
                    "WHERE type IN ('table', 'view') ORDER BY name"
                )
                tables = cursor.fetchall()
                conn.close()

                if not tables:
                    return "No tables found in the database."

                result = []
                for row in tables:
                    result.append(f"{'📊' if row[1] == 'view' else '📋'} {row[0]} ({row[1]})")
                return "\n".join(result)
            except Exception as e:
                return f"Database error: {e}"

        @server.tool()
        async def describe_table(table_name: str) -> str:
            """Show the schema of a table.

            Args:
                table_name: Name of the table to describe
            """
            try:
                conn = plugin._connect_sqlite()
                cursor = conn.execute(f"PRAGMA table_info('{table_name}')")
                columns = cursor.fetchall()

                if not columns:
                    conn.close()
                    return f"Table '{table_name}' not found"

                result = [f"Table: {table_name}\n"]
                result.append(f"{'Column':<20} {'Type':<15} {'Nullable':<10} {'PK':<5} {'Default'}")
                result.append("-" * 70)
                for col in columns:
                    name = col[1]
                    col_type = col[2] or "TEXT"
                    nullable = "YES" if not col[3] else "NO"
                    pk = "✓" if col[5] else ""
                    default = str(col[4]) if col[4] is not None else ""
                    result.append(f"{name:<20} {col_type:<15} {nullable:<10} {pk:<5} {default}")

                # Get row count
                count_cursor = conn.execute(f"SELECT COUNT(*) FROM [{table_name}]")
                count = count_cursor.fetchone()[0]
                result.append(f"\nTotal rows: {count}")

                conn.close()
                return "\n".join(result)
            except Exception as e:
                return f"Database error: {e}"

        @server.tool()
        async def execute_batch(statements: str) -> str:
            """Execute multiple SQL statements in a transaction.

            Args:
                statements: JSON array of SQL statements to execute
            """
            if plugin.read_only:
                return "Error: Database is in read-only mode"

            try:
                stmts = json.loads(statements)
                if not isinstance(stmts, list):
                    return "Error: Expected a JSON array of SQL statements"
            except json.JSONDecodeError:
                return "Error: Invalid JSON array"

            try:
                conn = plugin._connect_sqlite()
                results = []
                conn.execute("BEGIN")
                for i, stmt in enumerate(stmts):
                    cursor = conn.execute(stmt)
                    results.append(f"Statement {i + 1}: {cursor.rowcount} rows affected")
                conn.commit()
                conn.close()
                return "\n".join(results) + f"\n\nAll {len(stmts)} statements committed."
            except Exception as e:
                conn.rollback()
                conn.close()
                return f"Transaction rolled back due to error: {e}"

        @server.tool()
        async def export_query(sql: str, format: str = "csv") -> str:
            """Export query results as CSV or JSON.

            Args:
                sql: SQL query to execute
                format: Output format ('csv' or 'json')
            """
            try:
                conn = plugin._connect_sqlite()
                cursor = conn.execute(sql)

                if not cursor.description:
                    conn.close()
                    return "Error: Query did not return results"

                columns = [d[0] for d in cursor.description]
                rows = cursor.fetchmany(plugin.max_rows)
                conn.close()

                if format == "json":
                    data = [dict(zip(columns, row)) for row in rows]
                    return safe_json(data)
                else:  # csv
                    import csv
                    import io

                    output = io.StringIO()
                    writer = csv.writer(output)
                    writer.writerow(columns)
                    writer.writerows(rows)
                    return output.getvalue()
            except Exception as e:
                return f"Database error: {e}"
