# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

**If you are NEW to this project, read `HANDOFF.md` FIRST.** It contains the full
project state, the Codex CLI execution playbook, ready-to-paste prompts for
every remaining task (P1d STALE/DCR head-to-head, P2a router quality, P2b paper
submission), and the evaluation-integrity rules. CLAUDE.md (this file) is the
environment + architecture reference; `STATUS.md` is the evidence ledger.

## What this project is
**MemoryPatch-LM**: open-world *verified* memory control for small LLM agents. A small frozen LLM (Qwen2.5-1.5B-Instruct) drives a memory-decision layer that decides, per user message, whether to remember / update / reject / archive / ask / answer — and applies changes only through **verified patches**.

The contribution is the memory-control layer (verified patches, archive-don't-delete, `outdated_leakage` metric), which is **model-independent**. No training/LoRA is required (LoRA is optional Phase 3, only after an honest guardrails-off baseline exists). See README.md for the full goal.

## Environment
- Python: always use the conda env explicitly. Define a shorthand:
  `$PY = "C:\Users\yagya\.conda\envs\ad_research\python.exe"`
  and run from `C:\Users\yagya\OneDrive\Desktop\LLM_research\memorypatch_lm`.
- Model `Qwen/Qwen2.5-1.5B-Instruct` is **already cached locally** → pass `--local-files-only` to avoid network checks.
- Rule baselines need no GPU. LLM mode runs on the RTX 4050 (6GB). 4-bit (`--load-in-4bit`) needs `bitsandbytes`, which is **NOT installed** — do not assume it works.
- Fast validation (no LLM): compile all Python files, then run
  `& $PY -m unittest discover -s tests -v` and
  `& $PY scripts\run_verification_benchmark.py`.

## Common commands
Generate benchmark (Levels 1–5 are fixed-key; Level 6 is open-world):
`& $PY scripts\generate_benchmark.py --users 50 --levels 5 --output data\synthetic_users.jsonl`
Add `--variant adversarial` (paraphrased facts) or `--variant templated`; use `--levels 6` / `--only-level 6` for messy open-world data.

Run a system (writes to `outputs/`):
`& $PY scripts\run_benchmark.py --dataset data\synthetic_users.jsonl --system memorypatch`
Systems: `no_memory`, `full_context`, `simple_memory`, `memorypatch`, `llm_memorypatch`, `open_world_llm`.
LLM mode also needs: `--model-name Qwen/Qwen2.5-1.5B-Instruct --max-new-tokens 128 --local-files-only`. Add `--no-guardrails` to test the LLM alone.

Compare systems: `& $PY scripts\compare_results.py --output-dir outputs`

The complete command matrix (every task/demo + expected output) is in **RUN_COMMANDS.md** — consult it before inventing commands. The two big suites are `bash scripts/run_task7_matrix.sh` (8-cell open-world honesty matrix) and `bash scripts/run_task8_compare.sh` (RAG/vector comparison).

## Architecture (`src/memorypatch_lm/`)
The package *is* the codebase; `scripts/` are thin entry points.

- `schema.py` — dataclasses: `Memory` (+`MemoryStatus`: ACTIVE/ARCHIVED/PENDING), `Patch` (+`PatchStatus`), `MemoryRoute` (open-world routing: chat/memory/update/reject/clarify/tool).
- `memory.py` — `MemoryStore`: append-only list of `Memory`. Core principle is **archive-don't-delete** (`archive_key` archives the old active memory before `upsert_fact` inserts the new one). `load_jsonl`/`save_jsonl` persist; re-ingest is idempotent via cross-source merge.
- `patches.py` — **the core contribution.** `PatchManager` proposes/accepts/rejects; `PatchVerifier` simulates each patch on a *clone* of the store and checks structural invariants (safe key, not bulk-delete `*`, not placeholder, not gibberish) plus behavioral invariants (target / regression / forgetting / leakage). Compaction patches go through `verify_compaction`. **Never reintroduce hardcoded `True` checks** — that was the bug that inflated scores to 1.0.
- `agent.py` — agents selected by `--system`: `NoMemory`, `FullContext`, `SimpleMemory` (append-only, high leakage), `MemoryPatch` (rule-based verified), and the LLM-backed `llm_memorypatch` / `open_world_llm` that call `LLMAnalyzer` and route through `PatchManager`.
- `extractors.py` — regex fact/question-key extraction + `is_correction` (rule baselines only).
- `llm_backend.py` — `LLMAnalyzer`: loads cached Qwen via Transformers/accelerate (`--local-files-only`).
- `canonicalize.py` — `canonicalize_key` / `is_canonical`: normalize keys (lowercase, ≤3 segments, no stopword segments, idempotent). Task 5.
- `knowledge.py` — `KnowledgeClaim`, `SourceVerification`, `ConsolidationReport`; cross-source consolidation (weaker old claim → ARCHIVED, lone low-trust → PENDING).
- `sources.py` — per-source trust (spec > blog > rumor; password/private → rejected).
- `compaction.py` — cluster + summarize + archive old active memories, but only if the compaction passes the same behavioral verifier (reject if it would lose a correction or resurrect a stale value).
- `ingestion.py` — free ingestion pipeline: local folder OR keyless web search (DuckDuckGo lite HTML, GitHub Search API) → `LLMAnalyzer` extracts claims → cross-source verification → `MemoryStore`; writes an audit trail.

**Data flow:** user text → (LLM or regex) extraction → `PatchManager` proposes patch → `PatchVerifier` simulates on clone → accept/reject → `MemoryStore` (archive old, insert new) → answer from *active* memory only.

## Metrics & benchmarks
- Fixed-key Levels 1–5 = Phase 1 (proves the mechanism is measurable). The research frontier is **open-world / Level 6** with paraphrased or adversarial facts.
- Key metrics: `accuracy`, `route_accuracy`, `memory_write_accuracy`, `outdated_leakage` (stale value returned — the headline failure mode to drive to 0); cross-source: `claim_accept/reject_accuracy`, `active_value_accuracy`, `archived_old_count`, `rejected_private_count`, `source_agreement_score`.
- Datasets: `data/*.jsonl`. Results: `outputs/` (plus `outputs/task7/`, `outputs/task8/`).

## Evaluation-integrity rules (READ BEFORE TRUSTING ANY 1.0)
This project was burned by inflated scores. Never relax these:
- Report **guardrails-OFF (LLM alone)** separately from **guardrails-ON**. Guardrails are deterministic and optional (`--no-guardrails`) — they are NOT the model's ability.
- The **headline number is adversarial + guardrails-OFF**. A credible ~0.7 there beats a rigged 1.0.
- `--variant adversarial` paraphrases facts to dodge regexes/guardrails — that is the honest generalization test. Templated numbers are upper bounds, not achievements.
- The verifier and guardrails must stay behavioral, not hardcoded. If something reports 1.0, suspect a leak before celebrating.
See **HONEST_EVALUATION.md** for the full incident writeup and command matrix.

## Doc map (this repo has many overlapping docs — these are authoritative)
- README.md — goal + honesty caveat (start here).
- RUN_COMMANDS.md — every run command + expected outputs.
- HONEST_EVALUATION.md — evaluation integrity rules and the rigged-1.0 incident.
- PAPER.md — the writeup; keep in sync with results.
- NEXT_STEPS.md — task backlog (Tasks 1–8 status).
- PROJECT_SPEC_CORRECTED.txt — original spec; historical context only.

The other `*.md`/`*.txt` (EXPERIMENT_NOTES, TECHNICAL_STATE, PROJECT_SPEC.txt) are working notes, not source of truth.

## Conventions
- Outputs are JSON written to `outputs/`; core regressions use stdlib `unittest`.
  Compilation alone is insufficient because it cannot detect undefined runtime names.
- Scripts print JSON; no logging framework. Keep `PAPER.md` consistent with the latest `outputs/`.
