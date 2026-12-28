import pytest

from tigrbl_client._crud import CRUDMixin


@pytest.mark.unit
@pytest.mark.parametrize(
    ("endpoint", "path", "expected"),
    [
        ("https://example.org/api", "items", "https://example.org/api/items"),
        ("https://example.org/api", "/items", "https://example.org/api/items"),
        ("https://example.org/api/", "items", "https://example.org/api/items"),
        ("https://example.org/api/", "/items", "https://example.org/api/items"),
        (
            "https://example.org/api/",
            "items/?page=2",
            "https://example.org/api/items/?page=2",
        ),
    ],
)
def test_build_url_normalizes_only_endpoint_path_boundary(endpoint, path, expected):
    client = CRUDMixin()
    client._endpoint = endpoint

    assert client._build_url(path) == expected
