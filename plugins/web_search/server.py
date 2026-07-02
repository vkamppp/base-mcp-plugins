"""Web Search MCP Plugin server."""

from __future__ import annotations

import json
import os
import re
from urllib.parse import quote_plus

import httpx
from mcp.server import Server

from shared.base_plugin import BasePlugin
from shared.utils import truncate


class WebSearchPlugin(BasePlugin):
    name = "web_search"
    version = "0.1.0"
    description = "Web search and page scraping with multiple provider support"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.provider = os.environ.get("SEARCH_PROVIDER", "duckduckgo")
        self.api_key = os.environ.get("SEARCH_API_KEY", "")
        self.timeout = int(os.environ.get("SEARCH_TIMEOUT", "30"))

    def register_tools(self, server: Server) -> None:
        plugin = self

        @server.tool()
        async def web_search(query: str, num_results: int = 10) -> str:
            """Search the web using the configured search provider.

            Args:
                query: Search query string
                num_results: Number of results to return (default: 10)
            """
            if plugin.provider == "duckduckgo":
                return await plugin._search_duckduckgo(query, num_results)
            elif plugin.provider == "serper":
                return await plugin._search_serper(query, num_results)
            elif plugin.provider == "brave":
                return await plugin._search_brave(query, num_results)
            else:
                return f"Error: Unknown search provider '{plugin.provider}'"

        @server.tool()
        async def fetch_page(url: str, extract_text: bool = True) -> str:
            """Fetch a web page and optionally extract clean text.

            Args:
                url: URL to fetch
                extract_text: If true, strip HTML and return clean text
            """
            try:
                async with httpx.AsyncClient(
                    timeout=plugin.timeout,
                    follow_redirects=True,
                    headers={"User-Agent": "BaseAgent/1.0 MCP Plugin"},
                ) as client:
                    response = await client.get(url)
                    response.raise_for_status()

                    content = response.text
                    if extract_text:
                        content = plugin._html_to_text(content)

                    return truncate(content, max_length=50_000)
            except httpx.HTTPError as e:
                return f"Error fetching {url}: {e}"

        @server.tool()
        async def fetch_json(url: str, method: str = "GET", headers: str = "{}") -> str:
            """Fetch a JSON API endpoint.

            Args:
                url: API URL to fetch
                method: HTTP method (GET, POST, etc.)
                headers: JSON string of additional headers
            """
            try:
                extra_headers = json.loads(headers)
            except json.JSONDecodeError:
                extra_headers = {}

            try:
                async with httpx.AsyncClient(
                    timeout=plugin.timeout,
                    follow_redirects=True,
                ) as client:
                    response = await client.request(method, url, headers=extra_headers)
                    response.raise_for_status()
                    data = response.json()
                    return json.dumps(data, indent=2, ensure_ascii=False, default=str)
            except httpx.HTTPError as e:
                return f"Error: {e}"
            except json.JSONDecodeError:
                return f"Error: Response is not valid JSON"

        @server.tool()
        async def extract_links(url: str) -> str:
            """Extract all links from a web page.

            Args:
                url: URL to extract links from
            """
            try:
                async with httpx.AsyncClient(
                    timeout=plugin.timeout,
                    follow_redirects=True,
                    headers={"User-Agent": "BaseAgent/1.0 MCP Plugin"},
                ) as client:
                    response = await client.get(url)
                    response.raise_for_status()

                    links = re.findall(r'href=["\']([^"\']+)["\']', response.text)
                    unique_links = list(dict.fromkeys(links))  # dedupe, preserve order

                    result = []
                    for link in unique_links[:100]:
                        result.append(link)

                    return "\n".join(result) if result else "No links found"
            except httpx.HTTPError as e:
                return f"Error fetching {url}: {e}"

    async def _search_duckduckgo(self, query: str, num_results: int) -> str:
        """Search using DuckDuckGo HTML (no API key needed)."""
        url = f"https://html.duckduckgo.com/html/?q={quote_plus(query)}"
        try:
            async with httpx.AsyncClient(
                timeout=self.timeout,
                headers={"User-Agent": "BaseAgent/1.0"},
            ) as client:
                response = await client.get(url)
                response.raise_for_status()

                results = []
                # Parse result snippets from DDG HTML
                blocks = re.findall(
                    r'class="result__a"[^>]*href="([^"]*)"[^>]*>(.*?)</a>.*?'
                    r'class="result__snippet"[^>]*>(.*?)</(?:td|div)',
                    response.text,
                    re.DOTALL,
                )
                for link, title, snippet in blocks[:num_results]:
                    clean_title = re.sub(r"<[^>]+>", "", title).strip()
                    clean_snippet = re.sub(r"<[^>]+>", "", snippet).strip()
                    results.append(f"• {clean_title}\n  {link}\n  {clean_snippet}\n")

                return "\n".join(results) if results else "No results found"
        except httpx.HTTPError as e:
            return f"Search error: {e}"

    async def _search_serper(self, query: str, num_results: int) -> str:
        """Search using Serper.dev API."""
        if not self.api_key:
            return "Error: SEARCH_API_KEY not set for Serper provider"

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    "https://google.serper.dev/search",
                    headers={"X-API-KEY": self.api_key, "Content-Type": "application/json"},
                    json={"q": query, "num": num_results},
                )
                response.raise_for_status()
                data = response.json()

                results = []
                for item in data.get("organic", [])[:num_results]:
                    results.append(
                        f"• {item.get('title', 'N/A')}\n"
                        f"  {item.get('link', '')}\n"
                        f"  {item.get('snippet', '')}\n"
                    )
                return "\n".join(results) if results else "No results found"
        except httpx.HTTPError as e:
            return f"Serper API error: {e}"

    async def _search_brave(self, query: str, num_results: int) -> str:
        """Search using Brave Search API."""
        if not self.api_key:
            return "Error: SEARCH_API_KEY not set for Brave provider"

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(
                    "https://api.search.brave.com/res/v1/web/search",
                    headers={
                        "X-Subscription-Token": self.api_key,
                        "Accept": "application/json",
                    },
                    params={"q": query, "count": num_results},
                )
                response.raise_for_status()
                data = response.json()

                results = []
                for item in data.get("web", {}).get("results", [])[:num_results]:
                    results.append(
                        f"• {item.get('title', 'N/A')}\n"
                        f"  {item.get('url', '')}\n"
                        f"  {item.get('description', '')}\n"
                    )
                return "\n".join(results) if results else "No results found"
        except httpx.HTTPError as e:
            return f"Brave API error: {e}"

    @staticmethod
    def _html_to_text(html: str) -> str:
        """Simple HTML to text conversion."""
        # Remove script and style blocks
        text = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", html, flags=re.DOTALL | re.IGNORECASE)
        # Replace block elements with newlines
        text = re.sub(r"<(br|p|div|h[1-6]|li|tr)[^>]*>", "\n", text, flags=re.IGNORECASE)
        # Remove remaining tags
        text = re.sub(r"<[^>]+>", "", text)
        # Decode common entities
        text = text.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
        text = text.replace("&nbsp;", " ").replace("&quot;", '"')
        # Clean up whitespace
        text = re.sub(r"\n\s*\n+", "\n\n", text)
        text = re.sub(r"[ \t]+", " ", text)
        return text.strip()
