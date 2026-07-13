# MemVerity v0.3.0

MemVerity v0.3.0 adds a local MCP server so compatible coding agents can use
verified persistent memory without a second model backend or cloud service.

## Highlights

- Clone-and-simulate verification for corrections and compaction.
- Archive-don't-delete memory with rollback history.
- Original-key addressability after multi-key compaction.
- Rule, full-context, append, vector, DCR, fixed-schema LLM, and open-world LLM
  systems under one evaluation harness.
- Guardrails-on/off and templated/adversarial honesty matrix.
- Transformers and OpenAI-compatible backends.
- Local JSONL persistence, ingestion pipeline, and HTTP service.
- Local stdio MCP integration for Codex, Claude Code, OpenCode, and compatible
  clients.
- Seven focused MCP tools: remember, verify, recall, search, history, forget,
  and status.
- Cross-platform CI, evidence checksums, and public release documentation.

## Repository cleanup

- Removed unrelated scratch code and runtime state.
- Removed reverted prompt-experiment outputs, pilot datasets, duplicate audits,
  and partial matrix scripts.
- Kept the authoritative datasets, detailed benchmark records, summaries,
  figures, and checksums required for research auditability.

## Validated results

- Core and MCP service tests: 8/8 without the optional SDK.
- MCP protocol test: stdio initialization, seven-tool discovery, verified write,
  and recall round trip passed with MCP Python SDK 1.28.1.
- Patch verifier: 10/10.
- Canonicalization: 12/12.
- Fifty-user templated fixed-key accuracy/stale resolutions:
  - verified MemVerity: 1.000 / 0;
  - simple append: 0.455 / 150;
  - vector append: 0.455 / 100.
- Realistic-style Qwen 1.5B guardrails-off: route 0.375, memory-write 0.149,
  answer 0.105, outdated leakage 0.

The low realistic-style routing and answer numbers are intentionally reported.
This release demonstrates memory-state verification, not production-quality
open-world understanding.

## Important limitations

- Research prototype; not production hardened.
- HTTP service has no authentication or TLS.
- Realistic-style conversations are handcrafted, not human-subject data.
- Secret detection and source trust are heuristics.
- Model weights are not included.
- MCP storage is local and unencrypted; use a separate store per trusted user
  or project.

See `README.md`, `MCP.md`, `STATUS.md`, `REPRODUCIBILITY.md`, and `SECURITY.md`
before use.
