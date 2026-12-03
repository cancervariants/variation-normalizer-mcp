"""Configuration for the Variation Normalizer MCP server."""

from urllib.parse import urlsplit

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Validate configuration loaded from .env files and environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        populate_by_name=True,
        frozen=True,
        extra="ignore",
        hide_input_in_errors=True,
    )

    variation_normalizer_api_url: str = Field(
        default="http://localhost:8001/variation",
        alias="VARIATION_NORMALIZER_API_URL",
        min_length=1,
    )
    variation_normalizer_api_timeout: float = Field(
        default=10.0,
        alias="VARIATION_NORMALIZER_API_TIMEOUT",
        gt=0,
        allow_inf_nan=False,
    )
    max_response_bytes: int = Field(
        default=1_048_576, alias="VARIATION_NORMALIZER_MAX_RESPONSE_BYTES", gt=0
    )

    variation_normalizer_max_calls_per_minute: int = Field(
        default=30, alias="VARIATION_NORMALIZER_MAX_CALLS_PER_MINUTE", gt=0
    )
    variation_normalizer_max_calls_per_hour: int = Field(
        default=500, alias="VARIATION_NORMALIZER_MAX_CALLS_PER_HOUR", gt=0
    )

    @field_validator("variation_normalizer_api_url")
    @classmethod
    def validate_api_url(cls, value: str) -> str:
        """Require an HTTP(S) service URL without credentials, query, or fragment.

        :param value: Resolved service URL.
        :return: Valid service URL, preserving any path prefix.
        :raises ValueError: If the URL is invalid or includes prohibited components.
        """
        error_message = "Variation Normalizer API URL must be HTTP(S) without credentials, query, or fragment."
        try:
            parsed_url = urlsplit(value)
        except ValueError:
            raise ValueError(error_message) from None

        if (
            parsed_url.scheme not in {"http", "https"}
            or not parsed_url.hostname
            or parsed_url.query
            or parsed_url.fragment
            or parsed_url.username is not None
            or parsed_url.password is not None
        ):
            raise ValueError(error_message)
        return value

    @field_validator("max_response_bytes", mode="before")
    @classmethod
    def validate_resource_limit_type(cls, value: object) -> object:
        """Accept integer limits and strings loaded from configuration sources.

        :param value: Resource limit before settings type conversion.
        :return: Value for positive integer parsing.
        :raises ValueError: If the limit is neither an integer nor a string.
        """
        if type(value) is not int and not isinstance(value, str):
            error_message = "Resource limits must be positive integers."
            raise ValueError(error_message)
        return value
