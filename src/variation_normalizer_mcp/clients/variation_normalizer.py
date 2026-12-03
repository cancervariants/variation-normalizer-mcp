"""Access Variation Normalizer without its database or server dependencies."""

import json
from collections.abc import Callable
from http import HTTPStatus
from typing import Literal, TypeVar

import requests
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from variation_normalizer_mcp.config import Settings

DupDelMode = Literal["default", "copy_number_count", "copy_number_change", "allele"]
Assembly = Literal["GRCh37", "GRCh38"]
CopyChange = Literal[
    "complete genomic loss",
    "high-level loss",
    "low-level loss",
    "loss",
    "regional base ploidy",
    "gain",
    "low-level gain",
    "high-level gain",
]


class APIError(Exception):
    """The upstream service could not provide a valid response."""


class ServiceResponse(BaseModel):
    """Preserve warnings, metadata, and additional upstream fields."""

    model_config = ConfigDict(strict=True, extra="allow")
    warnings: list[str] = Field(default_factory=list)
    service_meta_: dict[str, object]


class ToVRSResponse(ServiceResponse):
    """Translation results, including unresolved queries."""

    search_term: str
    variations: list[dict[str, object]] = Field(default_factory=list)


class NormalizeResponse(ServiceResponse):
    """Normalized variation, absent when the query is unresolved."""

    variation_query: str
    variation: dict[str, object] | None = None


ResponseT = TypeVar("ResponseT", bound=ServiceResponse)


class VariationNormalizerClient:
    """Make bounded HTTP requests to a Variation Normalizer service."""

    def __init__(
        self,
        settings: Settings | None = None,
        *,
        request_guard: Callable[[], None] | None = None,
    ) -> None:
        """Load connection configuration.

        :param settings: Explicit settings, or environment configuration when omitted.
        :param request_guard: Callback that reserves a request or raises to block it.
        :raises ValidationError: If configuration is invalid.
        """
        self.settings = settings if settings is not None else Settings()
        self._request_guard = request_guard

    def _request(
        self, endpoint: str, params: dict[str, str | int | None], model: type[ResponseT]
    ) -> ResponseT:
        """Fetch and validate an upstream response.

        :param endpoint: Relative operation name.
        :param params: Query parameters, with omitted values represented by None.
        :param model: Response schema.
        :return: Response including upstream extra fields.
        :raises ValueError: If the query is not a nonblank string.
        :raises APIError: If HTTP, decoding, size, or schema validation fails.
        """
        q = params["q"]
        if not isinstance(q, str) or not q.strip():
            error_message = "q must be a nonblank string."
            raise ValueError(error_message)

        if self._request_guard is not None:
            self._request_guard()

        try:
            with requests.get(
                f"{self.settings.variation_normalizer_api_url.rstrip('/')}/{endpoint}",
                params={
                    key: value for key, value in params.items() if value is not None
                },
                headers={"Accept": "application/json"},
                timeout=self.settings.variation_normalizer_api_timeout,
                stream=True,
                allow_redirects=False,
            ) as response:
                if (
                    not HTTPStatus.OK
                    <= response.status_code
                    < HTTPStatus.MULTIPLE_CHOICES
                ):
                    error_message = f"Variation Normalizer {endpoint} returned HTTP {response.status_code}."
                    raise APIError(error_message)

                body = bytearray()
                for chunk in response.iter_content(65536):
                    body.extend(chunk)

                    if len(body) > self.settings.max_response_bytes:
                        error_message = (
                            "Variation Normalizer response exceeds the byte limit."
                        )
                        raise APIError(error_message)

                return model.model_validate(json.loads(body))
        except requests.RequestException:
            error_message = (
                f"Unable to complete Variation Normalizer {endpoint} request."
            )
            raise APIError(error_message) from None
        except (ValueError, UnicodeError, ValidationError):
            error_message = (
                f"Variation Normalizer {endpoint} returned an invalid response."
            )
            raise APIError(error_message) from None

    def to_vrs(self, q: str) -> ToVRSResponse:
        """Translate a variation without liftover or inference.

        :param q: HGVS, gnomAD VCF, or free-text variation.
        :return: VRS variations and upstream warnings.
        :raises ValueError: If q is invalid.
        :raises APIError: If the request or response is invalid.
        """
        return self._request("to_vrs", {"q": q}, ToVRSResponse)

    def normalize(
        self,
        q: str,
        hgvs_dup_del_mode: DupDelMode = "default",
        baseline_copies: int | None = None,
        copy_change: CopyChange | None = None,
        input_assembly: Assembly | None = None,
    ) -> NormalizeResponse:
        """Normalize with upstream liftover and transcript prioritization.

        :param q: HGVS, gnomAD VCF, or free-text variation.
        :param hgvs_dup_del_mode: Interpretation of HGVS duplications and deletions.
        :param baseline_copies: Baseline for copy-number-count interpretation.
        :param copy_change: VRS copy-change ontology value.
        :param input_assembly: Assembly for genomic free text or gnomAD VCF.
        :return: Normalized variation and upstream warnings.
        :raises ValueError: If q is invalid.
        :raises APIError: If the request or response is invalid.
        """
        return self._request(
            "normalize",
            {
                "q": q,
                "hgvs_dup_del_mode": hgvs_dup_del_mode,
                "baseline_copies": baseline_copies,
                "copy_change": copy_change,
                "input_assembly": input_assembly,
            },
            NormalizeResponse,
        )
