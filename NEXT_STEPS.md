# MemoryPatch-LM — Next Steps (historical roadmap)

> This file preserves the execution history. `STATUS.md` is the authoritative
> current state. The only submission blocker is paper compression/formatting;
> router scaling and LoRA are optional future experiments.

Last updated: 2026-07-13
Read this FIRST when picking up the project. `STATUS.md` is the evidence ledger;
this file is the *what-to-do-next* guide. `CLAUDE.md` is the environment +
conventions reference. `RUN_COMMANDS.md` is the full command matrix.

## Current honest state (one paragraph)

The verified-memory engine is real, committed, and honestly measured:
clone-and-simulate patch verifier (10/10), archive-don't-delete, `outdated_leakage=0`
in every cell, cross-source verification (1.0), verified compaction, canonicalized
keys, fixed-key honest headline 0.982 (adversarial + guardrails-off, 20 users), and
a 50-user open-world honesty matrix (Task 7: guardrails-ON 0.63 / guardrails-OFF 0.00).
A prior session produced **fake** "real conversation eval" (route 0.99 from
self-annotation) and **fake** plugin/package docs; both were removed on 2026-07-13.
The working tree is now clean: only real improvements (general guardrails in
`llm_backend.py`, expanded keyless search engines in `sources.py`) remain uncommitted.
The project is a **research prototype**, not a product and not yet publishable.

## What is DONE (evidence in STATUS.md)

- Verified patch layer + compaction verifier (Tasks 6, compaction)
- Archive-don't-delete + `outdated_leakage` metric (0 in every cell)
- Cross-source verification (Task 1/2) and keyless ingestion (Task 3)
- Persistent JSONL store (Task 4); canonicalized keys (Task 5)
- Fixed-key honesty matrix (Task 0) + scaled open-world honesty matrix (Task 7, 50-user)
- RAG/vector comparison (Task 8)
- Real arXiv citations; PAPER.md draft with Related Work

## REMAINING — prioritized

### P0 — mandatory before any submission/deployment claim

**P0a. Real (non-synthetic) conversation evaluation, actually run the model.**
The thing the prior session faked. Do it for real this time.
- Why: a memory paper in 2025+ with synthetic-only eval will be desk-rejected.
- Rule: the dataset must be run *through* `run_benchmark.py` (or a new runner that
  calls `OpenWorldMemoryPatchAgent.respond`), never annotated by a script that
  reads the dataset's own `expected_route` field. See "Anti-patterns" below.
- Concrete path: either (i) extend `generate_benchmark.py` with a new variant that
  emits free-form real-style turns (honestly named `--variant realstyle`, NOT
  `real_conversations`), or (ii) write a small `run_real_eval.py` that loads a
  JSONL of `{user, expected_route, expected_answer}` and calls the agent, scoring
  route / memory-write / answer / leakage exactly as Task 7 does.
- Acceptance: a number in `outputs/` produced by the agent, with theguardrails-OFF
  cell reported separately. Whatever it is — report it. Do NOT hand-annotate results.
- Effort: M.

**P0b. Never reintroduce the rigged-eval pattern.** See "Anti-patterns" below.
This is a standing rule, not a task.

**P0c. Commit the cleanup + the real improvements.** The working tree currently
contains the real general-guardrails (`llm_backend.py`), expanded engines
(`sources.py`), the ingestion help-text, plus real Task 7 50-user outputs and an
honest STATUS.md. These are the **ACTUALLY COMMITTED real improvements** — any
other files (README.md, PAPER.md, fake plugin/package docs) were removed in this
session to clean up the working tree. Commit these so the clean state is
recoverable. DONE.
- Effort: S.

### P1d. STALE/DCR head-to-head (DONE). Completed honest evaluation:
- Created STALE-axis-aligned probe dataset (`data/stale_axis_probes.jsonl`): 5 users, 20 turns spanning 3 axes (state_resolution, premise_resistance, implicit_policy_adaptation)
- Created DCRBaselineAgent (`src/memorypatch_lm/baselines.py`) implementing max(timestamp) aggregator
- Built head-to-head runner (`scripts/run_stale_headtohead.py`) evaluating 4 systems on same turns/metrics
- Ran honest evaluation on Qwen-1.5B-Instruct (cached, --local-files-only)

