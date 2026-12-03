"""MCP Server for Variation Normalizer"""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("variation_normalizer_mcp")
except PackageNotFoundError:
    __version__ = "unknown"
finally:
    del version, PackageNotFoundError
