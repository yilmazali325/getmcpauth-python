"""Convenience builder for mcp.server.auth.settings.AuthSettings pointed at mcpauth."""

from __future__ import annotations

from mcp.server.auth.settings import AuthSettings, ClientRegistrationOptions


def build_auth_settings(
    issuer_url: str,
    *,
    resource_server_url: str,
    required_scopes: list[str] | None = None,
) -> AuthSettings:
    """Build an ``AuthSettings`` for ``FastMCP`` pointed at a mcpauth issuer,
    with Dynamic Client Registration enabled by default — the whole point
    of mcpauth is that MCP clients register themselves automatically.
    """
    return AuthSettings(
        issuer_url=issuer_url,
        resource_server_url=resource_server_url,
        required_scopes=required_scopes or [],
        client_registration_options=ClientRegistrationOptions(enabled=True),
    )
