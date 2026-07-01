"""Minimal example: an MCP server protected by mcpauth, using FastMCP."""

import os

from mcp.server.fastmcp import FastMCP

from getmcpauth import McpAuthTokenVerifier, build_auth_settings

mcp = FastMCP(
    "my-server",
    token_verifier=McpAuthTokenVerifier(
        "https://getmcpauth.dev/api/oauth/introspect",
        registration_secret=os.environ["MCPAUTH_SECRET"],
    ),
    auth=build_auth_settings(
        "https://getmcpauth.dev",
        resource_server_url="https://my-server.example.com",
    ),
)


@mcp.tool()
def search_tickets(query: str) -> str:
    """Search support tickets by query."""
    return f"Results for: {query}"


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