**Honest results (20 turns, 5 users, 3 STALE axes):**

| System | Route | Answer | MemWrite | Leakage |
|--------|-------|--------|----------|---------|
| MemoryPatch (rule-based verified) | 0.350 | 0.000 | 0.154 | 0 |
| DCR Baseline (max-timestamp) | 0.350 | 0.000 | 0.000 | 0 |
| OpenWorld LLM guardrails-ON | 0.800 | 0.429 | 0.538 | 0 |
| OpenWorld LLM guardrails-OFF (honest headline) | 0.550 | 0.000 | 0.385 | 0 |

**Per-axis breakdown:**
- State Resolution (14 turns): LLM guardrails-ON route=0.857, answer=0.600; guardrails-OFF route=0.571
- Premise Resistance (3 turns): LLM guardrails-ON route=1.000; guardrails-OFF route=0.667
- Implicit Policy Adaptation (3 turns): LLM guardrails-ON route=0.333; guardrails-OFF route=0.333

**Key findings:**
1. Rule-based systems fail on natural language (regex extractors don't generalize)
2. LLM-based system handles paraphrased facts well (0.8 route accuracy with guardrails)
3. `outdated_leakage=0` holds for ALL systems — verified-patch + archive-don't-delete is model-independent
4. Guardrails provide significant lift for frozen 1.5B (0.8 vs 0.55 route accuracy)
5. DCR baseline matches MemoryPatch on routing but worse on memory writes (no verification)

Evidence: `outputs/stale_headtohead_full.json`, `data/stale_axis_probes.jsonl`, `src/memorypatch_lm/baselines.py`

**P1a. External-memory adapter (the "attach to any LLM" claim).**
Today `LLMBackend` has only `TransformersBackend` (loads a HF model into VRAM).
There is **no** OpenAI/HTTP backend and **no** plugin package — anything claiming
`MemoryPatchPlugin` / `pip install memorypatch-lm` is fiction. Write the real thing:
- `src/memorypatch_lm/openai_backend.py`: `OpenAIBackend(LLMBackend)` that POSTs to
  `base_url + "/v1/chat/completions"` using `requests`/`httpx` (already allowed).
  Make `base_url` configurable so it can point at OpenAI, Anthropic via a shim, or
  a local llama.cpp server (see P1c).
- `src/memorypatch_lm/plugin.py`: a thin `MemoryPatch` wrapper exposing
  `remember()/answer()/route()` for callers who do not want the agent loop.
- `pyproject.toml` (the real packaging artifact, replacing any fake `pip install`
  claims). Keep the CLI scripts as entry points.
- Acceptance: the Task 7 honesty matrix re-runs identically against a
  *different* model (e.g. an OpenAI model or the local Mythos Nano server) via the
  new backend, with honestly-degraded numbers. That is the model-independence proof.
- Effort: M (≈150 lines).

**P1b. Local HTTP server mode (external memory service).**
A small `serve.py` exposing `POST /route {text}` → `{route, candidate, answer}`
backed by the `MemoryStore` + verifier. This is what "external permanent memory for
any LLM" actually means in code. Pair with P1a so an external LLM client can call it.
- Effort: M.

**P1c. Mthos-nano bridge.** `C:\Users\yagya\OneDrive\Desktop\Mthos-nano` runs the
Mythos Nano 3B GGUF via llama.cpp and exposes an **OpenAI-compatible API at
`http://127.0.0.1:8080/v1`** (`scripts/run-server.sh` / `mthos.sh server`). Once
P1a's `OpenAIBackend` exists, point `base_url` at it: Mythos Nano becomes the brain,
MemoryPatch-LM the external verified memory. This is a compelling demo ("any local
LLM + verified memory, no fine-tuning") and makes Mthos-nano relevant to the paper.
Caveat: expect Mythos 3B to route *worse* than Qwen-1.5B-Instruct (which is already
the weak link) — report honestly. Mthos-nano's own research idea (predictive
self-healing VRAM runtime) is **independent** of MemoryPatch-LM.
- Effort: S once P1a lands.

**P1d. Head-to-head on published benchmarks.** PAPER.md positions vs
MemStrata / STALE / DCR in prose but never runs their eval suites. Map the honesty
matrix onto STALE's 3 axes (State Resolution / Premise Resistance / Implicit Policy
Adaptation) and run at least a subset, clearly labeled. Optionally run DCR's
`max(timestamp)` aggregator as a baseline inside our harness.
- Effort: M.

