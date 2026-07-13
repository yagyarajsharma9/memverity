# MemoryPatch-LM Run Commands

Use these commands from:

```powershell
C:\Users\yagya\OneDrive\Desktop\LLM_research\memorypatch_lm
```

The project now has both lightweight rule baselines and a real LLM-backed mode using cached `Qwen/Qwen2.5-1.5B-Instruct`.

## 1. Enter Project Folder

```powershell
cd C:\Users\yagya\OneDrive\Desktop\LLM_research\memorypatch_lm
```

## 2. Compile Check

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" -m py_compile `
  scripts\generate_benchmark.py `
  scripts\run_benchmark.py `
  scripts\compare_results.py `
  src\memorypatch_lm\__init__.py `
  src\memorypatch_lm\agent.py `
  src\memorypatch_lm\extractors.py `
  src\memorypatch_lm\llm_backend.py `
  src\memorypatch_lm\memory.py `
  src\memorypatch_lm\patches.py `
  src\memorypatch_lm\schema.py
```

## 3. Generate Benchmark Dataset

Small quick run:

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\generate_benchmark.py --users 20 --output data\synthetic_users.jsonl
```

Research-sized run:

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\generate_benchmark.py --users 200 --levels 5 --output data\synthetic_users.jsonl
```

## 4. Run Baselines

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_benchmark.py --dataset data\synthetic_users.jsonl --system no_memory
```

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_benchmark.py --dataset data\synthetic_users.jsonl --system full_context
```

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_benchmark.py --dataset data\synthetic_users.jsonl --system simple_memory
```

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_benchmark.py --dataset data\synthetic_users.jsonl --system memorypatch
```

## 5. Compare Results

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\compare_results.py --output-dir outputs
```

Expected pattern:

```text
no_memory       low accuracy
full_context    strong on facts extractable by rules
simple_memory   high answer accuracy but high outdated_leakage
memorypatch     high answer accuracy and low/zero outdated_leakage
```

## 6. Files To Check

```text
outputs\no_memory_summary.json
outputs\simple_memory_summary.json
outputs\memorypatch_summary.json
outputs\memorypatch_details.json
EXPERIMENT_NOTES.md
PROJECT_SPEC.txt
```

## 7. What To Send Back

After running, send:

1. Screenshot or copied output from `compare_results.py`
2. Any error message if a command fails
3. The contents of `outputs\memorypatch_summary.json` if possible

## 8. LLM Mode

Only run this after the lightweight benchmark works. The Qwen model is already cached on this machine, so use `--local-files-only` to avoid network checks.

Check packages:

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" -c "import torch, transformers, accelerate; print(torch.__version__, transformers.__version__, accelerate.__version__, torch.cuda.is_available())"
```

Run LLM-based MemoryPatch on a very small dataset:

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\generate_benchmark.py --users 3 --levels 5 --output data\llm_check_users.jsonl
```

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_benchmark.py `
  --dataset data\llm_check_users.jsonl `
  --system llm_memorypatch `
  --model-name Qwen/Qwen2.5-1.5B-Instruct `
  --max-new-tokens 128 `
  --local-files-only
```

Expected latest LLM smoke result (3-user smoke is 1.0 by luck of small sample;
the honest 20-user scaled headline is 0.982 — see HONEST_EVALUATION.md):

```text
scenarios=3 (5-user smoke) / 20 (scaled)
total_questions=33 (smoke) / 220 (scaled)
accuracy=1.0 (smoke) / 0.982 (scaled, adversarial, guardrails OFF)  <- honest headline
accepted_patch_count=6 (smoke)
rejected_patch_count=6 (smoke)
outdated_leakage=0
```

If memory is too high, 4-bit mode would be the next option, but it needs `bitsandbytes` installed first:

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_benchmark.py `
  --dataset data\llm_check_users.jsonl `
  --system llm_memorypatch `
  --model-name Qwen/Qwen2.5-1.5B-Instruct `
  --load-in-4bit `
  --max-new-tokens 128 `
  --local-files-only
```

After that succeeds, increase users slowly:

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\generate_benchmark.py --users 20 --levels 5 --output data\llm_users.jsonl
```

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_benchmark.py `
  --dataset data\llm_users.jsonl `
  --system llm_memorypatch `
  --model-name Qwen/Qwen2.5-1.5B-Instruct `
  --max-new-tokens 128 `
  --local-files-only
```

## 9. Open-World Memory Routing Mode

This mode tests the updated goal: user can say anything, and the system first routes the message as normal chat, memory, update, reject, clarify, or tool/task.

Generate a pure Level 6 messy conversation dataset:

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\generate_benchmark.py `
  --users 1 `
  --levels 6 `
  --only-level 6 `
  --output data\open_world_level6_smoke.jsonl
```

