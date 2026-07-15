# MCP Integration

MemVerity includes a local stdio MCP server for coding agents. The server uses
the existing verified memory controller and does not require an additional LLM
or paid API.

## Install

From the repository root:

```bash
python -m venv .venv
python -m pip install -e ".[mcp]"
```

Activate the virtual environment before using `memverity-mcp`, or configure the
MCP client with the virtual environment's absolute Python path.

The default store is `.memverity/memory.jsonl` in the MCP process working
directory. Override it with the `MEMVERITY_STORE` environment variable. Use a
different path for each project or user that must remain isolated.

## Tools

| Tool | Purpose |
|---|---|
| `remember` | Verify and persist a new fact or correction |
| `verify` | Dry-run a proposed write without changing memory |
| `recall` | Read the current value for an exact key |
| `search` | Find active memory when the key is unknown |
| `history` | Inspect active and archived records |
| `forget` | Archive a key so it is no longer current |
| `status` | Show the store path, counts, and active keys |
| `verify_answer` | Check a draft answer for leaked superseded (archived) values — run before replying to the user |

Use stable dotted keys such as `project.test_command`, `project.architecture`,
or `user.editor_preference`. The `remember` tool uses `PatchManager`; a rejected
write leaves the persistent store unchanged.

## Claude Code

Windows PowerShell:

```powershell
claude mcp add memverity --scope project --env MEMVERITY_STORE=.memverity/memory.jsonl -- .venv/Scripts/python.exe -m memverity.mcp_server
claude mcp get memverity
```

macOS or Linux:

```bash
claude mcp add memverity --scope project --env MEMVERITY_STORE=.memverity/memory.jsonl -- .venv/bin/python -m memverity.mcp_server
claude mcp get memverity
```

## Codex

Add this to the trusted project's `.codex/config.toml` on Windows:

```toml
[mcp_servers.memverity]
command = ".venv/Scripts/python.exe"
args = ["-m", "memverity.mcp_server"]
env = { MEMVERITY_STORE = ".memverity/memory.jsonl" }
```

On macOS or Linux, replace the command with `.venv/bin/python`.

## OpenCode

Add this to `opencode.jsonc` on Windows:

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "memverity": {
      "type": "local",
      "command": [".venv/Scripts/python.exe", "-m", "memverity.mcp_server"],
      "environment": {
        "MEMVERITY_STORE": ".memverity/memory.jsonl"
      },
      "enabled": true
    }
  }
}
```

On macOS or Linux, replace the first command item with `.venv/bin/python`.

## Generic MCP client

Clients that accept the common `mcpServers` JSON shape can use:

```json
{
  "mcpServers": {
    "memverity": {
      "command": ".venv/Scripts/python.exe",
      "args": ["-m", "memverity.mcp_server"],
      "env": {
        "MEMVERITY_STORE": ".memverity/memory.jsonl"
      }
    }
  }
}
```

Restart the client after adding the configuration. Ask the agent to call
`status`, then test a `remember` and `recall` operation.

## Security

The MCP process is local and uses stdio. It does not open a network port or
require an API key. A connected client can read and modify the configured
memory store. Do not share one store across users who require isolation.
`forget` archives records for audit and is not secure physical deletion.
The verifier rejects common sensitive keys and contexts even when a client
attempts to store them, but this is a keyword heuristic rather than a complete
privacy or secret-scanning system.
