# MemoryPatch-LM Technical State

Last updated: 2026-07-06

## Environment

Use this Python executable:

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe"
```

Environment root:

```text
C:\Users\yagya\.conda\envs\ad_research
```

Package folder:

```text
C:\Users\yagya\.conda\envs\ad_research\Lib\site-packages
```

Verified:

```text
torch 2.12.0+cu126
CUDA available True
GPU NVIDIA GeForce RTX 4050 Laptop GPU
transformers 4.46.0
accelerate 1.14.0
```

Qwen cache check passed:

```text
Qwen/Qwen2.5-1.5B-Instruct cached locally
tokenizer vocab: 151665
```

Qwen cache folder:

```text
C:\Users\yagya\.cache\huggingface\hub\models--Qwen--Qwen2.5-1.5B-Instruct
```

Qwen snapshot:

```text
C:\Users\yagya\.cache\huggingface\hub\models--Qwen--Qwen2.5-1.5B-Instruct\snapshots\989aa7980e4cf806f80c7fef2b1adb7bc71aa306
```

For the full environment/package/model location map, read:

```text
ENVIRONMENT_LOCATIONS.md
```

Use local model mode:

```text
--local-files-only
```

## Sanity Compile

Run from project root:

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" -m py_compile `
  scripts\generate_benchmark.py `
  scripts\run_benchmark.py `
  scripts\compare_results.py `
  scripts\run_consolidation_demo.py `
  scripts\run_text_ingestion_demo.py `
  scripts\run_source_verification_demo.py `
  scripts\run_cross_source_benchmark.py `
  scripts\run_ingestion_pipeline.py `
  scripts\run_compaction_demo.py `
  scripts\run_verification_benchmark.py `
  scripts\run_canonicalization_tests.py `
  src\memorypatch_lm\sources.py `
  src\memorypatch_lm\canonicalize.py `
  src\memorypatch_lm\compaction.py `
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

Last compile result: passed.

## Key Commands

### LLM MemoryPatch Check

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\generate_benchmark.py --users 3 --levels 5 --output data\llm_check_users.jsonl

& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_benchmark.py `
  --dataset data\llm_check_users.jsonl `
  --system llm_memorypatch `
  --model-name Qwen/Qwen2.5-1.5B-Instruct `
  --max-new-tokens 128 `
  --local-files-only
```

Expected (3-user smoke is 1.0 by small-sample luck; honest 20-user scaled
headline is 0.982 — see HONEST_EVALUATION.md):

```text
accuracy=1.0 (smoke) / 0.982 (scaled, adversarial, guardrails OFF)  <- honest headline
accepted_patch_count=6 (smoke)
rejected_patch_count=6 (smoke)
outdated_leakage=0
```

### Open-World Level 6 Check

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\generate_benchmark.py `
  --users 1 `
  --levels 6 `
  --only-level 6 `
  --output data\open_world_level6_smoke.jsonl

& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_benchmark.py `
  --dataset data\open_world_level6_smoke.jsonl `
  --system open_world_llm `
  --model-name Qwen/Qwen2.5-1.5B-Instruct `
  --max-new-tokens 128 `
  --local-files-only
```

Expected (fair evaluator; literal guardrails removed — see HONEST_EVALUATION.md):

```text
accuracy=0.75 (guardrails ON) / 0.50 (guardrails OFF)
route_accuracy=0.89 (guardrails ON) / 0.67 (guardrails OFF)
memory_write_accuracy=0.67 (both)
```

### Consolidation Demo

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_consolidation_demo.py
```

Expected (cross-source grouping; weaker claim archived, not deleted):

```text
added=1
duplicated=1
archived=1
rejected=1
```

### Text Ingestion Demo

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_text_ingestion_demo.py `
  --model-name Qwen/Qwen2.5-1.5B-Instruct `
  --max-new-tokens 256 `
  --local-files-only
```

Expected:

```text
extracted_claim_count=6
updated=1
archived=1
rejected=1
```

### Source Verification Demo

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_source_verification_demo.py
```

