# MemoryPatch-LM v0.1.0

First public research-software release of MemoryPatch-LM, a training-free
controller for behaviorally verified persistent memory in small LLM agents.

## Highlights

- Clone-and-simulate verification for corrections and compaction.
- Archive-don't-delete memory with rollback history.
- Original-key addressability after multi-key compaction.
- Rule, full-context, append, vector, DCR, fixed-schema LLM, and open-world LLM
  systems under one evaluation harness.
- Guardrails-on/off and templated/adversarial honesty matrix.
- Transformers and OpenAI-compatible backends.
- Local JSONL persistence, ingestion pipeline, and HTTP service.
- Anonymous ACL/ARR short-paper source and automated paper build.
- Cross-platform CI, evidence checksums, and public release documentation.

## Validated results

- Core regression tests: 4/4.
- Patch verifier: 10/10.
- Canonicalization: 12/12.
- Fifty-user templated fixed-key accuracy/stale resolutions:
  - verified MemoryPatch: 1.000 / 0;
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

See `README.md`, `STATUS.md`, `REPRODUCIBILITY.md`, and `SECURITY.md` before use.
