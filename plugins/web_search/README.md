# 🔍 Web Search Plugin

Web search and page scraping with multiple search provider support.

## Tools

| Tool | Description |
|------|-------------|
| `web_search` | Search the web using configured provider |
| `fetch_page` | Fetch a web page with optional text extraction |
| `fetch_json` | Fetch a JSON API endpoint |
| `extract_links` | Extract all links from a web page |

## Providers

- **DuckDuckGo** (default, no API key needed)
- **Serper** (Google results, requires API key)
- **Brave Search** (requires API key)

## Configuration

| Env Variable | Default | Description |
|-------------|---------|-------------|
| `SEARCH_PROVIDER` | `duckduckgo` | Search provider to use |
| `SEARCH_API_KEY` | — | API key for paid providers |
| `SEARCH_TIMEOUT` | `30` | HTTP timeout in seconds |
