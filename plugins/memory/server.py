"""Memory MCP Plugin server — persistent key-value memory & knowledge base."""

from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path

from mcp.server import Server

from shared.base_plugin import BasePlugin
from shared.utils import safe_json, timestamp_iso, truncate


class MemoryPlugin(BasePlugin):
    name = "memory"
    version = "0.1.0"
    description = "Persistent key-value memory and knowledge base for agents"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.store_path = os.environ.get("MEMORY_STORE_PATH", "/data/memory")
        Path(self.store_path).mkdir(parents=True, exist_ok=True)
        self.db_path = os.path.join(self.store_path, "memory.db")
        self._init_db()

    def _init_db(self) -> None:
        """Initialize the SQLite memory store."""
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS memories (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                namespace TEXT DEFAULT 'default',
                tags TEXT DEFAULT '[]',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                access_count INTEGER DEFAULT 0
            )
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_namespace ON memories(namespace)
        """)
        conn.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS memory_fts
            USING fts5(key, value, namespace, tags, content=memories, content_rowid=rowid)
        """)
        conn.commit()
        conn.close()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def register_tools(self, server: Server) -> None:
        plugin = self

        @server.tool()
        async def memory_store(
            key: str, value: str, namespace: str = "default", tags: str = "[]"
        ) -> str:
            """Store a value in persistent memory.

            Args:
                key: Unique key for the memory
                value: Value to store
                namespace: Namespace for organizing memories
                tags: JSON array of tags for categorization
            """
            now = timestamp_iso()
            conn = plugin._connect()
            try:
                conn.execute(
                    """INSERT INTO memories (key, value, namespace, tags, created_at, updated_at)
                       VALUES (?, ?, ?, ?, ?, ?)
                       ON CONFLICT(key) DO UPDATE SET
                           value = excluded.value,
                           namespace = excluded.namespace,
                           tags = excluded.tags,
                           updated_at = excluded.updated_at""",
                    (key, value, namespace, tags, now, now),
                )
                # Update FTS index
                conn.execute(
                    "INSERT INTO memory_fts(key, value, namespace, tags) VALUES (?, ?, ?, ?)",
                    (key, value, namespace, tags),
                )
                conn.commit()
                return f"Stored memory '{key}' in namespace '{namespace}'"
            except Exception as e:
                return f"Error storing memory: {e}"
            finally:
                conn.close()

        @server.tool()
        async def memory_get(key: str) -> str:
            """Retrieve a value from memory by key.

            Args:
                key: Key to retrieve
            """
            conn = plugin._connect()
            try:
                row = conn.execute(
                    "SELECT * FROM memories WHERE key = ?", (key,)
                ).fetchone()
                if not row:
                    return f"Memory '{key}' not found"

                # Update access count
                conn.execute(
                    "UPDATE memories SET access_count = access_count + 1 WHERE key = ?",
                    (key,),
                )
                conn.commit()

                return safe_json({
                    "key": row["key"],
                    "value": row["value"],
                    "namespace": row["namespace"],
                    "tags": json.loads(row["tags"]),
                    "created_at": row["created_at"],
                    "updated_at": row["updated_at"],
                    "access_count": row["access_count"] + 1,
                })
            finally:
                conn.close()

        @server.tool()
        async def memory_search(query: str, namespace: str = "", limit: int = 20) -> str:
            """Search memories using full-text search.

            Args:
                query: Search query
                namespace: Optional namespace filter
                limit: Maximum results to return
            """
            conn = plugin._connect()
            try:
                if namespace:
                    rows = conn.execute(
                        """SELECT m.* FROM memories m
                           JOIN memory_fts f ON m.rowid = f.rowid
                           WHERE memory_fts MATCH ? AND m.namespace = ?
                           LIMIT ?""",
                        (query, namespace, limit),
                    ).fetchall()
                else:
                    rows = conn.execute(
                        """SELECT m.* FROM memories m
                           JOIN memory_fts f ON m.rowid = f.rowid
                           WHERE memory_fts MATCH ?
                           LIMIT ?""",
                        (query, limit),
                    ).fetchall()

                if not rows:
                    # Fallback to LIKE search
                    like_query = f"%{query}%"
                    sql = "SELECT * FROM memories WHERE (key LIKE ? OR value LIKE ?)"
                    params: list = [like_query, like_query]
                    if namespace:
                        sql += " AND namespace = ?"
                        params.append(namespace)
                    sql += f" LIMIT {limit}"
                    rows = conn.execute(sql, params).fetchall()

                results = []
                for row in rows:
                    results.append({
                        "key": row["key"],
                        "value": truncate(row["value"], 500),
                        "namespace": row["namespace"],
                        "tags": json.loads(row["tags"]),
                    })

                return safe_json(results) if results else "No memories found matching query"
            except Exception as e:
                # FTS might fail on some queries, fallback
                like_query = f"%{query}%"
                rows = conn.execute(
                    "SELECT * FROM memories WHERE key LIKE ? OR value LIKE ? LIMIT ?",
                    (like_query, like_query, limit),
                ).fetchall()
                results = [
                    {"key": r["key"], "value": truncate(r["value"], 500), "namespace": r["namespace"]}
                    for r in rows
                ]
                return safe_json(results) if results else "No memories found"
            finally:
                conn.close()

        @server.tool()
        async def memory_delete(key: str) -> str:
            """Delete a memory by key.

            Args:
                key: Key to delete
            """
            conn = plugin._connect()
            try:
                cursor = conn.execute("DELETE FROM memories WHERE key = ?", (key,))
                conn.commit()
                if cursor.rowcount > 0:
                    return f"Deleted memory '{key}'"
                return f"Memory '{key}' not found"
            finally:
                conn.close()

        @server.tool()
        async def memory_list(namespace: str = "", limit: int = 50) -> str:
            """List all memory keys, optionally filtered by namespace.

            Args:
                namespace: Optional namespace filter
                limit: Maximum number of keys to return
            """
            conn = plugin._connect()
            try:
                if namespace:
                    rows = conn.execute(
                        "SELECT key, namespace, length(value) as size, updated_at "
                        "FROM memories WHERE namespace = ? ORDER BY updated_at DESC LIMIT ?",
                        (namespace, limit),
                    ).fetchall()
                else:
                    rows = conn.execute(
                        "SELECT key, namespace, length(value) as size, updated_at "
                        "FROM memories ORDER BY updated_at DESC LIMIT ?",
                        (limit,),
                    ).fetchall()

                results = []
                for row in rows:
                    results.append(
                        f"[{row['namespace']}] {row['key']} ({row['size']} chars, updated {row['updated_at']})"
                    )
                return "\n".join(results) if results else "No memories stored"
            finally:
                conn.close()

        @server.tool()
        async def memory_namespaces() -> str:
            """List all namespaces and their memory counts."""
            conn = plugin._connect()
            try:
                rows = conn.execute(
                    "SELECT namespace, COUNT(*) as count, SUM(length(value)) as total_size "
                    "FROM memories GROUP BY namespace ORDER BY count DESC"
                ).fetchall()

                results = []
                for row in rows:
                    results.append(
                        f"📁 {row['namespace']}: {row['count']} memories ({row['total_size']} chars)"
                    )
                return "\n".join(results) if results else "No namespaces found"
            finally:
                conn.close()

        @server.tool()
        async def memory_export(namespace: str = "", format: str = "json") -> str:
            """Export all memories as JSON or CSV.

            Args:
                namespace: Optional namespace filter
                format: Output format ('json' or 'csv')
            """
            conn = plugin._connect()
            try:
                if namespace:
                    rows = conn.execute(
                        "SELECT * FROM memories WHERE namespace = ? ORDER BY key",
                        (namespace,),
                    ).fetchall()
                else:
                    rows = conn.execute("SELECT * FROM memories ORDER BY key").fetchall()

                if format == "csv":
                    import csv
                    import io

                    output = io.StringIO()
                    writer = csv.writer(output)
                    writer.writerow(["key", "value", "namespace", "tags", "created_at", "updated_at"])
                    for row in rows:
                        writer.writerow([row["key"], row["value"], row["namespace"],
                                         row["tags"], row["created_at"], row["updated_at"]])
                    return output.getvalue()
                else:
                    data = [
                        {
                            "key": row["key"],
                            "value": row["value"],
                            "namespace": row["namespace"],
                            "tags": json.loads(row["tags"]),
                            "created_at": row["created_at"],
                            "updated_at": row["updated_at"],
                        }
                        for row in rows
                    ]
                    return truncate(safe_json(data), max_length=100_000)
            finally:
                conn.close()
