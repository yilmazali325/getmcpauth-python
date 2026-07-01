"""Token verification against mcpauth's RFC 7662 /introspect endpoint."""

from __future__ import annotations

import time

import httpx
from mcp.server.auth.provider import AccessToken, TokenVerifier

DEFAULT_CACHE_TTL_SECONDS = 30.0
# Mirrors the Node SDK's cap — a long-running MCP server process handling
# many distinct tokens shouldn't grow this cache unboundedly.
MAX_CACHE_ENTRIES = 10_000


class McpAuthTokenVerifier(TokenVerifier):
    """Implements the official MCP SDK's ``TokenVerifier`` protocol by
    calling mcpauth's RFC 7662 ``/introspect`` endpoint. Successful
    verifications are cached in-process for ``cache_ttl`` seconds — every
    uncached call is a network round trip plus a database query on
    mcpauth's end, and an MCP server can easily see dozens of tool calls
    per agent conversation.
    """

    def __init__(
        self,
        introspection_url: str,
        *,
        registration_secret: str,
        cache_ttl: float = DEFAULT_CACHE_TTL_SECONDS,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self._url = introspection_url
        self._registration_secret = registration_secret
        self._ttl = cache_ttl
        self._cache: dict[str, tuple[AccessToken, float]] = {}
        self._client = http_client

    async def verify_token(self, token: str) -> AccessToken | None:
        now = time.monotonic()
        cached = self._cache.get(token)
        if cached and cached[1] > now:
            return cached[0]

        client = self._client or httpx.AsyncClient()
        try:
            response = await client.post(
                self._url,
                data={"token": token},
                headers={"Authorization": f"Bearer {self._registration_secret}"},
            )
        finally:
            if self._client is None:
                await client.aclose()

        if response.status_code != 200:
            # A non-200 here means our own introspection call is
            # misconfigured or unreachable (bad registration_secret,
            # network issue) — that's our fault, not the caller's, so
            # raise rather than silently treating every token as invalid.
            raise RuntimeError(
                f"mcpauth introspection request failed with status {response.status_code}"
            )

        data = response.json()
        if not data.get("active"):
            # Deliberately not cached — a token that's invalid now
            # shouldn't stay rejected for the full TTL once it becomes valid.
            self._cache.pop(token, None)
            return None

        scope_string = data.get("scope") or ""
        access_token = AccessToken(
            token=token,
            client_id=data.get("client_id", ""),
            scopes=scope_string.split(),
            expires_at=data.get("exp"),
            subject=data.get("sub"),
        )

        if self._ttl > 0:
            self._set_cached(token, access_token, now)

        return access_token

    def _set_cached(self, token: str, access_token: AccessToken, now: float) -> None:
        if len(self._cache) >= MAX_CACHE_ENTRIES:
            oldest_key = next(iter(self._cache), None)
            if oldest_key is not None:
                self._cache.pop(oldest_key, None)
        self._cache[token] = (access_token, now + self._ttl)