Run the open-world LLM memory controller:

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_benchmark.py `
  --dataset data\open_world_level6_smoke.jsonl `
  --system open_world_llm `
  --model-name Qwen/Qwen2.5-1.5B-Instruct `
  --max-new-tokens 128 `
  --local-files-only
```

Expected latest open-world smoke result (with the fair evaluator; the literal
benchmark guardrails were removed so these reflect the LLM alone — see
HONEST_EVALUATION.md):

```text
total_questions=4
accuracy=0.75 (guardrails ON) / 0.50 (guardrails OFF)
route_accuracy=0.89 (guardrails ON) / 0.67 (guardrails OFF)
memory_write_accuracy=0.67 (both)
```

## 10. Permanent Knowledge Memory Consolidation

This tests the "human-like memory" idea: old knowledge is not deleted, but weaker old knowledge is archived when stronger verified knowledge arrives.

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_consolidation_demo.py
```

Expected pattern (consolidation now uses cross-source grouping; the weaker
older claim is ARCHIVED, not deleted, and a lone low-trust claim is PENDING):

```text
added=1
duplicated=1
archived=1
rejected=1
```

Output file:

```text
outputs\consolidation_demo.json
```

## 11. LLM Text Ingestion To Permanent Memory

This tests the learning pipeline:

```text
local text -> LLM extracts knowledge claims -> consolidation updates memory
```

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_text_ingestion_demo.py `
  --model-name Qwen/Qwen2.5-1.5B-Instruct `
  --max-new-tokens 256 `
  --local-files-only
```

Expected pattern:

```text
old goal archived
updated goal active
weak conflicting goal rejected
```

Output file:

```text
outputs\text_ingestion_demo.json
```

## 12. Source Verification Demo

This checks whether different sources get different trust before memory updates are accepted.

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_source_verification_demo.py
```

Expected pattern (cross-source aware; the high-trust spec is active, the
weaker conflicting claim is archived, the weak rumor and the password are
rejected):

```text
trusted corrected spec -> active memory
weaker conflicting claim -> archived (not deleted)
weak rumor -> rejected (conflicts with active value)
password/private content -> rejected
```

A dedicated cross-source benchmark with metrics is in
`scripts/run_cross_source_benchmark.py` (see section 13).

Output file:

```text
outputs\source_verification_demo.json
```

## 13. Cross-Source Verification Benchmark (Task 1 + Task 2)

Exercises multi-source agreement, pending hold, archive-don't-delete, and
private rejection. Pure Python (no LLM). Reports the six metrics from
`NEXT_STEPS.md` Task 2.

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_cross_source_benchmark.py
```

Expected (all scenarios pass):

```text
claim_accept_accuracy=1.0
claim_reject_accuracy=1.0
active_value_accuracy=1.0
archived_old_count=1
rejected_private_count=1
source_agreement_score=1.0
```

Output file:

```text
outputs\cross_source_benchmark.json
```

## 14. Free Ingestion Pipeline (Task 3: local folder OR keyless web search)

End-to-end learning pipeline. The model stays local (`--local-files-only`); the
"search" source is either a local folder (no network) or **free keyless web
search** (needs network but NO API key / paid plan):
- `web` / `blog`: DuckDuckGo lite HTML (keyless).
- `github`: public GitHub Search API (unauthenticated, rate-limited).

Qwen extracts knowledge claims locally, cross-source verification filters them,
and an audit trail is written.

Local folder (offline):

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_ingestion_pipeline.py `
  --model-name Qwen/Qwen2.5-1.5B-Instruct --max-new-tokens 256 --local-files-only `
  --source-type local-folder --path data\sample_corpus `
  --output outputs\ingestion_audit.json
```

Free web search (keyless; needs network):

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_ingestion_pipeline.py `
  --model-name Qwen/Qwen2.5-1.5B-Instruct --max-new-tokens 256 --local-files-only `
  --source-type web --query "memory augmented small language model" `
  --engines web,github --max-results 3 --max-claims 4 `
  --output outputs\web_ingestion_audit.json
```

Expected (local `data\sample_corpus`): documents=5, claims~11, private claims
(password / api key) REJECTED, the lone weak rumor PENDING, spec claims ACTIVE.

```text
documents_processed=5
claims_extracted~11
rejected=2   (password, api key)
pending=1    (weak rumor, uncorroborated)
```

Expected (free web, query "memory augmented small language model"): documents~6
(3 web + 3 GitHub), claims~16, all ACTIVE, each tagged with its real source URL
(arxiv.org / github.com). Network failures for one engine are skipped, not fatal.

Add `--memory-store data\memory_store.jsonl` to load prior memory at start and
persist it at end (JSONL; re-ingesting known facts is idempotent via cross-source
merge). `MemoryStore.load_jsonl/save_jsonl` are in `src/memorypatch_lm/memory.py`.

