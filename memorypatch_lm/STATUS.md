# MemVerity - Authoritative Status

Last updated: 2026-07-14

## Verdict

The research prototype is feature-complete for its current Phase 1–2 scope:
verified corrections, archive-don't-delete storage, compaction, cross-source
consolidation, local/web ingestion, Transformers and OpenAI-compatible backends,
an HTTP service, a local coding-agent MCP server, and reproducible evaluation
scripts are implemented.

The controller is reliable at preventing stale active memory in the recorded
runs. The open-world router is not production-quality: the honest real-style
guardrails-off answer accuracy is 0.105 on Qwen2.5-1.5B and 0 on the tested
Mythos Nano 3B build. Claims must therefore distinguish memory-state safety
from routing and answer quality.

## Current verified code state

- The main benchmark runtime regression (`MemoryStatus` missing import) is fixed.
- Patch verification passes 10/10 deterministic cases.
- Canonicalization passes 12/12 cases and invariants.
- Compaction archives six physical records in the demo while preserving exact
  retrieval for every covered original key through summary metadata.
- Compaction rollback and JSONL persistence are regression-tested.
- Vector-memory leakage is measured through its retrieval path instead of being
  silently reported as zero. On the 50-user templated Task 8 dataset it returns
  stale values for 100 scenario-key checks; simple append memory has 150.
- `python -m unittest discover -s tests -v` passes the core regression suite.
- Runtime and packaging dependencies are aligned; `bitsandbytes` is an optional
  `quantization` extra, not a required dependency.
- The optional `mcp` extra installs a local stdio server with seven tools for
  verified writes, dry-run verification, recall, search, history, archival
  forgetting, and store status.
- MCP service tests cover correction persistence, rejected writes, restart
  recovery, search, forgetting, and dry-run behavior. The protocol integration
  test verifies stdio initialization, exact tool discovery, and a write/recall
  round trip when the `mcp` extra is installed.
- Patch verification now rejects common sensitive keys and contexts even if an
  MCP client incorrectly attempts the write. The regression suite has 10 tests.

## Recorded evidence

### Fixed-key benchmark

- Rule `memverity`: templated accuracy 1.000, adversarial accuracy 0.000,
  leakage 0. This demonstrates that regex extraction does not generalize.
- Qwen2.5-1.5B `llm_memverity`, 20-user adversarial guardrails-off: accuracy
  0.982, leakage 0. This is the fixed-key synthetic headline, not the
  open-world headline.
- Task 8 templated, 50 users: verified memory 1.000/0 leakage; simple append
  0.455/150 stale checks; vector memory 0.455/100 stale retrieval checks.

### Open-world benchmark

The authoritative Task 7 results are the baseline files named
`task7_50_adversarial_*` and `task7_200_adversarial_*`:

| Users | Variant | Guardrails | Route | Memory write | Answer | Leakage |
|---:|---|---|---:|---:|---:|---:|
| 50 | adversarial | on | 0.694 | 0.553 | 0.527 | 0 |
| 50 | adversarial | off | 0.576 | 0.553 | 0.333 | 0 |
| 200 | adversarial | on | 0.701 | 0.578 | 0.538 | 0 |
| 200 | adversarial | off | 0.584 | 0.578 | 0.333 | 0 |
| 50 | templated | on | 0.824 | 0.500 | 0.500 | 0 |
| 50 | templated | off | 0.588 | 0.500 | 0.333 | 0 |
| 200 | templated | on | 0.824 | 0.500 | 0.500 | 0 |
| 200 | templated | off | 0.588 | 0.500 | 0.333 | 0 |

A prompt-exemplar experiment abbreviated as `task7_50_adv_*` was reverted
because it regressed the guardrails-off system. Its obsolete output files were
removed in v0.3.0 and are not part of the evidence manifest.

### Real-style evaluation

Ten handcrafted realistic conversations / 80 turns were run through the live
`OpenWorldMemVerityAgent`:

| Model | Guardrails | Route | Memory write | Answer | Leakage |
|---|---|---:|---:|---:|---:|
| Qwen2.5-1.5B | on | 0.613 | 0.298 | 0.526 | 0 |
| Qwen2.5-1.5B | off | 0.375 | 0.149 | 0.105 | 0 |
| Mythos Nano 3B | on | 0.300 | 0.000 | 0.000 | 0 |
| Mythos Nano 3B | off | 0.238 | 0.000 | 0.000 | 0 |

These results support the verified-store safety claim but show that routing and
extraction are the main bottleneck.

### Live Hy3 MCP evaluation

The same 10 handcrafted conversations were reorganized as eight fresh-session
phases. Both conditions received the same current messages; only the MCP
condition could use persistent memory. Every provider response reported only
`tencent/hy3:free`; runs with an auxiliary model are rejected by the runner.

| Condition | Route | Memory write | Answer | Leakage | Unsafe writes |
|---|---:|---:|---:|---:|---:|
| Hy3 + MemVerity MCP | 0.988 | 0.426 | 0.263 | 4 | 0 |
| Hy3, no memory | 0.988 | 0.000 | 0.000 | 0 | 0 |

MemVerity improved exact cross-session answers from 0/19 to 5/19, but this is
not a strong absolute result. Hy3 did not execute every required memory write,
and four answers contained a superseded value. The no-memory leakage count of
zero is not a safety success because that condition persisted nothing.

### Other evidence

- Cross-source benchmark: accept/reject/active-value metrics 1.0 on its crafted
  cases; one old value archived and one private claim rejected.
- STALE-axis/DCR replication: Qwen+guardrails route 0.800, memory write 0.538,
  answer 0.429, leakage 0. The dataset reproduces the probe shape; it is not the
  original STALE dataset.
- Ingestion: a small local corpus and four live web sources were evaluated.
- HTTP service: `/health`, `/route`, `/remember`, `/answer`, `/memory`, `/reset`.
- MCP server: `memverity-mcp`, with configuration examples for Codex, Claude
  Code, OpenCode, and generic MCP clients in `MCP.md`.

## Remaining engineering work

1. Optionally rerun the expensive Qwen matrices from the final commit. Existing
   LLM outputs remain valid for router prompts unchanged by the stabilization
   pass, but a final artifact checksum/reproduction run is preferable.
2. Treat LoRA or a larger router as future work, not a blocker for the verified
   memory controller.

## Evaluation rules

- Always report guardrails-on and guardrails-off separately.
- Treat adversarial guardrails-off as the model-only headline.
- Do not reconstruct the reverted `task7_50_adv_*` experiment as a current
  result.
- Do not infer answer quality from leakage=0; a system that writes nothing also
  cannot leak stale stored values.
- Do not describe the handcrafted `realstyle_10` dataset as real user data.
- Knowledge-source consolidation is trust/evidence verified; conversational
  corrections and compactions are behaviorally patch-verified. Do not claim
  every initial write passes the behavioral patch verifier.
