"""HTTP contract and failure handling tests."""

import json
from unittest.mock import MagicMock

import pytest
import requests

from variation_normalizer_mcp.clients.variation_normalizer import (
    APIError,
    VariationNormalizerClient,
)
from variation_normalizer_mcp.config import Settings


@pytest.fixture
def http_get(monkeypatch):
    """Provide a streamed HTTP response without network access."""
    get = MagicMock()
    response = get.return_value.__enter__.return_value
    response.status_code = 200
    response.iter_content.return_value = [
        json.dumps(
            {
                "search_term": "BRAF V600E",
                "variations": [],
                "warnings": ["unresolved"],
                "service_meta_": {},
                "extra": 1,
            }
        ).encode()
    ]
    monkeypatch.setattr(requests, "get", get)
    return get


def test_translation_preserves_response_and_url_prefix(http_get):
    client = VariationNormalizerClient(
        Settings.model_validate(
            {"variation_normalizer_api_url": "https://example.org/prefix/"}
        )
    )
    result = client.to_vrs("NM_004333.4:c.1799T>A")
    assert result.warnings == ["unresolved"]
    assert result.variations == []
    assert result.model_dump()["extra"] == 1
    assert http_get.call_args.args == ("https://example.org/prefix/to_vrs",)
    assert http_get.call_args.kwargs["params"] == {"q": "NM_004333.4:c.1799T>A"}
    assert http_get.call_args.kwargs["allow_redirects"] is False
    assert http_get.call_args.kwargs["timeout"] == 10


def test_normalize_options(http_get):
    http_get.return_value.__enter__.return_value.iter_content.return_value = [
        b'{"variation_query":"q","warnings":[],"service_meta_":{}}'
    ]
    client = VariationNormalizerClient()
    assert (
        client.normalize("q", "copy_number_count", 0, input_assembly="GRCh37").variation
        is None
    )
    assert http_get.call_args.args == ("http://localhost:8001/variation/normalize",)
    assert http_get.call_args.kwargs["params"] == {
        "q": "q",
        "hgvs_dup_del_mode": "copy_number_count",
        "baseline_copies": 0,
        "input_assembly": "GRCh37",
    }


@pytest.mark.parametrize("status", [302, 422, 503])
def test_http_errors(http_get, status):
    http_get.return_value.__enter__.return_value.status_code = status
    with pytest.raises(APIError, match=f"HTTP {status}"):
        VariationNormalizerClient().to_vrs("BRAF V600E")


@pytest.mark.parametrize("body", [b"not json", b"[]", b"{}"])
def test_invalid_responses(http_get, body):
    http_get.return_value.__enter__.return_value.iter_content.return_value = [body]
    with pytest.raises(APIError, match="invalid response"):
        VariationNormalizerClient().to_vrs("BRAF V600E")


@pytest.mark.usefixtures("http_get")
def test_response_limit():
    with pytest.raises(APIError, match="byte limit"):
        VariationNormalizerClient(
            Settings.model_validate({"max_response_bytes": 5})
        ).to_vrs("q")


def test_timeout_hides_request_details(http_get):
    http_get.side_effect = requests.Timeout("private URL")
    with pytest.raises(APIError, match="Unable to complete") as exc:
        VariationNormalizerClient().to_vrs("q")
    assert "private" not in str(exc.value)


@pytest.mark.parametrize("q", ["", "  "])
def test_blank_query_never_calls_http(http_get, q):
    """Reject empty and whitespace-only queries before sending an HTTP request."""
    with pytest.raises(ValueError, match="q must be a nonblank string"):
        VariationNormalizerClient().to_vrs(q)
    http_get.assert_not_called()


def test_client_forwards_query_longer_than_mcp_limit(http_get):
    """Let the upstream service handle long queries from direct client calls."""
    q = "A" * 4097

    VariationNormalizerClient().to_vrs(q)

    assert http_get.call_args.kwargs["params"] == {"q": q}