Output files:

```text
outputs\ingestion_audit.json
outputs\web_ingestion_audit.json
data\memory_store.jsonl
```

## 15. Verified Compaction Demo (Task: "meditation" / scalability)

Cluster, summarize, and archive old active memories — but only if the
compaction passes the same behavioral verifier as a single-key update
(forgetting / regression / leakage). A compaction that would lose a correction
or resurrect a stale value is rejected. Deterministic by default (no LLM
needed); optionally use Qwen for the summarizer.

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_compaction_demo.py
```

Expected (two clusters compacted; stale-value compaction rejected;
`outdated_leakage` stays 0):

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

Output file:

```text
outputs\compaction_demo.json
```

## 16. Patch-Verification Benchmark (Task 6)

Measures the verifier itself: 10 crafted patches (valid + adversarial) with
known expected accept/reject outcomes are run through `PatchManager`, and the
script reports accept/reject/overall accuracy plus a per-invariant breakdown.
Pure Python, no LLM.

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_verification_benchmark.py
```

Expected (all cases classified correctly):

```text
accept_accuracy  : 1.000  (3/3)
reject_accuracy  : 1.000  (7/7)
overall_accuracy : 1.000  (10/10)
```

Cases cover: valid new fact, valid correction, gibberish value, placeholder
value, bulk delete, unsafe key, valid compaction, stale-value leakage,
gibberish summary, and forgetting-drop.

Output file:

```text
outputs\verification_benchmark.json
```

## 17. Canonicalization Tests (Task 5)

Verifies `canonicalize_key` on concrete cases (incl. noisy LLM-style keys) and
on its invariants (lowercase, valid segments, <=3 segments, no stopword
segments, idempotency, `is_canonical`). Pure Python, no LLM.

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_canonicalization_tests.py
```

Expected (all passing):

```text
cases passed : 12/12
invariant failures: 0
```

Output file:

```text
outputs\canonicalization_tests.json
```

## 18. RAG / Vector-Memory Comparison (Task 8)

Compares the verified `memorypatch` agent against naive memory (no verification):
`vector_memory` (TF-IDF cosine retrieval, append-only) and `simple_memory`
(append-only). Runs on the fixed-key 50-user benchmark, templated and adversarial.

```powershell
bash scripts/run_task8_compare.sh
```

Expected (measured 2026-07-11, 50 users, Levels 1-5):

```text
system                templated  adversarial  outdated_leakage
memorypatch          1.000       0.000        0
simple_memory        0.455       0.000        150
  vector_memory        0.455       0.000        100 (stale key resolutions)
```

Reading: the verified system holds accuracy at 1.0 with zero leakage, while naive
append/vector memory drops to 0.455; simple append has 150 stale key resolutions
and vector retrieval has 100. The vector strawman
ranks the stale "I live in X" sentence higher than the correction on downstream
queries (more shared surface tokens), so it returns the old city. The contribution
is verification + archive, not retrieval architecture.

Output files:

```text
outputs/task8/task8_templated_memorypatch_summary.json
outputs/task8/task8_templated_simple_memory_summary.json
outputs/task8/task8_templated_vector_memory_summary.json
outputs/task8/task8_adversarial_*.json
```

## 19. Scaled Open-World Honesty Matrix (Task 7)

Runs the full 8-cell honesty matrix for `open_world_llm` on the scaled open-world
datasets (50 and 200 users, templated and adversarial, guardrails on and off).
Each run loads Qwen once; the 200-user runs have 3,400 route turns each, so the
full matrix takes ~1-2 hours on the RTX 4050. Runs sequentially to fit the 6GB GPU.

```powershell
bash scripts/run_task7_matrix.sh
```

Datasets (already generated):

```text
data/openworld_50_templated.jsonl      (50 users, 850 route turns)
data/openworld_50_adversarial.jsonl
data/openworld_200_templated.jsonl     (200 users, 3,400 route turns)
data/openworld_200_adversarial.jsonl
```

To regenerate (optional):

```powershell
& $PY scripts\generate_benchmark.py --users 200 --levels 6 --variant templated   --output data\openworld_200_templated.jsonl
& $PY scripts\generate_benchmark.py --users 200 --levels 6 --variant adversarial --output data\openworld_200_adversarial.jsonl
```

Output files in `outputs/task7/`:

```text
task7_50_templated_guard_summary.json
task7_50_templated_noguard_summary.json
task7_50_adversarial_guard_summary.json
task7_50_adversarial_noguard_summary.json
task7_200_templated_guard_summary.json
task7_200_templated_noguard_summary.json
task7_200_adversarial_guard_summary.json
task7_200_adversarial_noguard_summary.json
matrix.log
```
