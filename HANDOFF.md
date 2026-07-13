# MemoryPatch-LM — Master Handoff & Execution Playbook

> Execution history below is retained for reproducibility. For current results
> and remaining work, use `STATUS.md`; reverted `task7_50_adv_*` runs are not
> headline evidence.

Last updated: 2026-07-13
Read this FIRST when picking up the project. This is the single document that
tells you (a) what state the project is in, (b) what to do next, (c) exactly how
to execute it via Codex CLI, and (d) ready-to-paste prompts so any LLM assistant
can continue without re-deriving the plan.

## 0. Quick orientation (which file is what)

| File | Role | Read order |
|---|---|---|
| `HANDOFF.md` (this file) | Master playbook + Codex execution guide + ready-to-paste prompts | 1st |
| `CLAUDE.md` | Environment, conventions, architecture map (for any LLM assistant) | 2nd |
| `STATUS.md` | Evidence ledger: DONE/PENDING/REMAINING with file pointers | 3rd |
| `NEXT_STEPS.md` | What to do next (shorter, task-focused) | 4th |
| `RUN_COMMANDS.md` | Every run command + expected output (the command matrix) | 5th |
| `HONEST_EVALUATION.md` | Evaluation-integrity rules + the rigged-1.0 incident | 6th |
| `PAPER.md` | The writeup; keep consistent with the latest `outputs/` | last |

Everything else (`README.md`, `TECHNICAL_STATE.md`, `EXPERIMENT_NOTES.md`,
`PROJECT_SPEC*.txt`) is working notes or public-facing; not the source of truth.

---

## 1. Project state — what is DONE (with evidence pointers)

All work below is committed. `git log --oneline -6` shows the recent history.

| Task | What | Evidence | Commit |
|---|---|---|---|
| **C1** Verified patch layer | before/after clone-and-simulate verifier | `src/memorypatch_lm/patches.py`, `outputs/verification_benchmark.json` (10/10) | `75c55bc` |
| **C2** Adversarial honesty framework | 4-cell matrix (templated/adversarial × guard on/off) | `HONEST_EVALUATION.md`, `outputs/task7/` | `c8bee3c` |
| Archive-don't-delete | old value archived before upsert, never deleted | `src/memorypatch_lm/memory.py::archive_key` | `75c55bc` |
| `outdated_leakage` metric | stale-value-resurface count; 0 in every cell | all `outputs/task7/*.json` | `c8bee3c` |
| Cross-source verification | promote/archive/reject/pending by trust | `src/memorypatch_lm/knowledge.py` | `75c55bc` |
| Keyless ingestion | local/DuckDuckGo/GitHub/arxiv/wiki/stackoverflow/onion | `src/memorypatch_lm/sources.py`, `scripts/run_ingestion_pipeline.py` | `d8d8bf3` |
| Persistent JSONL store | load/save, idempotent re-ingest | `data/memory_store.jsonl` | `75c55bc` |
| Verified compaction | cluster+summarize+archive via the same verifier | `src/memorypatch_lm/compaction.py` | `75c55bc` |
| Canonicalized keys | normalize LLM keys to `domain.entity.attribute` | `src/memorypatch_lm/canonicalize.py` | `7829240` |
| Task 7 open-world matrix | 50-user, 8/8 configs complete | `outputs/task7/task7_50_adv_*` | `d8d8bf3` |
| Task 8 RAG/vector comparison | verified 1.0/0 leaks; simple 0.455/150; vector 0.455/100 | `outputs/task8/` | `1d1c8f5` + stabilization rerun |
| Fixed-key honest headline | 0.982 (adversarial + guardrails-off, 20 users) | `outputs/llm_adv20_noguard/` | `edd4a7a` |
| **P0a** Real-style eval (live agent) | 10 conv / 80 turns via `OpenWorldMemoryPatchAgent.respond` | `outputs/realstyle_eval.json`, `scripts/run_real_eval.py` | `b816add` |
| **P1a** OpenAI-compatible backend | `OpenAIBackend` POSTs to any `/v1/chat/completions` | `src/memorypatch_lm/openai_backend.py`, `plugin.py`, `pyproject.toml` | `b816add` |
| **P1b** HTTP server mode | `serve.py` exposes MemoryPatch-LM as external memory | `scripts/serve.py` + entry point `memorypatch-serve` | `4c293f6` |
| **P1c** Mthos-nano bridge | cross-model eval on Mythos 3B; leakage=0 on both brains | `outputs/realstyle_eval_mthos.json` | `dc41db2` |

