# MemoryPatch-LM LLM Handoff README

Last updated: 2026-07-06

Project folder:

```text
C:\Users\yagya\OneDrive\Desktop\LLM_research\memorypatch_lm
```

Python environment:

```text
C:\Users\yagya\.conda\envs\ad_research\python.exe
```

Model status:

```text
Qwen/Qwen2.5-1.5B-Instruct is already downloaded/cached locally.
Use --local-files-only to avoid network checks.
```

Verified environment:

```text
torch 2.12.0+cu126
CUDA available: True
GPU: NVIDIA GeForce RTX 4050 Laptop GPU
transformers 4.46.0
accelerate 1.14.0
bitsandbytes is not installed, so 4-bit mode is not ready.
```

## What This Project Is

MemoryPatch-LM is not a new LLM trained from scratch.

It is a system around a small LLM that gives it permanent external memory:

```text
small LLM = thinking engine
external memory = long-term mind
MemoryPatch/consolidation = verification + cleanup + update process
```

Current research goal:

```text
Build an open-world verified permanent memory controller for small LLM agents.
```

The system should:

1. Accept arbitrary user messages, documents, and later internet/tool results.
2. Decide whether input is normal chat, memory-worthy, correction, ambiguous, unsafe, or tool/search task.
3. Extract structured memory or knowledge claims.
4. Compare new claims with old memory.
5. Keep old memory archived, not deleted.
6. Promote newer/stronger/verified knowledge to active memory.
7. Reject weak, unsafe, private, or conflicting claims.
8. Answer using active trusted memory first.

The analogy the user wants:

```text
Human-like memory:
old memory remains,
new verified memory gets priority,
periodic meditation/consolidation cleans impurities.
```

## What Is Already Done

### 1. Fixed-Key Memory Benchmark

Implemented:

- `no_memory`
- `full_context`
- `simple_memory`
- `memorypatch`
- synthetic benchmark levels 1-5
- outdated leakage metric
- patch accept/reject counts

Result snapshot:

```text
memorypatch: 33/33 on 3-user check, stale leakage 0
simple_memory: 15/33, stale leakage 9
```

### 2. LLM-Based MemoryPatch

Implemented:

- `llm_memorypatch`
- uses Qwen2.5-1.5B-Instruct
- LLM extraction/correction/question routing
- one cached model load per benchmark run
- `--local-files-only`

Latest verified result (3-user smoke is 1.0 by small-sample luck; honest
20-user scaled headline is 0.982 — see HONEST_EVALUATION.md):

```text
llm_memorypatch
questions=33 (smoke) / 220 (scaled)
correct=33 (smoke) / 216 (scaled, adversarial, guardrails OFF)
accuracy=1.0 (smoke) / 0.982 (scaled, adversarial, guardrails OFF)  <- honest headline
accepted_patch_count=6 (smoke)
rejected_patch_count=6 (smoke)
outdated_leakage=0
```

### 3. Open-World Memory Routing

Implemented:

- route labels:
  - `answer_only`
  - `remember`
  - `update`
  - `forget_request`
  - `clarify`
  - `reject`
  - `tool_task`
- open-schema memories:
  - `subject`
  - `attribute`
  - `value`
  - `memory_type`
  - `time_scope`
  - `confidence`
  - `sensitivity`
- `open_world_llm` agent
- Level 6 benchmark
- route accuracy metric
- memory-write accuracy metric

Latest verified result (fair evaluator; literal benchmark guardrails removed —
see HONEST_EVALUATION.md; the old route_accuracy=1.0 was carried by hardcoded rules):

```text
open_world_llm
Level 6 only
answers=3/4 (guardrails ON) / 2/4 (guardrails OFF)
route_total=9
route_correct=8 (guardrails ON) / 6 (guardrails OFF)
memory_write_total=3
memory_write_correct=2 (both)
outdated_leakage=0
```

### 4. Permanent Knowledge Memory Consolidation

Implemented:

- `KnowledgeClaim`
- `KnowledgeMemoryManager`
- source-aware memories
- active/archive/rejected lifecycle for general knowledge
- duplicate source merging
- confidence updates
- weak conflict rejection

