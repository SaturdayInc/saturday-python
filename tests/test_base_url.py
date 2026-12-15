"""The environment follows the key when no base_url is given."""

import pytest

from saturday import Saturday


@pytest.mark.parametrize(
    "key, expected",
    [
        ("sk_test_abc", "https://test-api.saturday.fit"),
        ("cp_test_abc", "https://test-api.saturday.fit"),
        ("sk_live_abc", "https://api.saturday.fit"),
        ("cp_live_abc", "https://api.saturday.fit"),
    ],
)
def test_default_base_url_follows_the_key(key, expected):
    with Saturday(api_key=key) as client:
        assert client._base_url == expected
        assert str(client._client.base_url).rstrip("/") == expected


@pytest.mark.parametrize(
    "key, override, expected",
    [
        ("sk_test_abc", "https://api.saturday.fit/", "https://api.saturday.fit"),
        ("cp_test_abc", "https://example.test/api/", "https://example.test/api"),
        ("sk_live_abc", "https://example.test/api/", "https://example.test/api"),
        ("cp_live_abc", "https://test-api.saturday.fit/", "https://test-api.saturday.fit"),
    ],
)
def test_explicit_base_url_wins(key, override, expected):
    with Saturday(api_key=key, base_url=override) as client:
        assert client._base_url == expected
        assert str(client._client.base_url).rstrip("/") == expected


def test_bearer_token_without_key_uses_production():
    with Saturday(api_key="", bearer_token="eyJ.x.y") as client:
        assert client._base_url == "https://api.saturday.fit"
