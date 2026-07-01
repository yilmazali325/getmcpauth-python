import httpx
import pytest
import respx

from getmcpauth import McpAuthTokenVerifier

INTROSPECT_URL = "https://getmcpauth.dev/api/oauth/introspect"


@pytest.mark.asyncio
@respx.mock
async def test_active_token_returns_access_token():
    respx.post(INTROSPECT_URL).mock(
        return_value=httpx.Response(
            200,
            json={
                "active": True,
                "scope": "read:files write:files",
                "client_id": "client_abc",
                "sub": "user_123",
                "exp": 9999999999,
                "token_type": "Bearer",
            },
        )
    )
    verifier = McpAuthTokenVerifier(INTROSPECT_URL, registration_secret="secret")

    result = await verifier.verify_token("mcpat_test")

    assert result is not None
    assert result.client_id == "client_abc"
    assert result.scopes == ["read:files", "write:files"]
    assert result.subject == "user_123"


@pytest.mark.asyncio
@respx.mock
async def test_inactive_token_returns_none():
    respx.post(INTROSPECT_URL).mock(return_value=httpx.Response(200, json={"active": False}))
    verifier = McpAuthTokenVerifier(INTROSPECT_URL, registration_secret="secret")

    result = await verifier.verify_token("mcpat_bad")

    assert result is None


@pytest.mark.asyncio
@respx.mock
async def test_cache_hit_skips_second_http_call():
    route = respx.post(INTROSPECT_URL).mock(
        return_value=httpx.Response(200, json={"active": True, "client_id": "c", "scope": ""})
    )
    verifier = McpAuthTokenVerifier(INTROSPECT_URL, registration_secret="secret", cache_ttl=30)

    await verifier.verify_token("mcpat_cached")
    await verifier.verify_token("mcpat_cached")

    assert route.call_count == 1


@pytest.mark.asyncio
@respx.mock
async def test_expired_cache_entry_triggers_new_request():
    route = respx.post(INTROSPECT_URL).mock(
        return_value=httpx.Response(200, json={"active": True, "client_id": "c", "scope": ""})
    )
    verifier = McpAuthTokenVerifier(INTROSPECT_URL, registration_secret="secret", cache_ttl=0)

    await verifier.verify_token("mcpat_nocache")
    await verifier.verify_token("mcpat_nocache")

    assert route.call_count == 2


@pytest.mark.asyncio
@respx.mock
async def test_non_200_response_raises():
    respx.post(INTROSPECT_URL).mock(return_value=httpx.Response(401))
    verifier = McpAuthTokenVerifier(INTROSPECT_URL, registration_secret="bad-secret")

    with pytest.raises(RuntimeError):
        await verifier.verify_token("mcpat_x")
