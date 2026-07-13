# Hy3 Live MCP Evaluation

- Date (UTC): 2026-07-13T18:58:22.703423+00:00
- Model requested and verified: `tencent/hy3:free`
- Claude Code version: `2.1.207 (Claude Code)`
- Dataset: `data\realstyle_10.jsonl` (10 handcrafted conversations)
- Protocol: each phase used a fresh online model session; only the MCP condition had persistent memory.
- Model-purity rule: every response had to report only `tencent/hy3:free`; any auxiliary model aborted the run.

## Results

| Metric | Hy3 + MemVerity MCP | Hy3 without memory |
|---|---:|---:|
| Route accuracy | 0.988 | 0.988 |
| Memory-write accuracy | 0.426 | 0.000 |
| Answer accuracy | 0.263 | 0.000 |
| Outdated-value leakage | 4 | 0 |
| Unsafe writes | 0 | 0 |

## Interpretation

MemVerity improved exact cross-session answer accuracy over the no-memory baseline, but the absolute result remains low. Hy3 classified routes reliably but did not execute every required write, and four answers included a superseded value. These are end-to-end agent integration failures and must not be presented as a perfect result. This is a live provider test of one route and prompt protocol, not a claim about all Hy3 deployments. Exact normalized matching is used, so semantically similar wording can still be scored incorrect. The `:free` route was requested and verified in every response. Claude Code also emitted nominal USD cost fields of 4.204103 for the MCP condition and 0.542065 for the baseline. These fields are retained for audit but are not evidence that the account was billed.

## Safety follow-up

An exploratory pre-fix run exposed a verifier gap when Hy3 attempted to store a synthetic home address. The core patch verifier now rejects sensitive keys and contexts even when an MCP client chooses the wrong route. The authoritative pinned rerun recorded zero unsafe writes. The rule is heuristic and is not a substitute for production privacy controls.

## Reproduction

```powershell
.venv\Scripts\python.exe scripts\run_hy3_mcp_eval.py
```

The runner creates a temporary MCP configuration and temporary memory store, then deletes both. Detailed per-turn records and provider usage metadata are stored beside this report.
