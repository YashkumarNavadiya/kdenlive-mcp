"""Model Context Protocol (MCP) server for Kdenlive & MLT."""

from .server import TOOLS, handle_rpc_request, main

__all__ = ["TOOLS", "handle_rpc_request", "main"]
