"""Exercise tool discovery and calls through MCP."""

from unittest.mock import MagicMock, patch

import pytest
import requests
from fastmcp import Client
from mcp.types import TextContent

from variation_normalizer_mcp.clients.variation_normalizer import (
    APIError,
    NormalizeResponse,
    ToVRSResponse,
)
from variation_normalizer_mcp.server import mcp


async def test_tools_and_translation():
    async with Client(mcp) as client:
        tools = await client.list_tools()
        assert {tool.name for tool in tools} == {"to_vrs", "normalize"}
        assert all(
            tool.annotations is not None and tool.annotations.read_only_hint
            for tool in tools
        )
        with patch(
            "variation_normalizer_mcp.server.VariationNormalizerClient"
        ) as upstream:
            upstream.return_value.to_vrs.return_value = ToVRSResponse(
                search_term="q", service_meta_={}, warnings=["unresolved"]
            )
            result = await client.call_tool("to_vrs", {"q": "q"})
            assert result.data.warnings == ["unresolved"]
            upstream.return_value.to_vrs.assert_called_once_with("q")


async def test_normalize_copy_change_schema():
    """Expose the supported VRS copy-change values through tool discovery."""
    async with Client(mcp) as client:
        tools = await client.list_tools()

    normalize = next(tool for tool in tools if tool.name == "normalize")
    schema = normalize.input_schema["properties"]["copy_change"]
    values = {value for option in schema["anyOf"] for value in option.get("enum", [])}
    assert values == {
        "complete genomic loss",
        "high-level loss",
        "low-level loss",
        "loss",
        "regional base ploidy",
        "gain",
        "low-level gain",
        "high-level gain",
    }


async def test_invalid_copy_change_rejected():
    """Reject unsupported copy changes before creating an upstream client."""
    async with Client(mcp) as client:
        with patch(
            "variation_normalizer_mcp.server.VariationNormalizerClient"
        ) as upstream:
            result = await client.call_tool(
                "normalize",
                {"q": "q", "copy_change": "amplification"},
                raise_on_error=False,
            )

    assert result.is_error
    upstream.assert_not_called()


async def test_invalid_assembly_rejected():
    async with Client(mcp) as client:
        with patch(
            "variation_normalizer_mcp.server.VariationNormalizerClient"
        ) as upstream:
            with pytest.raises(Exception, match=r"GRCh37|GRCh38"):
                await client.call_tool(
                    "normalize", {"q": "q", "input_assembly": "hg19"}
                )
            upstream.assert_not_called()


async def test_upstream_failure_is_tool_error():
    async with Client(mcp) as client:
        with patch(
            "variation_normalizer_mcp.server.VariationNormalizerClient"
        ) as upstream:
            upstream.return_value.normalize.side_effect = APIError(
                "upstream unavailable"
            )
            result = await client.call_tool(
                "normalize", {"q": "q"}, raise_on_error=False
            )
            assert result.is_error
            content = result.content[0]
            assert isinstance(content, TextContent)
            assert "upstream unavailable" in content.text


async def test_normalize_forwards_options():
    """Keep assembly and copy-number context through the MCP boundary."""
    async with Client(mcp) as client:
        with patch(
            "variation_normalizer_mcp.server.VariationNormalizerClient"
        ) as upstream:
            upstream.return_value.normalize.return_value = NormalizeResponse(
                variation_query="q",
                service_meta_={},
                variation={"type": "CopyNumberCount", "copies": 3},
            )
            result = await client.call_tool(
                "normalize",
                {
                    "q": "q",
                    "hgvs_dup_del_mode": "copy_number_count",
                    "baseline_copies": 2,
                    "input_assembly": "GRCh38",
                },
            )
            assert result.data.variation["copies"] == 3
            upstream.return_value.normalize.assert_called_once_with(
                "q", "copy_number_count", 2, None, "GRCh38"
            )


async def test_request_limit_prevents_second_http_call(monkeypatch):
    """Enforce the shared budget through public MCP calls."""
    monkeypatch.setenv("VARIATION_NORMALIZER_MAX_CALLS_PER_MINUTE", "1")
    get = MagicMock()
    response = get.return_value.__enter__.return_value
    response.status_code = 200
    response.iter_content.return_value = [
        b'{"search_term":"q","variations":[],"warnings":[],"service_meta_":{}}'
    ]
    monkeypatch.setattr(requests, "get", get)
    async with Client(mcp) as client:
        await client.call_tool("to_vrs", {"q": "q"})
        result = await client.call_tool("to_vrs", {"q": "q"}, raise_on_error=False)
    assert result.is_error
    content = result.content[0]
    assert isinstance(content, TextContent)
    assert "call limit reached" in content.text
    get.assert_called_once()
