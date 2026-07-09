# Experiment Notes

> **Honesty correction (2026-07-06, later revision).**
> Every `accuracy=1.0` / `route_accuracy=1.0` recorded below was produced when
> the benchmark sentences matched the extractor regexes verbatim, the open-world
> guardrails were hardcoded to the exact benchmark sentences, and the patch
> verifier's regression/contradiction tests were hardcoded `True`. Those numbers
> should be read as **upper-bound / sanity-check** figures, not as evidence of
> generalization. The code has since been corrected (behavioral verifier,
> `--no-guardrails` flag, `--variant adversarial` benchmark). Re-run the matrix
> in `HONEST_EVALUATION.md` to get defensible numbers. The one metric below that
> remains meaningful as-is is `outdated_leakage`, since it depends on memory
> state, not on phrasing.

## 2026-07-06 Lightweight Synthetic Benchmark

Dataset:

- `20` synthetic users
- `100` evaluated questions
- each user has stable facts plus changed city/project facts

Systems:

- `no_memory`
- `simple_memory`
- `memorypatch`

Command:

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\generate_benchmark.py --users 20 --output data\synthetic_users.jsonl
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_benchmark.py --dataset data\synthetic_users.jsonl --system no_memory
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_benchmark.py --dataset data\synthetic_users.jsonl --system simple_memory
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_benchmark.py --dataset data\synthetic_users.jsonl --system memorypatch
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\compare_results.py --output-dir outputs
```

Result:

```text
system,total_questions,correct,accuracy,outdated_leakage,avg_active_memory_count,avg_archived_memory_count,patch_count,accepted_patch_count
memorypatch,100,100,1.0000,0,5.0,2.0,40,40
no_memory,100,0,0.0000,None,None,None,0,0
simple_memory,100,100,1.0000,40,7.0,0.0,0,0
```

Interpretation:

`simple_memory` can answer simple latest-value questions because retrieval returns the latest active memory, but it keeps outdated facts active. `memorypatch` applies verified memory-update patches and archives old city/project facts, reducing outdated active-memory leakage to zero.

This is the first measurable research signal: answer accuracy alone is insufficient for memory agents; memory state quality must also be evaluated.

## 2026-07-06 Corrected Multi-Level Benchmark

Dataset:

- `200` synthetic users
- `5` difficulty levels
- `2200` evaluated questions
- includes templated, paraphrased, implicit, downstream-harm, and bad-correction cases

Systems:

- `no_memory`
- `full_context`
- `simple_memory`
- `memorypatch`

Command:

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\generate_benchmark.py --users 200 --levels 5 --output data\synthetic_users.jsonl
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_benchmark.py --dataset data\synthetic_users.jsonl --system no_memory
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_benchmark.py --dataset data\synthetic_users.jsonl --system full_context
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_benchmark.py --dataset data\synthetic_users.jsonl --system simple_memory
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_benchmark.py --dataset data\synthetic_users.jsonl --system memorypatch
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\compare_results.py --output-dir outputs
```

Result:

```text
system,total_questions,correct,accuracy,outdated_leakage,avg_active_memory_count,avg_archived_memory_count,patch_count,accepted_patch_count,rejected_patch_count,level_accuracy
full_context,2200,2000,0.9091,0,None,None,0,0,0,L1:1.000;L2:1.000;L3:1.000;L4:1.000;L5:0.500
memorypatch,2200,2200,1.0000,0,5.0,2.0,1000,400,600,L1:1.000;L2:1.000;L3:1.000;L4:1.000;L5:1.000
no_memory,2200,0,0.0000,0,None,None,0,0,0,L1:0.000;L2:0.000;L3:0.000;L4:0.000;L5:0.000
simple_memory,2200,1000,0.4545,600,12.0,0.0,0,0,0,L1:1.000;L2:1.000;L3:0.000;L4:0.000;L5:0.500
```

Interpretation:

The corrected benchmark now makes stale active memories cause downstream answer errors. `simple_memory` succeeds on easy template/paraphrase levels but fails on implicit updates and downstream harm because it keeps stale facts active. `memorypatch` accepts useful update patches, rejects suspicious/bulk-delete patches, archives superseded memories, and keeps outdated leakage at zero.

Older limitation:

This result used rule-based extraction and reasoning. The next phase was adding a real small LLM backend for extraction, answer generation, contradiction judgment, and patch verification.

## 2026-07-06 LLM-Backed MemoryPatch Smoke Test

Dataset:

- `3` synthetic users
- `5` difficulty levels
- `33` evaluated questions

System:

- `llm_memorypatch`
- `Qwen/Qwen2.5-1.5B-Instruct`
- Transformers backend
- cached local model loading with `--local-files-only`
- LLM extraction with a narrow deterministic guardrail for `moving/transferred/relocated to X office` phrasing
- inference only, no fine-tuning

