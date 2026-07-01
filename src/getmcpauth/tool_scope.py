"""MCP-native tool scoping: map an OAuth scope directly to an MCP tool name.

Scopes are formatted ``tool:<name>``, matching the real ``tools/call``
JSON-RPC request shape (``{"method": "tools/call", "params": {"name": ...}}``).
A token holding the wildcard ``tool:*`` scope is treated as unrestricted,
for backward compatibility with tokens that don't use tool-level scoping.
"""

from __future__ import annotations

TOOL_SCOPE_PREFIX = "tool:"
WILDCARD_SCOPE = "tool:*"


def required_scope_for_call(body: dict) -> str | None:
    """Given a parsed JSON-RPC request body, return the scope string a
    caller must hold to make this call, or ``None`` if the method isn't a
    ``tools/call`` (scoping only gates invocation, not discovery — methods
    like ``tools/list``, ``resources/*``, and ``initialize`` are unaffected).
    """
    if body.get("method") != "tools/call":
        return None
    name = body.get("params", {}).get("name")
    return f"{TOOL_SCOPE_PREFIX}{name}" if name else None


def is_authorized(required_scope: str | None, granted_scopes: list[str]) -> bool:
    if required_scope is None:
        return True
    return required_scope in granted_scopes or WILDCARD_SCOPE in granted_scopes


def check_batch(bodies: list[dict], granted_scopes: list[str]) -> list[str]:
    """Check a batch of JSON-RPC requests (a single HTTP request can carry
    an array of calls). Returns the list of scope strings that were
    required but missing — an empty list means the whole batch is authorized.
    """
    missing: list[str] = []
    for body in bodies:
        required = required_scope_for_call(body)
        if required is not None and not is_authorized(required, granted_scopes):
            missing.append(required)
    return missing