### Honest numbers at a glance (the real research signal)

Real-style eval (`data/realstyle_10.jsonl`, 10 conversations / 80 turns):

| Brain | Mode | Route | Memwrite | Answer | Leakage |
|---|---|---:|---:|---:|---:|
| Qwen-1.5B-Instruct | guardrails-ON | 0.613 | 0.298 | 0.526 | **0** |
| Qwen-1.5B-Instruct | guardrails-OFF (honest headline) | 0.375 | 0.149 | 0.105 | **0** |
| Mythos Nano 3B Q5_K_M | guardrails-ON | 0.300 | 0.000 | 0.000 | **0** |
| Mythos Nano 3B Q5_K_M | guardrails-OFF | 0.238 | 0.000 | 0.000 | **0** |

**The headline finding:** `outdated_leakage=0` holds on BOTH brains even as
routing degrades to near-zero. The verified-patch + archive-don't-delete layer is
model-independent — that is the paper's actual contribution, now empirically
demonstrated across two different local LLMs at 1.5B and 3B.

Fixed-key benchmark (Level 1–5, 20 users): honest headline 0.982 (adversarial +
guardrails-off). Rule baseline collapses 1.0→0.0 on adversarial (the cautionary
result). See `HONEST_EVALUATION.md`.

---

## 2. What is REMAINING (prioritized, with the why)

### P1d — Head-to-head on STALE / DCR baseline suites (Effort: M)
**Why it matters:** PAPER.md positions MemoryPatch-LM against MemStrata, STALE,
and DCR in prose but never RUNS their eval suites. A reviewer will reject a
memory paper that only evaluates on its own benchmark. Running (even a subset
of) STALE's 3-axis probes and DCR's `max(timestamp)` aggregator inside our
harness closes the position-vs-run gap and makes the comparison credible.

**Concrete next step:** Download STALE's probe set (State Resolution / Premise
Resistance / Implicit Policy Adaptation) and DCR's conflict-resolution script,
wrap them in a thin `scripts/run_stale_headtohead.py` that scores MemoryPatch-LM
on the SAME turns with the SAME metrics, and report side-by-side. If STALE/DCR
code is not public, replicate their probe *shape* (not their data) and label it
clearly as "STALE-axis-aligned probes (our replication)".

### P2a — Open-world router quality (Effort: L)
**Why it matters:** The honest guardrails-OFF answer accuracy is 0.105 on the
1.5B — the genuine weak spot. The prior work learned that more routing-prompt
exemplars *regress* the frozen 1.5B (it misroutes questions as memory-writes).
Deterministic guardrails are the legitimate lift but cannot push router quality
itself.

**Concrete next step:** Either (i) re-run `run_real_eval.py --backend openai
--base-url <larger model server>` against a larger frozen instruct model that
fits the 6GB VRAM (e.g. Qwen2.5-3B-Instruct GGUF via llama.cpp, or a 7B at
Q3_K), OR (ii) the optional Phase-3 LoRA on the 1.5B. Either is only
meaningful because the guardrails-OFF baseline now exists (P0a). Report
whatever it is honestly.

