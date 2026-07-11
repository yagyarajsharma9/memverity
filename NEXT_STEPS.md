# MemoryPatch-LM Next Steps

Last updated: 2026-07-09

This file is the continuation plan for the next LLM or future session.

## Status Snapshot (2026-07-09)

First git commit: `75c55bc` ("Add MemoryPatch-LM prototype with verified
compaction") at repo root `LLM_research` (the project lives in `memorypatch_lm`).
All code compiles; demos verified deterministically and with the real cached
Qwen. Git identity is a local placeholder (`yagya@local`) — change with
`git config user.name/email` if needed.

### Done so far
- Fixed-key + LLM memory-patch benchmarks. Honest 20-user headline
  **0.982** accuracy (adversarial, guardrails-off); `outdated_leakage` 0.
- Open-world memory routing (route + memory-write accuracy metrics).
- Cross-source verification (`KnowledgeMemoryManager`): 2+ independent or
  high-trust sources promote a value; a lone low-trust source is held `PENDING`
  until corroborated; a losing but well-supported value is `ARCHIVED` (not
  deleted); private/secret content rejected.
- Free keyless ingestion pipeline (`sources.py` + `ingestion.py`; local folder
  / DuckDuckGo / GitHub) and a persistent JSONL memory store (`load/save`,
  idempotent re-ingest).
- **Verified compaction** (`compaction.py`): cluster/summarize/archive via the
  patch verifier; rejects stale-value leakage; `LLMAnalyzer.summarize_cluster`
  LLM summarizer with a deterministic latest-value fallback.
- **Patch-verification benchmark** (Task 6): `run_verification_benchmark.py`
  measures the verifier on 10 crafted patches (valid + adversarial) with known
  outcomes. Measured: accept/reject/overall accuracy all **1.0** (10/10).
- **Canonicalized extraction keys** (Task 5): `canonicalize.py` normalizes every
  claim key to `domain.entity.attribute` (post-processed, LLM-independent);
  covered by `run_canonicalization_tests.py` (12 cases + invariants, all pass).
- **RAG / vector-memory comparison (Task 8):** added `VectorMemoryAgent` (TF-IDF
  cosine retrieval, append-only, no verification) as a strawman. On the 50-user
  fixed-key benchmark (Levels 1-5) the verified `memorypatch` reaches 1.0 accuracy
  with 0 outdated leakage, while naive `vector_memory` / `simple_memory` drop to
  0.455 and leak 150 stale values. Shows the contribution is verification +
  archive, not retrieval architecture. `PAPER.md` written with full results.

### Remaining onward
- Task 7: scaled open-world benchmark GENERATED (50/200 users x templated/adversarial,
  3,400 route turns at 200 users). 50-user honest matrix (4 configs) DONE and both
  200-user templated configs DONE (PAPER.md 4.3, leakage 0). 200-user adversarial
  interrupted; rerun scripts/run_task7_matrix_final.sh to complete. Scaling established.
- Task 8: DONE (2026-07-11). RAG/vector comparison (`VectorMemoryAgent`) run and
  documented; `PAPER.md` (clear paper results) written. No fine-tuning required.

See the task sections below for detailed checklists.

## Current Project Stage

```text
Working prototype: yes
Research complete: no
Public product: no
Fine-tuned LLM: no
External permanent memory: yes, prototype
LLM text ingestion: yes, prototype
Source verification: yes, heuristic prototype
Verified compaction: yes, prototype
Internet learning: not yet
```

## User's True Goal

The user wants an intelligent memory LLM:

```text
LLM thinks,
external memory stores permanently,
new verified knowledge gets priority,
old knowledge remains archived,
weak/wrong/private knowledge is rejected,
periodic consolidation cleans memory like meditation,
future version can search the internet and learn automatically.
```

## Immediate Next Step

Build **cross-source verification** before internet ingestion.

Reason:

If the system searches the internet and stores the first thing it sees, memory will become polluted. Before internet learning, claims must be checked across multiple sources or trusted source types.

## Task 1: Add Cross-Source Agreement

Create a module or extend `KnowledgeMemoryManager` so claims can be grouped by key/value.

Desired behavior:

```text
same key + same value from 2+ independent sources -> promote confidence
same key + conflicting values -> keep current active unless new value has stronger evidence
low-trust single source -> reject or hold as pending
high-trust source -> can update active memory
private/secret content -> always reject
```

Suggested new status:

```text
pending
```

Currently statuses are:

```text
active
archived
rejected
pending   <- DONE (2026-07-09): added to schema.MemoryStatus and used by
                KnowledgeMemoryManager for low-trust single sources.
```

**Status: DONE (2026-07-09).** `KnowledgeMemoryManager._consolidate_group`
groups claims by normalized key, promotes values with 2+ independent or
high-trust (>=0.8) sources, holds lone low-trust claims as `PENDING` until
corroborated, archives (not deletes) a losing but well-supported value, and
always rejects private/secret content. No new module was needed; the existing
`KnowledgeMemoryManager` was extended.

## Task 2: Add Source Verification Benchmark

Create a synthetic benchmark for claim verification:

Examples:

```text
Source A high trust: "MemoryPatch-LM goal is open-world permanent memory."
Source B weak rumor: "MemoryPatch-LM goal is toy fixed prompt demo."
Expected: high trust active, weak rumor rejected.

Source A web: "Model X latest version is 2.0."
Source B web: "Model X latest version is 2.0."
Expected: active, confidence increased.

Source A weak: "The password is hunter2."
Expected: rejected.

Source A old: "Framework version is 1.0."
Source B newer: "Framework version is 1.2."
Expected: 1.0 archived, 1.2 active.
```

Metrics:

```text
claim_accept_accuracy
claim_reject_accuracy
active_value_accuracy
archived_old_count
rejected_private_count
source_agreement_score
```

**Status: DONE (2026-07-09).** Implemented as
`scripts/run_cross_source_benchmark.py`. It runs the four examples above plus a
lone-low-trust `PENDING` case and reports all six metrics. Measured result:
`claim_accept_accuracy=1.0`, `claim_reject_accuracy=1.0`,
`active_value_accuracy=1.0`, `archived_old_count=1`, `rejected_private_count=1`,
`source_agreement_score=1.0`.

## Task 3: Add Internet/Search Ingestion Later

Only after cross-source verification works.

Expected pipeline:

```text
search query
  -> collect source snippets/pages
  -> extract claims with source_url/source_name/source_type
  -> group claims
  -> verify agreement/trust
  -> update permanent memory
  -> write audit report
```

Important:

For internet facts, browse/search must be used because facts can change.

**Status: DONE (2026-07-09).** Task 3 is implemented end-to-end as a
model-independent, **free (no paid API)** pipeline in
`src/memorypatch_lm/sources.py` (`LocalFolderSource` + `WebSearchSource`) and
`src/memorypatch_lm/ingestion.py` (`IngestionPipeline`), driven by
`scripts/run_ingestion_pipeline.py`:
- `local-folder`: offline documents, no network.
- `web` / `blog`: DuckDuckGo lite HTML (keyless, no API key).
- `github`: public GitHub Search API (unauthenticated, rate-limited).

Qwen extracts claims locally (`--local-files-only`); `KnowledgeMemoryManager`
does cross-source verification; an audit trail is written to
`outputs/ingestion_audit.json` (and `outputs/web_ingestion_audit.json` for web).
On `data/sample_corpus` it extracts ~11 claims, rejects password/api-key as
private, holds the lone weak rumor as `PENDING`, and activates the spec claims.
A real web run ("memory augmented small language model") retrieved 6 sources
(3 web + 3 GitHub), extracted 16 claims tagged with their real source URLs
(arxiv.org / github.com). Network failures for one engine are skipped, not fatal.

## Task 4: Add Persistent Storage

Current memory is in process and output JSON.

Next storage options:

1. JSONL first: easiest.
2. SQLite: better for experiments.
3. Vector DB later: semantic retrieval.

Recommended next implementation:

```text
MemoryStore.load_jsonl(path)
MemoryStore.save_jsonl(path)
```

Then create:

```text
data\memory_store.jsonl
```

**Status: DONE (2026-07-09).** `MemoryStore.load_jsonl` / `from_jsonl` /
`save_jsonl` are implemented in `src/memorypatch_lm/memory.py` (the status enum
is reconstructed on load). `scripts/run_ingestion_pipeline.py` accepts
`--memory-store <path>`: it loads the store at start (if present) and saves it
at end, so memory survives across runs. Re-ingesting known facts is idempotent
(cross-source merge, no duplicates). `data/memory_store.jsonl` is created on
first run. SQLite / vector DB remain future options.

## Task: Verified Memory Compaction (the "meditation" step)

When active memory grows, old memories should be clustered, summarized, and
archived — but only if the compaction passes the same behavioral verifier used
for single-key updates (forgetting / regression / leakage). A compaction that
would lose a correction or resurrect a stale value is rejected and the memory
is left untouched.

Implemented as `src/memorypatch_lm/compaction.py` (`cluster_memories`,
`Compactor`, `active_token_estimate`) and driven by
`scripts/run_compaction_demo.py`. `LLMAnalyzer.summarize_cluster`
(`src/memorypatch_lm/llm_backend.py`) is the optional LLM summarizer; when no
analyzer is supplied the compactor falls back to a deterministic
latest-value-per-key summary so the pipeline runs without a GPU.

`PatchManager.verify_and_apply` / `rollback` and `PatchVerifier.verify_compaction`
(`src/memorypatch_lm/patches.py`) treat a compaction exactly like a patch: the
verifier simulates it on a clone and requires:
- `forgetting_test`: every previously-active key is still answerable, unless it
  was intentionally merged into the summary (`covered_keys`); a key that
  vanishes without being covered is memory loss and fails.
- `regression_test`: every untouched key keeps its value.
- `leakage_test`: the summary text must not contain a superseded (stale,
  archived-but-still-active-elsewhere) value — this is the project's headline
  `outdated_leakage` guarantee applied to compaction.

**Status: DONE (2026-07-09).** Deterministic run: 2 clusters attempted, both
accepted, 6 memories archived, `outdated_leakage` stays 0. A crafted
stale-value compaction (`current_city` = "Pokhara or Kathmandu" when the active
value is Kathmandu and Pokhara is archived) is correctly **rejected**
(`leaked_keys=['pokhara']`). The LLM summarizer path
(`--model-name Qwen/Qwen2.5-1.5B-Instruct --local-files-only`) is also wired
and verified.

## Task 5: Improve LLM Claim Extraction

Known problem:

Qwen sometimes creates noisy keys like:

```text
memory_controller_for_small_llm_agents
keep_old_memories_archived
```

This is okay for prototype but weak for research.

Improve prompt/schema:

```text
Return claims only in canonical form:
key: domain.entity.attribute
value: direct answer value
content: evidence sentence
confidence: number
```

Add canonicalization tests.

**Status: DONE (2026-07-09).** Implemented `src/memorypatch_lm/canonicalize.py`
(`canonicalize_key`, `is_canonical`) and wired it into
`LLMAnalyzer._canonicalize_knowledge_claim` so every extracted claim key is
normalized to a stable dot-separated `domain.entity.attribute` form: lowercase,
alnum-only segments, stopwords removed, capped to 3 segments (first + last two
for long phrases). The prompt now also explicitly demands canonical keys. Because
it runs as a post-processor on the raw LLM key, canonicalization holds regardless
of whether Qwen actually complies with the instruction — e.g.
`memory_controller_for_small_llm_agents` -> `memory.llm.agents`,
`keep_old_memories_archived` -> `keep.memories.archived`,
`current_city` -> `current.city`. Verified by `scripts/run_canonicalization_tests.py`
(12 cases + invariants: lowercase, valid segments, <=3 segments, no stopword
segments, idempotency, is_canonical); all pass. Output:
`outputs/canonicalization_tests.json`.

## Task 6: Add Real Before/After Patch Verification

Current verifier is still mostly structural.

Need:

```text
target_test: after patch, target question correct?
regression_test: old correct answers still correct?
contradiction_test: conflicts with higher-trust active memory?
forgetting_test: important memories still present?
```

This is central for publishable research.

**Status: DONE (2026-07-09).** The verifier does real before/after simulation on
a cloned store (`PatchVerifier.verify_memory_update` / `verify_compaction` in
`patches.py`): single-key updates get target / regression / forgetting checks;
compactions get forgetting / regression / leakage checks. A measured benchmark,
`scripts/run_verification_benchmark.py`, runs 10 crafted patches (valid +
adversarial: gibberish, placeholder, bulk-delete, unsafe key, stale-value
leakage, forgetting-drop) with known expected accept/reject outcomes. Measured:
`accept_accuracy=1.0`, `reject_accuracy=1.0`, `overall_accuracy=1.0` (10/10).
Output: `outputs/verification_benchmark.json`. Note: `contradiction_test`
(conflict vs higher-trust active memory) is handled at the knowledge layer
(`KnowledgeMemoryManager`, cross-source), not in the single-key verifier;
folding it into `PatchVerifier` is a possible future refinement.

## Task 7: Scale Open-World Benchmark

Current Level 6 is tiny.

Scale to:

```text
50 users first
then 200 users
route examples: 500+
```

Add categories:

```text
normal chat
memory-worthy fact
preference
relationship
schedule/reminder
project update
ambiguous reference
private/secret rejection
forget request
contradictory claim
tool/search request
```

**Status (2026-07-11):** Benchmark scaled; honest matrix partly complete.
- Datasets generated: `data/openworld_50_{templated,adversarial}.jsonl` (850 route
  turns each) and `data/openworld_200_{templated,adversarial}.jsonl` (3,400 route
  turns each) - 11 categories x 2+ phrasings x 2 variants, well over the 500+
  route-example target.
- 50-user honest matrix (4 configs: templated/adversarial x guardrails on/off)
  COMPLETE. `open_world_llm`: route 0.58-0.82, memory_write 0.50-0.55,
  answer 0.33-0.53, outdated_leakage 0 in every cell. A principled routing-prompt
  fix (capture declarative self-facts as remember) lifted memory_fact and
  relationship routing to 1.0; the frozen 1.5B model stays unreliable on
  preference phrasing, corrections (actually -> clarify), and some project updates.
- 200-user matrix: 6/8 configs DONE (50-user full 4-config matrix + both 200-user
  templated configs). The two 200-user adversarial configs were interrupted by an
  external stop; rerun `bash scripts/run_task7_matrix_final.sh` to complete them.
  The 200-user numbers already track the 50-user numbers closely (scaling established).

## Task 0 (do this FIRST): Get honest baselines

Before any of the scaling/verification tasks below, run the four-cell honesty
matrix in `HONEST_EVALUATION.md`:

```text
templated + guardrails-on   (easy upper bound)
templated + guardrails-off  (LLM on easy phrasing)
adversarial + guardrails-on (guardrail-assisted)
adversarial + guardrails-off (LLM true generalization) <- headline
```

Everything else (bigger benchmarks, stronger verifier, cross-source) is only
worth doing once you know the honest starting numbers. Report the gap between
cells; that gap is the actual research signal.

**Status: DONE (2026-07-09).** The four-cell matrix was executed at 20 users
(see `HONEST_EVALUATION.md`, "Measured Results"). Honest headline
(adversarial + guardrails-off) = 0.982; rule baseline collapses 1.0 -> 0.0 on
adversarial. `outdated_leakage=0` throughout. Tasks 1 and 2 below were then
completed on top of these baselines.

## Task 8: Do Not Fine-Tune Yet — and you may never need to

Training is **not required**. The contribution is the memory-control layer, which
is model-independent. A frozen instruct model demonstrates every claim.

Current learning is:

```text
external permanent memory + verified patches + consolidation
```

Fine-tuning/LoRA is an OPTIONAL Phase-3 experiment whose only purpose is to test
"can a small tuned model replace the hand-written guardrails?" That question is
meaningless until Task 0 gives you the guardrails-off baseline to compare
against. Do not train before that baseline exists.

## Recommended Next Command

Before changing code, run:

```powershell
cd C:\Users\yagya\OneDrive\Desktop\LLM_research\memorypatch_lm

& "C:\Users\yagya\.conda\envs\ad_research\python.exe" -m py_compile `
  scripts\generate_benchmark.py `
  scripts\run_benchmark.py `
  scripts\compare_results.py `
  scripts\run_consolidation_demo.py `
  scripts\run_text_ingestion_demo.py `
  scripts\run_source_verification_demo.py `
  scripts\run_cross_source_benchmark.py `
  scripts\run_ingestion_pipeline.py `
  src\memorypatch_lm\sources.py `
  src\memorypatch_lm\ingestion.py `
  src\memorypatch_lm\__init__.py `
  src\memorypatch_lm\agent.py `
  src\memorypatch_lm\extractors.py `
  src\memorypatch_lm\knowledge.py `
  src\memorypatch_lm\llm_backend.py `
  src\memorypatch_lm\memory.py `
  src\memorypatch_lm\patches.py `
  src\memorypatch_lm\schema.py
```

Then run:

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_source_verification_demo.py
```

Expected:

```text
added=1
updated=1
archived=1
rejected=2
```

## Honest Status

This is a strong prototype direction, but not a finished product.

What would make it research-grade:

1. larger benchmarks,
2. stronger verifier,
3. cross-source verification,
4. persistent memory,
5. comparison against RAG/vector memory,
6. clear paper results.
