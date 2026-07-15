from __future__ import annotations

import asyncio
import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

HAS_MCP = importlib.util.find_spec("mcp") is not None


@unittest.skipUnless(HAS_MCP, "Install the mcp extra to run protocol integration tests")
class MCPProtocolTests(unittest.TestCase):
    def test_stdio_discovery_and_round_trip(self) -> None:
        asyncio.run(self._exercise_server())

    async def _exercise_server(self) -> None:
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        with tempfile.TemporaryDirectory() as folder:
            env = os.environ.copy()
            env["PYTHONPATH"] = os.pathsep.join(
                [str(SRC), env.get("PYTHONPATH", "")]
            ).rstrip(os.pathsep)
            env["MEMVERITY_STORE"] = str(Path(folder) / "memory.jsonl")
            parameters = StdioServerParameters(
                command=sys.executable,
                args=["-m", "memverity.mcp_server"],
                env=env,
            )

            async with stdio_client(parameters) as (reader, writer):
                async with ClientSession(reader, writer) as session:
                    await session.initialize()
                    tools = await session.list_tools()
                    names = {tool.name for tool in tools.tools}
                    self.assertEqual(
                        names,
                        {"remember", "verify", "recall", "search", "history",
                         "forget", "status", "verify_answer"},
                    )

                    write = await session.call_tool(
                        "remember",
                        {"key": "project.language", "value": "Python"},
                    )
                    self.assertFalse(write.isError)
                    recall = await session.call_tool("recall", {"key": "project.language"})
                    self.assertFalse(recall.isError)
                    self.assertEqual(recall.structuredContent["value"], "Python")


if __name__ == "__main__":
    unittest.main()