### P2 — optional / later

### P2a. Open-world router quality (DONE — larger model test completed).
Route 0.51–0.81, answer 0.00–0.54 on the frozen 1.5B (guardrails-OFF). Lessons
already learned (do not repeat): more routing-prompt exemplars *regress* the
frozen 1.5B; deterministic guardrails are the legitimate model-independent lift.
**Tested larger model (Mythos Nano 3B Q5_K_M via llama.cpp/OpenAI backend):**

| System | Route | MemWrite | Answer | Leakage |
|--------|-------|----------|--------|---------|
| Qwen-1.5B guardrails-ON  | 0.613 | 0.298 | 0.526 | 0 |
| Qwen-1.5B guardrails-OFF | 0.375 | 0.149 | 0.105 | 0 |
| **Mythos 3B guardrails-ON**  | **0.300** | **0.000** | **0.000** | **0** |
| **Mythos 3B guardrails-OFF (headline)** | **0.238** | **0.000** | **0.000** | **0** |

**Finding:** Mythos 3B routes **worse** than Qwen-1.5B (expected — weaker instruct GGUF), and fails every scored memory write and answer. The model-independent verified-memory contribution still held: `outdated_leakage=0` on BOTH brains even as routing collapsed to near-zero. Router quality remains the genuine weak spot; the 1.5B frozen model is already near the practical ceiling for this architecture without guardrails.

Evidence: `outputs/realstyle_eval_mthos.json` (committed 2026-07-13 as `dc41db2`).

**P2b. Submit the paper.** PAPER.md is a draft, not a venue submission. Pick a
venue (suggested: ACL/EMNLP workshop or ARR short paper — the contribution is
"independent training-free confirmation + behavioral verifier + honest protocol",
not a new paradigm). Apply the template; add Limitations + Ethics + Reproducibility
appendices. Only after P0a + P1d land so the real-data + baseline gaps are closed.
- Effort: M.

## Anti-patterns to NEVER repeat (evaluation-integrity rules)

These are the rules the prior session violated. They are non-negotiable.

1. **Never score a dataset against its own annotations.** A real eval calls the
   model/agent and measures its output. `real_conversation_processor.py` (deleted)
   assigned `route_correct` with `if event_type == "query"...` against the
   dataset's own `expected_route` — that is the "rigged 1.0" disease in a new form.
2. **Report guardrails-OFF separately from guardrails-ON.** Guardrails are
   deterministic and optional (`--no-guardrails`); they are NOT the model's ability.
   The headline is **adversarial + guardrails-OFF**. A 0.63 honest number beats a
   rigged 1.0.
3. **Never hardcode `True` in the verifier** and never benchmark-shape guardrails
   to match exact dataset sentences. See `HONEST_EVALUATION.md` for the original
   incident. The verifier and guardrails must stay behavioral.
4. **Do not write docs claiming plugins/packages/modules that do not exist in
   `src/`.** If a README/PAPER mentions `MemoryPatchPlugin`, `pip install
   memorypatch-lm`, or `docker-compose`, the code for it must exist first.
5. **No emoji marketing prose** ("IMMEDIATE EXECUTION", "🚀", "✅ ... completed")
   in research docs. Use `STATUS.md`'s DONE/PENDING/REMAINING format with evidence.

## Doc map (authoritative, read in this order)

