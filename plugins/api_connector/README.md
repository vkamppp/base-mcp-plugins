# 🔌 API Connector Plugin

Universal REST and GraphQL API connector for Base Agent.

## Tools

| Tool | Description |
|------|-------------|
| `rest_request` | Make REST API requests (GET, POST, PUT, PATCH, DELETE) |
| `graphql_query` | Execute GraphQL queries |
| `batch_requests` | Execute multiple API requests in sequence |
| `webhook_test` | Send test webhook payloads |
| `check_endpoint` | Check if an API endpoint is reachable |

## Configuration

| Env Variable | Default | Description |
|-------------|---------|-------------|
| `API_TIMEOUT` | `60` | Request timeout in seconds |
| `API_DEFAULT_HEADERS` | `{}` | JSON string of default headers |
