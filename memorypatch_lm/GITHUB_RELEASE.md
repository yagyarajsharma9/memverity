# MemVerity v0.3.1

MemVerity v0.3.1 validates the MCP integration with a pure live Hy3 experiment,
adds verifier-level sensitive-data rejection, and preserves complete evidence
for the matched persistent-memory and no-memory conditions.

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
- Pure `tencent/hy3:free` evaluation across 10 handcrafted conversations and
  80 turns per condition, with fresh sessions and strict model-purity checks.
- Sensitive key and context rejection in the core patch verifier.
- Cross-platform CI, evidence checksums, and public release documentation.

## Live Hy3 results

- Hy3 + MemVerity MCP: route 0.988, write 0.426, exact answer 0.263,
  four outdated-value leaks, and zero unsafe writes.
- Hy3 without memory: route 0.988, write 0.000, exact answer 0.000, and zero
  outdated-value leaks because no state was persisted.
- MemVerity improved exact cross-session answers from 0/19 to 5/19, but the
  absolute result remains low and is reported as a limitation.

## Validated results

- Core and MCP service tests: 10/10 with the optional SDK.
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
- Hy3 omitted many expected tool writes and produced four stale answers.
- Model weights are not included.
- MCP storage is local and unencrypted; use a separate store per trusted user
  or project.

See `README.md`, `MCP.md`, `STATUS.md`, `REPRODUCIBILITY.md`, and `SECURITY.md`
before use.