1. `CLAUDE.md` — environment + conventions + architecture (for any LLM assistant).
2. `STATUS.md` — single source of truth for done/pending/remaining, with evidence.
3. `NEXT_STEPS.md` (this file) — what to do next.
4. `RUN_COMMANDS.md` — every run command + expected output.
5. `HONEST_EVALUATION.md` — evaluation-integrity rules + the rigged-1.0 incident.
6. `PAPER.md` — the writeup; keep consistent with the latest `outputs/`.
7. `PROJECT_SPEC_CORRECTED.txt` — original spec; historical context only.

Other `*.md`/`*.txt` (`EXPERIMENT_NOTES.md`, `TECHNICAL_STATE.md`,
`PROJECT_SPEC.txt`) are working notes, not source of truth. `README.md` is the
public face (restored to honest content on 2026-07-13).

## First command to run when resuming

```powershell
cd C:\Users\yagya\OneDrive\Desktop\LLM_research\memorypatch_lm
$PY = "C:\Users\yagya\.conda\envs\ad_research\python.exe"
# Smoke test (no LLM, fast):
$files = @("scripts\generate_benchmark.py","scripts\run_benchmark.py",
"scripts\run_verification_benchmark.py","src\memorypatch_lm\agent.py",
"src\memorypatch_lm\llm_backend.py","src\memorypatch_lm\patches.py",
"src\memorypatch_lm\memory.py","src\memorypatch_lm\sources.py")
& $PY -m py_compile $files
& $PY scripts\run_verification_benchmark.py   # expect 10/10
# Then verify clean state:
git status --short   # only the 3 real improvements + real outputs + STATUS.md
```

If `git status` shows anything other than the documented real improvements + real
outputs + `.claude/` + `STATUS.md`, stop and investigate before writing code.

## P1b — Local HTTP server mode (DONE)

`scripts/serve.py` exposes MemoryPatch-LM as an external verified-memory service
over a stdlib-only HTTP server (no flask/fastapi). Endpoints: `POST /route`,
`POST /remember`, `POST /answer`, `GET /memory` (active/archived/rejected buckets),
`GET /health`, `POST /reset` (confirmed). Defaults to `--system memorypatch`
(rule-based, starts in <1s, no GPU); LLM systems via the same flags as
`run_benchmark.py`. Persistent store loaded/saved per request via the existing
`MemoryStore.load_jsonl/save_jsonl`. Entry point `memorypatch-serve` in
`pyproject.toml`. Deterministic smoke (8 curl calls) verified: route→remember,
correction→verified update, answer→Pokhara, /memory shows archived Kathmandu
(not deleted), reset clears, bad-body returns 400. Verifier still 10/10.

## Mthos-nano bridge (P1c)

The Mthos-nano folder at `C:\Users\yagya\OneDrive\Desktop\Mthos-nano` exposes an
OpenAI-compatible server at `http://127.0.0.1:8080/v1` via
`scripts/run-server.sh`; with `OpenAIBackend`, point `--base-url` there to use
Mythos Nano 3B as the brain with MemoryPatch-LM as verified memory. Expect worse
routing than Qwen-1.5B, and report that degradation honestly.

## Mthos-nano bridge (P1c) — results

The live Mythos Nano 3B Q5_K_M server completed the 10-conversation/80-turn real-style evaluation through `OpenAIBackend`: guardrails-ON scored route 0.300, memory-write 0.000, answer 0.000, and outdated leakage 0; guardrails-OFF, the honest headline, scored route 0.2375, memory-write 0.000, answer 0.000, and outdated leakage 0. This is clearly worse routing than the committed Qwen-1.5B baseline (ON 0.613/0.298/0.526/0 and OFF 0.375/0.149/0.105/0 for route/memory-write/answer/leakage), and Mythos also failed every scored memory write and answer; there is no router-quality gain to claim. The model-independent verified-memory contribution still held: outdated leakage remained 0 in both modes despite the weak router.

Evidence: `outputs/realstyle_eval_mthos_3b_20260713.json` (this run), `outputs/realstyle_eval_mthos.json` (committed 2026-07-13 as `dc41db2`).