Expected (cross-source grouping; high-trust spec active, weak rumor and
password rejected, weaker claim archived):

```text
added=1
archived=1
rejected=2
```

### Verified Compaction Demo

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_compaction_demo.py
```

Expected (deterministic; two clusters compacted, stale-value compaction
rejected; `outdated_leakage` stays 0):

```text
clusters attempted : 2
clusters accepted  : 2
clusters rejected  : 0
active  after      : 3
archived after     : 6
outdated_leakage   : before=0 after=0
Safety demo ... status=rejected leakage_test=False leaked_keys=['pokhara']
```

Optional LLM summarizer (loads the cached Qwen model):

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_compaction_demo.py `
  --model-name Qwen/Qwen2.5-1.5B-Instruct --local-files-only
```

### Patch-Verification Benchmark (Task 6)

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_verification_benchmark.py
```

Expected (pure Python; 10 crafted patches, all classified correctly):

```text
accept_accuracy  : 1.000  (3/3)
reject_accuracy  : 1.000  (7/7)
overall_accuracy : 1.000  (10/10)
```

## Current Outputs

Important outputs:

```text
outputs\llm_memorypatch_summary.json
outputs\open_world_llm_summary.json
outputs\consolidation_demo.json
outputs\text_ingestion_demo.json
outputs\source_verification_demo.json
outputs\compaction_demo.json
outputs\verification_benchmark.json
outputs\canonicalization_tests.json
```

## Current Architecture

```text
User/document/tool text
  -> route or extract claims with Qwen
  -> create memory candidate or knowledge claim
  -> source verification / patch verification
  -> memory manager
  -> active/archive/rejected memory
  -> answer using active memory
```

## Evaluation Honesty

The `accuracy=1.0` figures in the "Key Commands" section below were measured on
the `templated` benchmark with guardrails ON — an easy upper bound, not a
generalization result. For defensible numbers, run the honesty matrix in
`HONEST_EVALUATION.md` (`--variant adversarial` and `--no-guardrails`). Expect
the LLM-only adversarial accuracy to be lower; that lower number is the honest
one to report.

## Known Limitations

1. LLM claim extraction can create noisy auxiliary keys.
2. Source trust is heuristic but is now cross-source verified (Task 1): claims
   are grouped by key, 2+ independent or high-trust sources promote a value, a
   single low-trust source is held as `PENDING` until corroborated, and a losing
   but well-supported value is `ARCHIVED` (not deleted). See
   `scripts/run_cross_source_benchmark.py`.
3. Patch verifier does before/after simulation on a cloned store (target /
   regression / forgetting for single-key updates; forgetting / regression /
   leakage for compaction). Compaction is implemented in
   `src/memorypatch_lm/compaction.py` and is the project's scalability
   contribution; the cluster heuristic (token jaccard) is still simple and may
   under/over-cluster on very short or very similar facts.
4. Deterministic guardrails still carry some benchmark-shaped cases when enabled;
   always cross-check with `--no-guardrails`.
5. Internet ingestion IS implemented (Task 3): `src/memorypatch_lm/ingestion.py`
   + `run_ingestion_pipeline.py` (local folder, keyless web, GitHub).
6. Persistent JSONL storage IS implemented (`MemoryStore.save_jsonl/load_jsonl`);
   SQLite / vector DB remain future options.
7. No LoRA/fine-tuning yet (not required; optional Phase-3 — see NEXT_STEPS.md).
8. 4-bit mode needs `bitsandbytes`; currently unavailable.

## Cleanup Policy

Safe cleanup:

```powershell
$targets = Get-ChildItem -Recurse -Directory -Filter __pycache__; foreach ($target in $targets) { $resolved = Resolve-Path -LiteralPath $target.FullName; if (-not $resolved.Path.StartsWith((Resolve-Path .).Path)) { throw "Refusing to delete outside project: $($resolved.Path)" }; Remove-Item -LiteralPath $resolved.Path -Recurse -Force; Write-Output "Removed $($resolved.Path)" }
```

Do not delete experiment outputs unless the user explicitly asks.
