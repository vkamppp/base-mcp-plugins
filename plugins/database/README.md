# 🗄️ Database Plugin

SQL database connector with support for queries, schema inspection, and batch operations.

## Tools

| Tool | Description |
|------|-------------|
| `query` | Execute SQL query and return results |
| `execute` | Execute write statements (INSERT/UPDATE/DELETE) |
| `list_tables` | List all tables and views |
| `describe_table` | Show table schema and row count |
| `execute_batch` | Execute multiple statements in a transaction |
| `export_query` | Export results as CSV or JSON |

## Configuration

| Env Variable | Default | Description |
|-------------|---------|-------------|
| `DATABASE_URL` | `sqlite:///data/base.db` | Database connection URL |
| `MAX_QUERY_ROWS` | `1000` | Max rows returned per query |
| `DB_READ_ONLY` | `false` | Restrict to read-only queries |
