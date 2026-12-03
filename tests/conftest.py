"""Configuration and shared fixtures for the test suite."""

from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def isolated_config(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Keep host environment settings and .env files out of tests."""
    for key in (
        "VARIATION_NORMALIZER_API_URL",
        "VARIATION_NORMALIZER_API_TIMEOUT",
        "VARIATION_NORMALIZER_MAX_RESPONSE_BYTES",
        "VARIATION_NORMALIZER_MAX_CALLS_PER_MINUTE",
        "VARIATION_NORMALIZER_MAX_CALLS_PER_HOUR",
    ):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.chdir(tmp_path)
