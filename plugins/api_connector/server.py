"""API Connector MCP Plugin server — universal REST/GraphQL API client."""

from __future__ import annotations

import json
import os
from typing import Any

import httpx
from mcp.server import Server

from shared.base_plugin import BasePlugin
from shared.utils import safe_json, truncate


class ApiConnectorPlugin(BasePlugin):
    name = "api_connector"
    version = "0.1.0"
    description = "Universal REST and GraphQL API connector"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.timeout = int(os.environ.get("API_TIMEOUT", "60"))
        self.default_headers: dict[str, str] = {}

        # Load default headers from env
        headers_json = os.environ.get("API_DEFAULT_HEADERS", "{}")
        try:
            self.default_headers = json.loads(headers_json)
        except json.JSONDecodeError:
            pass

    def register_tools(self, server: Server) -> None:
        plugin = self

        @server.tool()
        async def rest_request(
            url: str,
            method: str = "GET",
            headers: str = "{}",
            body: str = "",
            query_params: str = "{}",
        ) -> str:
            """Make a REST API request.

            Args:
                url: The API endpoint URL
                method: HTTP method (GET, POST, PUT, PATCH, DELETE)
                headers: JSON string of request headers
                body: Request body (JSON string for POST/PUT/PATCH)
                query_params: JSON string of query parameters
            """
            try:
                req_headers = {**plugin.default_headers, **json.loads(headers)}
            except json.JSONDecodeError:
                req_headers = dict(plugin.default_headers)

            try:
                params = json.loads(query_params) if query_params else {}
            except json.JSONDecodeError:
                params = {}

            try:
                async with httpx.AsyncClient(
                    timeout=plugin.timeout, follow_redirects=True
                ) as client:
                    kwargs: dict[str, Any] = {
                        "method": method.upper(),
                        "url": url,
                        "headers": req_headers,
                        "params": params,
                    }
                    if body and method.upper() in ("POST", "PUT", "PATCH"):
                        try:
                            kwargs["json"] = json.loads(body)
                        except json.JSONDecodeError:
                            kwargs["content"] = body

                    response = await client.request(**kwargs)

                    result = {
                        "status_code": response.status_code,
                        "headers": dict(response.headers),
                    }

                    try:
                        result["body"] = response.json()
                    except (json.JSONDecodeError, ValueError):
                        result["body"] = response.text[:10_000]

                    return truncate(safe_json(result), max_length=50_000)
            except httpx.HTTPError as e:
                return f"HTTP error: {e}"

        @server.tool()
        async def graphql_query(
            url: str,
            query: str,
            variables: str = "{}",
            headers: str = "{}",
        ) -> str:
            """Execute a GraphQL query.

            Args:
                url: GraphQL endpoint URL
                query: GraphQL query string
                variables: JSON string of query variables
                headers: JSON string of request headers
            """
            try:
                req_headers = {
                    "Content-Type": "application/json",
                    **plugin.default_headers,
                    **json.loads(headers),
                }
            except json.JSONDecodeError:
                req_headers = {"Content-Type": "application/json", **plugin.default_headers}

            try:
                vars_dict = json.loads(variables)
            except json.JSONDecodeError:
                vars_dict = {}

            payload = {"query": query, "variables": vars_dict}

            try:
                async with httpx.AsyncClient(
                    timeout=plugin.timeout, follow_redirects=True
                ) as client:
                    response = await client.post(url, json=payload, headers=req_headers)
                    response.raise_for_status()
                    data = response.json()
                    return truncate(safe_json(data), max_length=50_000)
            except httpx.HTTPError as e:
                return f"GraphQL error: {e}"

        @server.tool()
        async def batch_requests(requests_json: str) -> str:
            """Execute multiple API requests in sequence.

            Args:
                requests_json: JSON array of request objects. Each object:
                    {"url": "...", "method": "GET", "headers": {}, "body": ""}
            """
            try:
                requests = json.loads(requests_json)
                if not isinstance(requests, list):
                    return "Error: Expected JSON array of request objects"
            except json.JSONDecodeError:
                return "Error: Invalid JSON"

            results = []
            async with httpx.AsyncClient(
                timeout=plugin.timeout, follow_redirects=True
            ) as client:
                for i, req in enumerate(requests):
                    try:
                        url = req["url"]
                        method = req.get("method", "GET")
                        headers = {**plugin.default_headers, **req.get("headers", {})}
                        body = req.get("body")

                        kwargs: dict[str, Any] = {
                            "method": method,
                            "url": url,
                            "headers": headers,
                        }
                        if body:
                            try:
                                kwargs["json"] = json.loads(body) if isinstance(body, str) else body
                            except (json.JSONDecodeError, TypeError):
                                kwargs["content"] = str(body)

                        response = await client.request(**kwargs)
                        try:
                            resp_body = response.json()
                        except (json.JSONDecodeError, ValueError):
                            resp_body = response.text[:2000]

                        results.append({
                            "index": i,
                            "url": url,
                            "status": response.status_code,
                            "body": resp_body,
                        })
                    except Exception as e:
                        results.append({"index": i, "url": req.get("url", "?"), "error": str(e)})

            return truncate(safe_json(results), max_length=50_000)

        @server.tool()
        async def webhook_test(url: str, payload: str = "{}", method: str = "POST") -> str:
            """Send a test webhook payload to a URL.

            Args:
                url: Webhook URL
                payload: JSON payload to send
                method: HTTP method (default: POST)
            """
            try:
                data = json.loads(payload)
            except json.JSONDecodeError:
                return "Error: Invalid JSON payload"

            try:
                async with httpx.AsyncClient(timeout=plugin.timeout) as client:
                    response = await client.request(
                        method,
                        url,
                        json=data,
                        headers={**plugin.default_headers, "Content-Type": "application/json"},
                    )
                    return (
                        f"Status: {response.status_code}\n"
                        f"Headers: {dict(response.headers)}\n"
                        f"Body: {truncate(response.text, 5000)}"
                    )
            except httpx.HTTPError as e:
                return f"Webhook error: {e}"

        @server.tool()
        async def check_endpoint(url: str) -> str:
            """Check if an API endpoint is reachable and get basic info.

            Args:
                url: URL to check
            """
            try:
                async with httpx.AsyncClient(
                    timeout=10, follow_redirects=True
                ) as client:
                    response = await client.head(url)
                    return (
                        f"Status: {response.status_code}\n"
                        f"Content-Type: {response.headers.get('content-type', 'unknown')}\n"
                        f"Server: {response.headers.get('server', 'unknown')}\n"
                        f"Reachable: ✅"
                    )
            except httpx.HTTPError as e:
                return f"Status: Unreachable ❌\nError: {e}"