Demo result (cross-source grouping: weaker older claim archived, not deleted):

```text
added=1
duplicated=1
archived=1
rejected=1
```

### 5. LLM Text Ingestion

Implemented:

```text
local text -> Qwen extracts knowledge claims -> consolidation updates memory
```

Latest verified result:

```text
extracted_claim_count=6
updated=1
archived=1
rejected=1
```

### 6. Source Verification

Implemented:

- source trust scoring
- adjusted confidence
- weak/untrusted source confidence cap
- private/secret content rejection
- trusted corrected spec can replace old memory

Latest verified result (cross-source grouping; weaker claim archived, weak
rumor and password rejected, high-trust spec active):

```text
added=1
archived=1
rejected=2
```

### 7. Verified Memory Compaction (the "meditation" step)

Implemented:

- cluster active memories by token overlap (`cluster_memories`)
- summarize each cluster through the LLM (`LLMAnalyzer.summarize_cluster`) with
  a deterministic latest-value fallback when no model is supplied
- a compaction is itself a `Patch` and must pass the same behavioral verifier as
  a single-key update: `forgetting_test`, `regression_test`, `leakage_test`
- a compaction that would lose a correction or resurrect a stale value is
  rejected; the cluster is left untouched
- `PatchManager.rollback` reverses an accepted compaction exactly

Latest verified result (deterministic; two clusters compacted, 6 archived,
`outdated_leakage` stays 0; a stale-value compaction is rejected):

```text
clusters attempted : 2
clusters accepted  : 2
clusters rejected  : 0
active  after      : 3
archived after     : 6
outdated_leakage   : before=0 after=0
safety demo        : status=rejected leaked_keys=['pokhara']
```

## Main Files

Core source:

```text
src\memorypatch_lm\schema.py       dataclasses/enums
src\memorypatch_lm\memory.py       memory store
src\memorypatch_lm\patches.py      patch verifier/manager
src\memorypatch_lm\agent.py        agents, including open_world_llm
src\memorypatch_lm\llm_backend.py  Qwen backend + analyzers
src\memorypatch_lm\knowledge.py    permanent knowledge consolidation
src\memorypatch_lm\compaction.py   verified summarizing compaction
src\memorypatch_lm\canonicalize.py key canonicalization (domain.entity.attribute)
```

Scripts:

```text
scripts\generate_benchmark.py
scripts\run_benchmark.py
scripts\compare_results.py
scripts\run_consolidation_demo.py
scripts\run_text_ingestion_demo.py
scripts\run_source_verification_demo.py
scripts\run_compaction_demo.py
scripts\run_verification_benchmark.py
scripts\run_canonicalization_tests.py
```

Important docs:

```text
UPDATED_GOAL.txt
PROJECT_SPEC_CORRECTED.txt
RUN_COMMANDS.md
EXPERIMENT_NOTES.md
LLM_HANDOFF_README.md
TECHNICAL_STATE.md
NEXT_STEPS.md
ENVIRONMENT_LOCATIONS.md
```

For exact local paths to the conda env, installed packages, Hugging Face cache,
Qwen snapshot, project folder, data folder, and output folder, read:

```text
ENVIRONMENT_LOCATIONS.md
```

## What Not To Do

Do not delete:

```text
PROJECT_SPEC_CORRECTED.txt
UPDATED_GOAL.txt
EXPERIMENT_NOTES.md
RUN_COMMANDS.md
outputs\*.json
data\*.jsonl
```

These files are project evidence and handoff context.

Do not create a new conda environment unless the user explicitly asks.

Use the existing env:

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" ...
```

Do not download Qwen again. It is already cached.

Use:

```text
--local-files-only
```

Do not claim the project is finished. It is a working prototype, not final research.

## Next Research Direction

The next logical step is:

```text
source cross-verification + web/document ingestion benchmark
```

Before letting the agent learn from the internet automatically, require:

1. source trust score,
2. multiple-source agreement or one high-trust source,
3. contradiction check against active memory,
4. private/sensitive rejection,
5. archived old memory instead of deletion,
6. output audit trail.

See `NEXT_STEPS.md` for the concrete checklist.
