"""Settings validation tests."""

import pytest
from pydantic import ValidationError

from variation_normalizer_mcp.config import Settings


@pytest.mark.parametrize(
    "url",
    ["ftp://host", "https://u:p@host", "https://host?q=1", "https://host#fragment"],
)
def test_invalid_configuration(url):
    with pytest.raises(ValidationError):
        Settings.model_validate({"variation_normalizer_api_url": url})


def test_environment_configuration(monkeypatch):
    monkeypatch.setenv("VARIATION_NORMALIZER_API_URL", "https://example.org")
    monkeypatch.setenv("VARIATION_NORMALIZER_API_TIMEOUT", "25")
    settings = Settings()
    assert settings.variation_normalizer_api_url == "https://example.org"
    assert settings.variation_normalizer_api_timeout == 25


@pytest.mark.parametrize("value", [True, 100.0, 0, -1])
def test_invalid_response_limit(value):
    """Reject coerced and nonpositive limits."""
    with pytest.raises(ValidationError):
        Settings.model_validate({"max_response_bytes": value})


def test_response_limit_from_environment(monkeypatch):
    """Allow integer strings from environment configuration."""
    monkeypatch.setenv("VARIATION_NORMALIZER_MAX_RESPONSE_BYTES", "2048")
    assert Settings().max_response_bytes == 2048
