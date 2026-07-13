# Development and Maintenance Log

This file records material changes to the public software repository. Benchmark
metrics remain authoritative in `STATUS.md`; release-level changes remain in
`CHANGELOG.md`.

## Before v0.3.0

- MemVerity provided verified correction, archive history, compaction,
  ingestion, local model backends, JSONL persistence, and a loopback HTTP API.
- Coding agents could use the HTTP API only through a custom adapter.
- The repository also retained several development leftovers: a scratch script,
  a generated runtime store, pilot datasets, partial matrix runners, duplicate
  audits, and outputs from a reverted prompt experiment.
- Some commands contained the original developer machine's Python path.

## v0.3.0 implementation

- Added `MemVerityMCPService`, a model-independent persistent service that
  reuses `MemoryStore`, `PatchManager`, and `PatchVerifier`.
- Added the `memverity-mcp` stdio server using the official MCP Python SDK.
- Exposed seven tools: `remember`, `verify`, `recall`, `search`, `history`,
  `forget`, and `status`.
- Added atomic JSONL writes and `MEMVERITY_STORE` configuration.
- Added service tests and a real stdio protocol round-trip test.
- Added Codex, Claude Code, OpenCode, and generic client examples in `MCP.md`.
- Extended CI so the MCP protocol test runs on Windows and Linux with Python
  3.10 and 3.12.
- Moved the heavyweight local-model dependencies into an optional `models`
  extra; MCP-only users install only the lightweight runtime plus MCP SDK.

## Repository audit and cleanup

The audit classified files by one of four purposes: runtime package, automated
test, research evidence, or public maintenance documentation. Files with none
of those purposes were removed.

Removed:

- unrelated `scrap/add_students_scrap.py`;
- generated `data/memory_store.jsonl`;
- two superseded pilot datasets;
- two partial Task 7 runner scripts;
- reverted Task 7 prompt-experiment details and summaries;
- obsolete Task 7 smoke outputs;
- a duplicate model result containing a machine-specific path;
- two ad hoc web-ingestion audit snapshots superseded by the retained ingestion
  benchmark output.

Retained intentionally:

- source modules and CLI scripts required by the package;
- unit and protocol tests;
- authoritative benchmark datasets, detailed records, aggregate summaries, and
  figures needed to audit research claims;
- historical experiment notes that disclose invalid early assumptions;
- architecture, API, security, contribution, citation, release, and
  reproducibility documentation.

## After v0.3.0

- Compatible coding agents can attach through local MCP without a separate LLM
  backend or network port.
- Verified writes persist per project in `.memverity/memory.jsonl` by default.
- Public commands are portable and no longer depend on a personal Python path.
- The private Word manuscript remains excluded through `.gitignore`.
- MCP provides a local research integration, not multi-user production storage.
  Concurrent processes should use separate store files.

## 2026-07-14: live Hy3 MCP integration

Before the run, Claude Code was installed and authenticated but MemVerity was
not registered, the MCP runtime environment did not exist, and `hy3` alone was
not a valid model identifier. Provider discovery identified the exact free
route as `tencent/hy3:free`.

During implementation:

- added a reproducible fresh-session runner using all 10 handcrafted realistic
  conversations, with matched MCP and no-memory conditions;
- pinned every Claude Code model tier to Hy3 and made the runner abort if any
  auxiliary model appears;
- recorded per-phase sessions, usage, detailed scoring, and memory snapshots;
- found an exploratory privacy failure where Hy3 attempted to store a synthetic
  home address, then added a verifier-level sensitive-data rejection rule;
- added a regression test and repeated the live privacy probe successfully;
- reran the complete matrix after the fix.

After the authoritative run, Hy3 + MemVerity scored 0.988 route accuracy,
0.426 write accuracy, and 0.263 exact answer accuracy, compared with 0.988,
0.000, and 0.000 without memory. Four stale-answer leaks remain. Unsafe writes
were zero after the verifier fix. Temporary MCP registration, stores, and the
virtual environment were removed after validation.
