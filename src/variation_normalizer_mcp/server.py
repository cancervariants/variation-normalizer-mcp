"""Run the Variation Normalizer MCP server."""

import time
from collections import deque
from functools import partial
from threading import Lock
from typing import Annotated

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from pydantic import Field

from variation_normalizer_mcp import __version__
from variation_normalizer_mcp.clients.variation_normalizer import (
    APIError,
    Assembly,
    CopyChange,
    DupDelMode,
    NormalizeResponse,
    ToVRSResponse,
    VariationNormalizerClient,
)
from variation_normalizer_mcp.config import Settings


class _RequestBudget:
    """Limit Variation Normalizer traffic from this server process in rolling time windows.

    This guardrail caps aggregate tool traffic to help prevent accidental or
    automated call bursts from overloading Variation Normalizer or consuming its resources.

    The minute and hour limits are configurable through ``VARIATION_NORMALIZER_MAX_CALLS_PER_MINUTE``
    and ``VARIATION_NORMALIZER_MAX_CALLS_PER_HOUR``.
    """

    def __init__(self) -> None:
        """Initialize the call history and its lock."""
        self._calls: deque[float] = (
            deque()
        )  # Elapsed-time timestamps of reserved calls.
        self._lock = Lock()  # Protects call history during concurrent tool requests.

    def reserve(self, settings: Settings) -> None:
        """Reserve one call before requesting Variation Normalizer.

        :param settings: Rolling minute and hour call limits.
        :raises ToolError: If either call limit has been reached.
        """
        with self._lock:
            now = time.monotonic()
            while self._calls and self._calls[0] <= now - 3600:
                self._calls.popleft()

            hour_count = len(self._calls)
            minute_count = sum(call > now - 60 for call in self._calls)

            if (
                minute_count >= settings.variation_normalizer_max_calls_per_minute
                or hour_count >= settings.variation_normalizer_max_calls_per_hour
            ):
                error_message = (
                    "Variation Normalizer tool call limit reached. Try again later."
                )
                raise ToolError(error_message)

            self._calls.append(now)


_request_budget = _RequestBudget()

mcp = FastMCP(
    "variation-normalizer-mcp",
    version=__version__,
    instructions=(
        "Preserve upstream warnings and VRS coordinates exactly; label coordinates as inter-residue. "
        "Answer only questions supported by these tools. If unsupported, explicitly "
        "state that the server cannot answer. If supported but context is insufficient, "
        "ask a focused clarifying question instead of guessing."
    ),
)


def _get_client(settings: Settings | None = None) -> VariationNormalizerClient:
    """Create a lightweight client for each tool call.

    Load settings at call time so configuration errors surface through the tool.

    Clients hold no persistent HTTP session; all share the process request budget.

    :param settings: Validated settings, loaded from the environment if omitted.
    :return: Client using the configured Variation Normalizer service and resource limits.
    :raises ValueError: If client configuration is invalid.
    """
    settings = settings or Settings()
    return VariationNormalizerClient(
        settings=settings, request_guard=partial(_request_budget.reserve, settings)
    )


Query = Annotated[str, Field(min_length=1, max_length=4096)]


@mcp.tool(
    annotations={"readOnlyHint": True, "destructiveHint": False, "openWorldHint": True}
)
def to_vrs(q: Query) -> ToVRSResponse:
    """Translate HGVS, gnomAD VCF, or free text to VRS without liftover or inference.

    Performs fully-justified allele normalization. May return multiple variations.

    :param q: Variation description on GRCh37 or GRCh38.
    :return: Variations, warnings, and service metadata.
    :raises ToolError: If configuration, input, or the HTTP request fails.
    """
    try:
        return _get_client().to_vrs(q)
    except (ValueError, APIError) as exc:
        raise ToolError(str(exc)) from exc


@mcp.tool(
    annotations={"readOnlyHint": True, "destructiveHint": False, "openWorldHint": True}
)
def normalize(
    q: Query,
    hgvs_dup_del_mode: DupDelMode = "default",
    baseline_copies: Annotated[int, Field(strict=True, ge=0)] | None = None,
    copy_change: CopyChange | None = None,
    input_assembly: Assembly | None = None,
) -> NormalizeResponse:
    """Normalize to one VRS variation using GRCh38 liftover and a priority transcript.

    The upstream service may make inferences about the query. Preserve its warnings.

    :param q: HGVS, gnomAD VCF, or free-text variation on GRCh37 or GRCh38.
    :param hgvs_dup_del_mode: Interpretation of HGVS duplications and deletions.
    :param baseline_copies: Required for copy_number_count interpretation.
    :param copy_change: VRS copy-change ontology value; omit for upstream default.
    :param input_assembly: Assembly for genomic free text or gnomAD VCF.
    :return: Variation when resolved, warnings, and service metadata.
    :raises ToolError: If configuration, input, or the HTTP request fails.
    """
    try:
        return _get_client().normalize(
            q, hgvs_dup_del_mode, baseline_copies, copy_change, input_assembly
        )
    except (ValueError, APIError) as exc:
        raise ToolError(str(exc)) from exc


def main() -> None:
    """Run the server over standard input and output."""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
