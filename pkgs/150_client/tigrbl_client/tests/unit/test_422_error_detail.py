import httpx
import pytest

from tigrbl_client._crud import CRUDMixin


class DummyClient(CRUDMixin):
    pass


def test_process_response_422_includes_detail():
    client = DummyClient()
    request = httpx.Request("POST", "http://example.com/services")
    response = httpx.Response(
        422,
        json={"detail": [{"loc": ["body", "tenant_id"], "msg": "Field required"}]},
        request=request,
    )
    with pytest.raises(httpx.HTTPStatusError) as exc:
        client._process_response(response)
    assert "Field required" in str(exc.value)


def test_plain_text_422_preserves_error_detail_and_http_objects():
    request = httpx.Request("POST", "https://example.org/items")
    response = httpx.Response(422, text="Missing item name", request=request)

    with pytest.raises(httpx.HTTPStatusError) as exc:
        DummyClient()._process_response(response)

    assert "Missing item name" in str(exc.value)
    assert exc.value.request is request
    assert exc.value.response is response


def test_plain_text_422_returns_body_and_status_when_not_raising():
    response = httpx.Response(422, text="Missing item name")

    result = DummyClient()._process_response(
        response, raise_status=False, status_code=True
    )

    assert result == ("Missing item name", 422)