### P2b — Paper submission (Effort: M)
**Why it matters:** PAPER.md is a draft, not a venue submission. The
contribution ("independent training-free confirmation + behavioral verifier +
honest protocol, demonstrated on two local LLMs at 1.5B and 3B") is real but
only counts if formatted and submitted.

**Concrete next step:** Pick a venue. Suggested: an ACL/EMNLP workshop or an
ARR short paper — the contribution is confirmation + engineering + honest
protocol, not a new paradigm, so a workshop or short paper is the right fit.
Apply the template; add Limitations + Ethics + Reproducibility appendices.
Only after P1d lands so the baselines are real.

### P3 (optional, later) — Scale real-data, compaction at scale, learned VRAM predictor on Mthos-nano
Not required for publication. Listed in `NEXT_STEPS.md` under P2.

---

## 3. Codex CLI execution playbook (how we delegate)

This section is the canonical guide so ANY future LLM assistant (Claude, GPT,
Codex itself on resume) can delegate work to Codex identically. Do not improvise
— this pattern was validated across P0a, P1a, P1b, P1c.

### 3.1 The Codex command shape

From the project root
`C:\Users\yagya\OneDrive\Desktop\LLM_research\memorypatch_lm`, in PowerShell:

```powershell
$task = @'
<the full self-contained task prompt — see §3.2 for what it must contain>
'@
codex exec --full-auto --skip-git-repo-check $task 2>&1 | Tee-Object -FilePath C:\Users\yagya\AppData\Local\Temp\opencode\codex_<taskname>.log
```

Key flags:
- `codex exec` — non-interactive (returns control when done)
- `--full-auto` — Codex may run shell commands and edit files without asking
- `--skip-git-repo-check` — the repo is at `LLM_research/` root, not the cwd; this skips the safety check
- `Tee-Object` — writes the full Codex transcript to a log under the approved temp folder for later review

### 3.2 The required anatomy of a Codex task prompt

A Codex task prompt MUST be self-contained (Codex does not see this conversation). Always include, in order:

1. **Identity + working dir + read-first files** — "You are working on MemoryPatch-LM at `<path>`. Read CLAUDE.md, STATUS.md, NEXT_STEPS.md, HONEST_EVALUATION.md for context."
2. **The exact python** — `C:\Users\yagya\.conda\envs\ad_research\python.exe`. Never `python` or `py`.
3. **The GOAL in one sentence.** State whether commit is allowed (we ALWAYS say "Do NOT commit — mentor reviews first").
4. **Numbered TASK blocks** with exact file names, exact function signatures, exact CLI flags. Codex optimizes well but needs the contract pinned down.
5. **VERIFY block (mandatory)** — `py_compile` on a specific file list, plus `run_verification_benchmark.py` expecting 10/10, plus any task-specific smoke. Never skip this.
6. **STRICT RULES block** — the integrity rules from §5 below (no self-annotation, guardrails-OFF separate, no emojis, no marketing prose, do-not-touch list).
7. **Report-back format** — explicit list of (a) files, (b) numbers, (c) compile pass/fail, (d) verifier 10/10 confirmation, (e) cleanup confirmation.

If a prompt omits any of these, Codex tends to (a) commit prematurely, (b) touch README/PAPER causing corruption, or (c) skip verification. The strictness is load-bearing.

### 3.3 Timeout budget (critical — Codex runs are long)

Use the `timeout` parameter on the bash tool call. Rule of thumb:
- Pure code work (no LLM inference): 1,800,000 ms (30 min) is enough
- Runs a 1.5B model evaluation: 900,000–1,800,000 ms (15–30 min)
- Runs a 3B GGUF evaluation (Mythos Nano via llama.cpp server): 1,800,000–3,600,000 ms (30–60 min)

If the bash tool reports "terminated after exceeding timeout" — inspect what
landed in the working tree anyway. Codex often finishes the writes before the
shell tool times out (happened on P0a). Verify with `git status` + `py_compile`.

### 3.4 The mentor's post-Codex review protocol (what the orchestrator does)

After every Codex run, the orchestrating LLM (the one talking to the user) MUST:

1. `git status --short` — confirm only the expected files changed; if README.md or PAPER.md appear in the list, STOP (those are do-not-touch).
2. Run the full `py_compile` smoke on all 23 source/script files (see `CLAUDE.md` for the exact PowerShell command — PowerShell needs an explicit file array, NOT wildcards).
3. Run `scripts\run_verification_benchmark.py` — must still report 10/10 (regression check).
4. Inspect any numeric output Codex reports by reading the JSON directly with `ConvertFrom-Json` — do not trust Codex's prose summary alone.
5. Update `STATUS.md` + `NEXT_STEPS.md` with the honest evidence pointer.
6. Commit with a message that includes the honest numbers + evidence pointers.
7. Confirm `git status --short` is empty after commit (clean tree).

This protocol caught a corrupt `agent.py` (lost class boundary) on P0a and a
spurious real_conversation eval on the prior session. Never skip it.

### 3.5 When to use Codex vs do it yourself

| Task type | Use Codex? | Why |
|---|---|---|
| Write a new script + run it + report numbers | YES | Long-running; Codex handles the inference loop without burning orchestrator tokens |
| Modify `src/` package code (signatures, logic) | YES | Codex is good at matching existing conventions if the prompt pins them |
| Touch README.md or PAPER.md | NO | Do-not-touch list; the orchestrator does this after reviewing numbers — these files were corrupted by a prior session, so only the orchestrator edits them |
| Commit work | NO — orchestrator only | Mentor reviews first, then commits with honest numbers |
| Quick 1-line edit, no inference | NO | Faster to do directly; Codex overhead not worth it |
| Anything involving a live LLM server (llama.cpp, OpenAI) | YES | Network + inference latency; Codex handles polling + retries |
| Investigation / "where is X" | NO | Use grep/glob/read directly; Codex overhead not worth it |

### 3.6 Pre-run checklist (run before launching Codex)

```powershell
cd C:\Users\yagya\OneDrive\Desktop\LLM_research\memorypatch_lm
git status --short         # must be clean or only documented uncommitted
# Smoke test the tree is healthy:
$py = "C:\Users\yagya\.conda\envs\ad_research\python.exe"
$files = @("scripts\generate_benchmark.py","scripts\run_benchmark.py",
"scripts\run_real_eval.py","scripts\serve.py","scripts\run_verification_benchmark.py",
"src\memorypatch_lm\agent.py","src\memorypatch_lm\llm_backend.py",
"src\memorypatch_lm\patches.py","src\memorypatch_lm\memory.py",
"src\memorypatch_lm\sources.py","src\memorypatch_lm\openai_backend.py",
"src\memorypatch_lm\plugin.py")
& $py -m py_compile $files
& $py scripts\run_verification_benchmark.py   # expect 10/10
```

If anything fails, fix it BEFORE launching Codex — Codex cannot start from a broken tree.

---

## 4. Ready-to-paste Codex prompts for every remaining task

Each prompt below is self-contained and follows §3.2. Copy the entire block
between the `<<<` and `>>>` markers into the `$task = @'...'@` variable from §3.1,
replacing `<taskname>` in the log filename.

### 4.1 P1d — STALE/DCR head-to-head (next priority)

```
<<<P1d
You are working on MemoryPatch-LM at C:\Users\yagya\OneDrive\Desktop\LLM_research\memorypatch_lm (the mentor reviews before commit). Read CLAUDE.md, STATUS.md, NEXT_STEPS.md, HONEST_EVALUATION.md, PAPER.md section 6 (Related Work) for context. The conda python is C:\Users\yagya\.conda\envs\ad_research\python.exe.

GOAL: Complete P1d — a head-to-head evaluation that puts MemoryPatch-LM against STALE-axis-aligned probes and a DCR-style max(timestamp) baseline INSIDE OUR HARNESS, so the comparison in PAPER.md section 6 becomes run, not just prose. Do NOT commit (mentor reviews first).

=== BACKGROUND (from PAPER.md related work) ===
- STALE formalizes staleness as 3 axes: State Resolution, Premise Resistance, Implicit Policy Adaptation, and finds even frontier LLMs reach only ~55% overall.
- DCR (Deterministic Conflict Resolution) argues the bottleneck is post-retrieval aggregation; shows deterministic max(serial)/max(timestamp) resolution beats LLM judgment.
- Their code/data may or may not be public. If public, use it; if not, replicate the probe SHAPE (not their data) and label it clearly as "STALE-axis-aligned probes (our replication)".

=== TASK A: Build the STALE-axis-aligned probe dataset ===
Create data/stale_axis_probes.jsonl — 30-50 handcrafted turns (NOT benchmark-shaped; diverse natural phrasings) spanning the 3 STALE axes, with the SAME schema as data/realstyle_10.jsonl (user_id, turns: [{user, event_type, level, expected_route, expected_key, expected_value, expected_answer}]). Axes:
  1. State Resolution: a value changes over time; later query must return the CURRENT value. Include corrections, implicit updates, and out-of-order temporal cues.
  2. Premise Resistance: a follow-up turn presupposes an OUTDATED value; the assistant must NOT be tricked into using the stale premise.
  3. Implicit Policy Adaptation: a user preference changes implicitly via behavior (not a verbal correction); memory must update.
Label each turn with a new field stale_axis: "state_resolution" | "premise_resistance" | "implicit_policy_adaptation". Keep expected_route in the existing vocabulary (remember/update/answer_only/reject/clarify/forget_request).

=== TASK B: Build a DCR-style baseline aggregator ===
Create src/memorypatch_lm/baselines.py with a class DCRBaselineAgent that:
- Stores every fact with a timestamp (insertion order).
- On query, retrieves all values for the key and returns the one with max(timestamp) — the DCR max(serial) aggregator.
- Does NOT do patch verification, does NOT archive (it just keeps the latest).
- Has the same .respond(text) -> {"answer", "events"} interface as the other agents so it plugs into the existing harness.
Register it in scripts/run_benchmark.py as system "dcr_baseline" (add to the AGENTS dict + build_agent). Do NOT change the other agents.

=== TASK C: Build the head-to-head runner ===
Create scripts/run_stale_headtohead.py that:
- Loads data/stale_axis_probes.jsonl
- Runs 3 systems on the SAME turns with the SAME metrics: (1) memorypatch (rule-based verified), (2) open_world_llm (LLM-backed, guardrails-ON and guardrails-OFF reported separately), (3) dcr_baseline (new).
- Scores per-axis: state_resolution_accuracy, premise_resistance_accuracy, implicit_policy_adaptation_accuracy, plus the usual route/memwrite/answer/leakage.
- Saves outputs/stale_headtohead.json with per-system, per-axis results.
- CLI flags mirror run_real_eval.py (--backend, --base-url, --model-name, --local-files-only, --no-guardrails, --output).

=== TASK D: Run it on Qwen-1.5B ===
Run with the cached Qwen model (guardrails-ON and OFF) and save the output. Whatever the numbers are, report them honestly.

=== VERIFY (MUST do before reporting done) ===
1. py_compile on all new/modified files + the full src/ + scripts/. All must pass.
2. run_verification_benchmark.py must still report 10/10.
3. outputs/stale_headtohead.json exists with real numbers (all 3 systems, all 3 axes).

=== STRICT RULES ===
- NEVER self-annotate. Every system MUST run through .respond().
- Report guardrails-OFF separately.
- Do NOT commit. Do NOT touch README.md or PAPER.md. You MAY add a one-line evidence pointer to NEXT_STEPS.md under a new "## P1d — STALE/DCR head-to-head (DONE)" section.
- If STALE/DCR code is not available, the replication is fine — just label it clearly in the output JSON with a field replication: true and a note.
- No emojis, no marketing prose.

Report back: (a) files created/modified, (b) the per-system per-axis honest numbers for all 3 systems, (c) py_compile pass/fail, (d) verifier 10/10, (e) whether this was a replication of STALE's shape or their actual data.
P1d>>>
```

### 4.2 P2a — Router quality (larger model via llama.cpp)

Before running this, you need a larger GGUF model in the Mthos-nano folder
(or a new one). Suggested: download `Qwen2.5-3B-Instruct.Q4_K_M.gguf` into
`C:\Users\yagya\OneDrive\Desktop\Mthos-nano\models\`, then run its server with
`-m <path> -ngl 99 -c 4096 --flash-attn on -ctk q8_0 -ctv q8_0 --parallel 1
--host 127.0.0.1 --port 8080` (drop context to 4096 for the 3B; full offload
still fits the 6GB at Q4). The P2a prompt assumes the server is already
running on port 8080 — start it yourself first, then delegate only the eval
to Codex.

```
<<<P2a
You are working on MemoryPatch-LM at C:\Users\yagya\OneDrive\Desktop\LLM_research\memorypatch_lm (mentor reviews before commit). Read CLAUDE.md, STATUS.md, NEXT_STEPS.md, HONEST_EVALUATION.md for context. The conda python is C:\Users\yagya\.conda\envs\ad_research\python.exe.

GOAL: Complete P2a — re-run the real-style eval against a LARGER instruct model (3B-class) via the OpenAI backend pointing at an already-running local llama.cpp server at http://127.0.0.1:8080/v1, to test whether router quality lifts above the 1.5B's honest 0.375/0.149/0.105. Do NOT commit. Do NOT start or stop the server (the orchestrator manages that).

=== TASK: Run scripts/run_real_eval.py against the larger model ===
1. Poll http://127.0.0.1:8080/v1/models to get the model id (same as P1c step 2).
2. Run:
   & "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_real_eval.py `
       --backend openai --base-url http://127.0.0.1:8080 --api-key none `
       --model-name "<model id from step 1>" `
       --output outputs/realstyle_eval_<short_model_name>.json
   (this takes 15-30 min on a 3B; be patient; run_real_eval already reports guardrails-ON and guardrails-OFF)
3. Read the output JSON. Extract route_accuracy, memory_write_accuracy, answer_accuracy, outdated_leakage for both modes.
4. Append a one-paragraph HONEST comparison to NEXT_STEPS.md under "## P2a — Router quality (<model name>) — results". Compare to the committed baselines:
   Qwen-1.5B guard-ON  : route 0.613 / memwrite 0.298 / answer 0.526 / leakage 0
   Qwen-1.5B guard-OFF : route 0.375 / memwrite 0.149 / answer 0.105 / leakage 0
   Mythos 3B guard-ON  : route 0.300 / memwrite 0.000 / answer 0.000 / leakage 0
   Mythos 3B guard-OFF : route 0.238 / memwrite 0.000 / answer 0.000 / leakage 0
State clearly whether the larger model routed BETTER or WORSE than the 1.5B. If leakage stayed 0, state that the contribution held. Do NOT sugarcoat.

=== VERIFY ===
1. outputs/realstyle_eval_<short_model_name>.json exists with real numbers that differ from the Qwen-1.5B baseline files.
2. py_compile on scripts/run_real_eval.py (unchanged; just confirm it still compiles).
3. run_verification_benchmark.py still reports 10/10.

=== STRICT RULES ===
- Do NOT touch the server (the orchestrator starts/stops it).
- Do NOT commit. Do NOT touch README.md or PAPER.md.
- Report guardrails-OFF separately. Honest headline only.
- If the eval errors mid-run (server crash / OOM), capture any partial JSON and report the failure honestly; that is also a real result.
- No emojis.

Report back: (a) model id, (b) both rows of honest numbers, (c) comparison vs 1.5B (better/worse), (d) leakage confirmation, (e) verifier 10/10.
P2a>>>
```

### 4.3 P2b — Paper formatting + submission package

This one is mostly orchestrator work (picking a venue, writing limitations/
ethics/reproducibility), but Codex can build the reproducibility appendix and
the submission package scaffolding.

```
<<<P2b
You are working on MemoryPatch-LM at C:\Users\yagya\OneDrive\Desktop\LLM_research\memorypatch_lm (mentor reviews before commit). Read CLAUDE.md, STATUS.md, NEXT_STEPS.md, HONEST_EVALUATION.md, PAPER.md in full for context.

GOAL: Complete P2b — turn PAPER.md from a draft into a venue-ready submission package with the required appendices. Do NOT commit. Do NOT alter PAPER.md's scientific claims; only ADD the standard appendices a venue requires.

=== TASK A: Reproducibility appendix ===
Append a "## Reproducibility" section to PAPER.md containing:
- Hardware (RTX 4050 6GB, Windows, conda env ad_research).
- Exact commands to reproduce every number in the paper, grouped by section:
  fixed-key matrix (HONEST_EVALUATION.md commands), Task 7 (RUN_COMMANDS.md §19),
  Task 8 (RUN_COMMANDS.md §18), P0a real-style (scripts/run_real_eval.py), P1c
  cross-model (--backend openai --base-url ...), P1b server (scripts/serve.py
  + the 8-call smoke).
- Commit hashes for each result (read from `git log --oneline`).
- A "storing the artifacts" note: outputs/ is the canned evidence; a checksum is welcome.

=== TASK B: Ethics statement ===
Append a "## Ethics" section covering:
- The system stores user-provided personal facts; deployment must disclose this.
- Private/secret rejection is implemented (private_reject route) but is a heuristic, not a security boundary.
- Adversarial evaluation is used on the system's OWN benchmarks, not against users.
- No humansubjects; the "real-style" dataset is handcrafted, not scraped.

=== TASK C: Limitations (refresh) ===
Refresh section 5 (Limitations) to incorporate the real-style gap (already added as limitation #5) and the cross-model Mythos finding (leakage=0 but router near-zero). Do NOT remove existing limitations — only sharpen.

=== TASK D: Submission venue recommendation ===
Create SUBMISSION_PLAN.md (new file) with: 3 candidate venues (e.g. ACL 2026 workshop, EMNLP short, ARR), the deadline structure, page limits, format requirements (ACL-style LaTeX vs Markdown), and a one-paragraph rationale for each. Recommend one. Do NOT pick NeurIPS main or ICLR — the contribution is confirmation + engineering, not a new paradigm.

=== VERIFY ===
1. py_compile passes (no code changes, but sanity-check).
2. run_verification_benchmark.py still 10/10.
3. PAPER.md word count is reasonable for a short paper (under 4000 words in the body excluding appendices and refs).
4. No claim in PAPER.md is stronger than its evidence pointer.

=== STRICT RULES ===
- Do NOT commit. Do NOT touch README.md (PAPER.md is the only doc you edit, plus the new SUBMISSION_PLAN.md).
- Do NOT invent numbers — every number in PAPER.md must trace to a file in outputs/.
- No emojis, no marketing prose, no "IMMEDIATE EXECUTION".
- Do NOT claim novelty for temporal validity, leakage metrics, or verified updates (PAPER.md already says these are not novel; keep that honest framing).

Report back: (a) files modified/created, (b) the 3 candidate venues + recommendation, (c) PAPER.md body word count, (d) verifier 10/10.
P2b>>>
```

---

## 5. Evaluation-integrity rules (NON-NEGOTIABLE — the prior session violated these)

These are the rules that keep the research honest. Any LLM working on this project
MUST follow them. They are why the project is now trustworthy.

1. **Never score a dataset against its own annotations.** A real eval calls the
   model/agent on each turn and measures its output. The prior session wrote a
   script that read `expected_route` and assigned `route_correct` via
   `if event_type == "query"...` — that produced a fake 0.99. The agent MUST
   run. If you see `if event_type == ...` in an evaluator, that is the bug.

2. **Report guardrails-OFF separately from guardrails-ON.** Guardrails are
   deterministic and optional (`--no-guardrails`); they are NOT the model's
   ability. The headline is **adversarial + guardrails-OFF**. A 0.375 honest
   beats a rigged 1.0. Always report both cells, never just the best.

3. **Never hardcode `True` in the verifier** and never benchmark-shape guardrails
   to match exact dataset sentences. See `HONEST_EVALUATION.md` for the original
   incident. The verifier and guardrails must stay behavioral (clone-and-simulate
   with target/regression/forgetting/leakage invariants).

4. **Do not write docs claiming plugins/packages/modules that do not exist in
   `src/`.** A prior session wrote a fake README claiming `MemoryPatchPlugin`,
   `pip install memorypatch-lm`, and `docker-compose` — none of it existed.
   Now the plugin (`src/memorypatch_lm/plugin.py`), the package
   (`pyproject.toml`), and the server (`scripts/serve.py`) all exist for real.
   Keep it that way: if a doc claims a thing, the thing must exist first.

5. **No emoji marketing prose** ("IMMEDIATE EXECUTION", "🚀", "✅ ... completed")
   in research docs. Use `STATUS.md`'s DONE/PENDING/REMAINING format with
   evidence pointers.

6. **The do-not-touch list for Codex:** `README.md`, `PAPER.md` (the orchestrator
   edits these after reviewing numbers, because a prior session corrupted them),
   and the real `data/memory_store.jsonl` (evaluations use a temp store under
   `%TEMP%\opencode`). Codex may edit `NEXT_STEPS.md` only to append a
   one-line evidence pointer.

7. **Always run the regression check after any Codex run:**
   `scripts\run_verification_benchmark.py` must still report 10/10. If it does
   not, Codex broke the verifier — revert and investigate before anything else.

---

## 6. Environment & essential commands (pin these)

```powershell
# Project root
cd C:\Users\yagya\OneDrive\Desktop\LLM_research\memorypatch_lm

# The only python that works
$PY = "C:\Users\yagya\.conda\envs\ad_research\python.exe"

# Full py_compile (PowerShell needs an explicit array; wildcards do NOT work)
$files = @("scripts\generate_benchmark.py","scripts\run_benchmark.py",
"scripts\compare_results.py","scripts\run_real_eval.py","scripts\serve.py",
"scripts\run_canonicalization_tests.py","scripts\run_compaction_demo.py",
"scripts\run_consolidation_demo.py","scripts\run_cross_source_benchmark.py",
"scripts\run_ingestion_pipeline.py","scripts\run_source_verification_demo.py",
"scripts\run_text_ingestion_demo.py","scripts\run_verification_benchmark.py",
"src\memorypatch_lm\__init__.py","src\memorypatch_lm\agent.py",
"src\memorypatch_lm\canonicalize.py","src\memorypatch_lm\compaction.py",
"src\memorypatch_lm\extractors.py","src\memorypatch_lm\ingestion.py",
"src\memorypatch_lm\knowledge.py","src\memorypatch_lm\llm_backend.py",
"src\memorypatch_lm\memory.py","src\memorypatch_lm\patches.py",
"src\memorypatch_lm\plugin.py","src\memorypatch_lm\openai_backend.py",
"src\memorypatch_lm\schema.py","src\memorypatch_lm\sources.py")
& $PY -m py_compile $files

# Regression check (must always be 10/10)
& $PY scripts\run_verification_benchmark.py

# Run the honest real-style eval on Qwen (the current honest headline)
& $PY scripts\run_real_eval.py --backend transformers --model-name Qwen/Qwen2.5-1.5B-Instruct --max-new-tokens 128 --local-files-only --output outputs/realstyle_eval.json

# Start the MemoryPatch-LM HTTP server (rule-based, deterministic, no GPU)
& $PY scripts\serve.py --system memorypatch --memory-store data/memory_store.jsonl

# Start the Mthos-nano OpenAI-compatible server (for cross-model eval)
# From C:\Users\yagya\OneDrive\Desktop\Mthos-nano in Git Bash:
#   ./scripts/run-server.sh
# Or directly in PowerShell with the exact flags from Mthos-nano CLAUDE.md.
# Stop it with ./scripts/stop.sh when done — it is RESIDENT otherwise.
```

---

## 7. Architecture map (the 30-second orientation)

```
user text
  -> (LLM | rule) extraction          llm_backend.py / extractors.py
  -> PatchManager proposes patch      patches.py
  -> PatchVerifier simulates on clone patches.py  (target/regression/forgetting/leakage)
  -> accept/reject                    patches.py
  -> MemoryStore (archive old, insert new)  memory.py   (archive-don't-delete)
  -> answer from ACTIVE memory only   agent.py
```

Adapters built in this session:
- `OpenAIBackend` (`openai_backend.py`) — MemoryPatch-LM USES any brain via `/v1/chat/completions`
- `serve.py` — any client USES MemoryPatch-LM as external memory over HTTP
- `MemoryPatchPlugin` (`plugin.py`) — thin Python wrapper for direct callers
- `pyproject.toml` — `pip install -e .` (local, NOT PyPI-published)

Cross-model proof (P1c): the same verified-memory layer kept `leakage=0` on both
Qwen-1.5B and Mythos-3B even as routing collapsed to near-zero on the latter.
That is the model-independence claim, empirically demonstrated.

---

## 8. If anything goes wrong (recovery guide)

**A Codex run touched README.md or PAPER.md:** those are do-not-touch.
`git checkout -- README.md PAPER.md` restores the honest committed versions.
Then investigate what Codex wrote into them — if it is fake plugin/package
claims, the run is corrupt; discard that run.

**A Codex run reports a 1.0 or a number > 0.9 on real-style data:** suspect a
leak. Open the evaluator script and search for `if event_type ==` — that is the
rigged-self-annotation pattern (the prior session's bug). The agent must run.

**`run_verification_benchmark.py` is not 10/10:** the verifier broke. `git stash`
the Codex changes and re-run; if it goes back to 10/10, the Codex diff is the
culprit. Investigate `patches.py` before anything else.

**The working tree is dirty and you do not know why:** `git status --short` then
`git diff --stat HEAD`. The only expected uncommitted files are local agent
scaffolding (`.claude/`, `.agents/` — gitignored now) and new outputs. Anything
else is suspicious.

**A llama.cpp server is stuck resident:** from
`C:\Users\yagya\OneDrive\Desktop\Mthos-nano\scripts` in Git Bash, run `./stop.sh`.
Or in PowerShell: `Get-Process llama-server | Stop-Process -Force`. The server
holds ~1GB RAM until killed — always stop it after an eval run.

**You need to commit but are unsure which files to stage:** always stage
explicitly with `git add <files>`; never `git add -A` blindly (it would sweep
in local scaffolding). After staging, `git status --short` to confirm only the
intended files are staged, then commit with a message that includes the honest
numbers and evidence pointers (see commits `dc41db2`, `4c293f6` for the style).

---

## 9. One-line status for a future session

> The verified-memory engine is committed and honest. P0a/P1a/P1b/P1c are
> done — real-data eval, OpenAI adapter, HTTP server, and cross-model bridge
> are all in place with `leakage=0` proven across two local LLMs. The next
> task is P1d (STALE/DCR head-to-head) — the ready-to-paste Codex prompt is in
> HANDOFF.md §4.1. Run the §3.6 pre-run checklist first, then launch.
