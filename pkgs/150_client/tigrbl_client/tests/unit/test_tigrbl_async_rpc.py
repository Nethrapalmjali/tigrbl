import json
from unittest.mock import patch

import httpx
import pytest

from tigrbl_client import TigrblClient


@pytest.mark.unit
@pytest.mark.asyncio
async def test_acall_basic():
    """Test basic async RPC call functionality."""
    captured = {}

    async def fake_post(self, url, *, json=None, headers=None):
        captured.update(json=json, url=url, headers=headers)
        request = httpx.Request("POST", url)
        return httpx.Response(
            200, request=request, json={"jsonrpc": "2.0", "result": {"success": True}}
        )

    with patch.object(httpx.AsyncClient, "post", new=fake_post):
        client = TigrblClient("http://example.com/api")
        result = await client.acall("test.method")

    assert captured["json"]["jsonrpc"] == "2.0"
    assert captured["json"]["method"] == "test.method"
    assert captured["json"]["params"] == {}
    assert "id" in captured["json"]
    assert captured["url"] == "http://example.com/api"
    assert captured["headers"]["Content-Type"] == "application/json"
    assert result == {"success": True}


@pytest.mark.unit
@pytest.mark.asyncio
async def test_acall_status_code():
    """Ensure status code is returned and JSON parses correctly."""

    async def fake_post(self, url, *, json=None, headers=None):
        request = httpx.Request("POST", url)
        return httpx.Response(
            201, request=request, json={"jsonrpc": "2.0", "result": {"value": 1}}
        )

    with patch.object(httpx.AsyncClient, "post", new=fake_post):
        client = TigrblClient("http://example.com/api")
        result, status = await client.acall("test.method", status_code=True)

    assert result == {"value": 1}
    assert status == 201


@pytest.mark.unit
@pytest.mark.asyncio
async def test_acall_no_raise_on_http_error():
    """Verify raise_status=False returns response on HTTP errors."""

    async def fake_post(self, url, *, json=None, headers=None):
        request = httpx.Request("POST", url)
        return httpx.Response(
            500, request=request, json={"jsonrpc": "2.0", "result": {"error": True}}
        )

    with patch.object(httpx.AsyncClient, "post", new=fake_post):
        client = TigrblClient("http://example.com/api")
        result, status = await client.acall(
            "test.method", status_code=True, raise_status=False
        )

    assert result == {"error": True}
    assert status == 500


@pytest.mark.unit
@pytest.mark.asyncio
async def test_acall_invalid_json_propagates():
    """Invalid JSON should propagate JSON errors."""

    async def fake_post(self, url, *, json=None, headers=None):
        request = httpx.Request("POST", url)
        return httpx.Response(200, request=request, content=b"not-json")

    with patch.object(httpx.AsyncClient, "post", new=fake_post):
        client = TigrblClient("http://example.com/api")
        with pytest.raises(json.JSONDecodeError):
            await client.acall("test.method")


def _rpc_reply(**payload):
    async def fake_post(self, url, *, json=None, headers=None):
        return httpx.Response(
            200,
            request=httpx.Request("POST", url),
            json={"jsonrpc": "2.0", "id": json["id"], **payload},
        )

    return fake_post


@pytest.mark.unit
@pytest.mark.asyncio
@pytest.mark.parametrize("status_code", [False, True])
@pytest.mark.parametrize("error_code", [False, True])
@pytest.mark.parametrize(
    "reply, expected, rpc_code",
    [
        ({"result": "pong"}, "pong", 0),
        ({"error": {"code": -32601, "message": "Unknown method"}}, None, -32601),
        ({"error": {"message": "Server error"}}, None, -32000),
    ],
    ids=["success", "rpc-error", "missing-code"],
)
async def test_acall_code_combinations(
    status_code, error_code, reply, expected, rpc_code
):
    """An HTTP 200 response can carry either an RPC result or an RPC error."""
    with patch.object(httpx.AsyncClient, "post", new=_rpc_reply(**reply)):
        async with TigrblClient("https://example.org/api") as client:
            result = await client.acall(
                "ping",
                raise_error=False,
                status_code=status_code,
                error_code=error_code,
            )

    if status_code and error_code:
        assert result == (expected, 200, rpc_code)
    elif status_code:
        assert result == (expected, 200)
    elif error_code:
        assert result == (expected, rpc_code)
    else:
        assert result == expected


@pytest.mark.unit
@pytest.mark.asyncio
async def test_acall_raises_rpc_error_with_code_and_message():
    error = {"code": -32601, "message": "Unknown method"}
    with patch.object(httpx.AsyncClient, "post", new=_rpc_reply(error=error)):
        async with TigrblClient("https://example.org/api") as client:
            with pytest.raises(RuntimeError, match="RPC error -32601: Unknown method"):
                await client.acall("missing", raise_error=True)
