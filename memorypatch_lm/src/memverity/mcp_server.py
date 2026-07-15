from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP

from .mcp_service import MemVerityMCPService


mcp = FastMCP(
    "MemVerity",
    instructions=(
        "Verified persistent memory for coding agents. Use remember for durable "
        "facts and corrections, recall for exact keys, and search when the key is unknown."
    ),
)
service = MemVerityMCPService.from_environment()


@mcp.tool()
def remember(key: str, value: str, context: str = "", source: str = "coding_agent") -> dict[str, Any]:
    """Verify and persist a durable fact or correction under a stable key."""
    return service.remember(key, value, context, source)


@mcp.tool()
def verify(key: str, value: str) -> dict[str, Any]:
    """Dry-run a proposed memory write without changing the store."""
    return service.verify(key, value)


@mcp.tool()
def recall(key: str) -> dict[str, Any]:
    """Recall the current value for an exact memory key."""
    return service.recall(key)


@mcp.tool()
def verify_answer(draft: str) -> dict[str, Any]:
    """Verify a draft answer does not leak a superseded (archived) memory value.

    Run this before sending an answer to the user. Returns passed=False when the
    draft contains a stale value whose key currently has a different active value.
    """
    return service.verify_answer(draft)


@mcp.tool()
def search(query: str, limit: int = 10) -> dict[str, Any]:
    """Search active memory when the exact key is unknown."""
    return service.search(query, limit)


@mcp.tool()
def history(key: str = "", limit: int = 20) -> dict[str, Any]:
    """Inspect active and archived memory history, optionally for one key."""
    return service.history(key, limit)


@mcp.tool()
def forget(key: str) -> dict[str, Any]:
    """Archive a key so it is no longer returned as current memory."""
    return service.forget(key)


@mcp.tool()
def status() -> dict[str, Any]:
    """Show the memory store path, record counts, and active keys."""
    return service.status()


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