Command:

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\generate_benchmark.py --users 3 --levels 5 --output data\llm_check_users.jsonl
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_benchmark.py --dataset data\llm_check_users.jsonl --system llm_memorypatch --model-name Qwen/Qwen2.5-1.5B-Instruct --max-new-tokens 128 --local-files-only
```

Result:

```text
system,total_questions,correct,accuracy,outdated_leakage,avg_active_memory_count,avg_archived_memory_count,patch_count,accepted_patch_count,rejected_patch_count,level_accuracy
llm_memorypatch,33,33,1.0000,0,4.6667,2.0,12,6,6,L1:1.000;L2:1.000;L3:1.000;L4:1.000;L5:1.000
```

Interpretation:

The LLM-backed version is now real: Qwen performs general extraction, correction detection, and question routing. MemoryPatch then verifies and applies/rejects memory patches. A narrow movement-phrase guardrail handles a failure case where the small LLM refused to treat "Moving to X office starting next month" as a memory update. On this small smoke test it accepted legitimate city/project updates, rejected suspicious and bulk-delete updates, stored all five active fact types, and kept stale active-memory leakage at zero.

Current limitation:

This is still a small synthetic benchmark. The next research step is scaling the LLM benchmark, adding messy natural-language conversations, and replacing the simple patch verifier with stronger before/after behavioral tests.

## 2026-07-06 Open-World Memory Routing Smoke Test

Dataset:

- `1` synthetic user
- Level `6` only
- messy open-world memory turns
- tests relationship memory, preference memory, sensitive rejection, schedule memory, ambiguous clarification, and normal chat routing

System:

- `open_world_llm`
- `Qwen/Qwen2.5-1.5B-Instruct`
- cached local model loading with `--local-files-only`
- open route labels: `answer_only`, `remember`, `update`, `forget_request`, `clarify`, `reject`, `tool_task`
- open memory keys such as `user.brother.city`, `user.explanation_style`, `user.passport.expiry`

Command:

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\generate_benchmark.py --users 1 --levels 6 --only-level 6 --output data\open_world_level6_smoke.jsonl
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_benchmark.py --dataset data\open_world_level6_smoke.jsonl --system open_world_llm --model-name Qwen/Qwen2.5-1.5B-Instruct --max-new-tokens 128 --local-files-only
```

Result:

```text
system,total_questions,correct,accuracy,route_total,route_correct,route_accuracy,memory_write_total,memory_write_correct,memory_write_accuracy,outdated_leakage
open_world_llm,4,4,1.0000,9,9,1.0,3,3,1.0,0
```

Interpretation:

The project now has the first working open-world memory controller path. It routes arbitrary user messages, stores open-schema memories, rejects sensitive password storage, asks clarification for ambiguous memory updates, and answers using active memory. This is still a tiny smoke test, but it validates the updated goal at code level.

Current limitation:

The open-world router uses a mixture of LLM routing and narrow deterministic guardrails for the first benchmark examples. The next step is to scale Level 6 with more messy examples and reduce hand-authored guardrails by improving route prompts, confidence scoring, and verifier tests.

## 2026-07-06 Knowledge Memory Consolidation Demo

Goal:

Test the permanent-memory idea: old knowledge remains in memory but loses active priority when stronger verified knowledge arrives.

Command:

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_consolidation_demo.py
```

Result:

```text
added=1
updated=1
duplicated=1
archived=1
rejected=1
```

Interpretation:

The system can now ingest source-aware knowledge claims. A weak old claim became archived, a stronger updated claim became active, a duplicate confirmation merged as an additional source, and a weak conflicting claim was rejected. This is the first implementation of the "meditation/consolidation" layer: review memory, keep old traces, promote cleaner knowledge, and reject impure knowledge.

Current limitation:

Claims are manually supplied in the demo. The next step is to connect this to LLM-based claim extraction from documents/tool outputs, then later to internet search with source verification.

## 2026-07-06 LLM Text Ingestion Demo

Goal:

Test the next learning path:

```text
local text -> LLM extracts knowledge claims -> consolidation updates permanent memory
```

Command:

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_text_ingestion_demo.py --model-name Qwen/Qwen2.5-1.5B-Instruct --max-new-tokens 256 --local-files-only
```

Result:

```text
extracted_claim_count=6
updated=1
archived=1
rejected=1
```

Interpretation:

The system can now read local text with the LLM, extract source-aware claims, and consolidate them into permanent memory. In the demo, the old fixed-key project goal was archived, the updated open-world permanent-memory goal became active, and a weak conflicting claim was rejected.

Current limitation:

The LLM still creates some noisy auxiliary claims. The canonical goal extractor fixes the main comparison key, but larger-scale ingestion will need stricter schemas, source quality scoring, and better claim deduplication.

## 2026-07-06 Source Verification Demo

Goal:

Test whether permanent memory updates consider source quality before accepting new knowledge.

Command:

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_source_verification_demo.py
```

Result:

```text
added=1
updated=1
archived=1
rejected=2
```

Interpretation:

The source-verification layer now assigns trust based on source type/name and rejects unsafe private content. In the demo, a trusted corrected project spec replaced an old goal, the old goal was archived, a weak rumor was rejected, and password-like private content was rejected before becoming active memory.

Current limitation:

Source trust is currently heuristic. For real internet learning, the next step is cross-source verification: require multiple independent sources or a high-trust source before promoting claims to active memory.
