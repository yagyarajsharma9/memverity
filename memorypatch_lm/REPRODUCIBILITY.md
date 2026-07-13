# Reproducibility

This document identifies which results are deterministic, which require a local
model, and which recorded artifacts support the paper.

## Environment

Recorded model runs used:

- Windows 11;
- Python 3.11 in a Conda environment;
- RTX 4050 Laptop GPU with 6 GB VRAM;
- Qwen/Qwen2.5-1.5B-Instruct loaded from the local Hugging Face cache;
- Transformers and Accelerate;
- one cross-model run through a llama.cpp OpenAI-compatible endpoint using a
  Mythos Nano 3B Q5_K_M GGUF file.

The core deterministic checks run on Python 3.10+ without a GPU or model weights.

## Deterministic validation

```bash
python -m unittest discover -s tests -v
python scripts/run_verification_benchmark.py
python scripts/run_canonicalization_tests.py
python scripts/run_cross_source_benchmark.py
python scripts/run_compaction_demo.py
```

Expected results:

| Check | Expected |
|---|---:|
| Regression tests | 4/4 |
| Patch verifier | 10/10 |
| Canonicalization | 12/12 |
| Cross-source crafted classification | all pass |
| Compaction accepted clusters | 2 |
| Compaction stale-summary safety probe | rejected |

## Task 8: verified versus append memory

Run all deterministic cells:

```bash
bash scripts/run_task8_compare.sh
```

Or run the systems individually with `scripts/run_benchmark.py`. The authoritative
templated summaries are:

- `outputs/task8/task8_templated_memverity_summary.json`;
- `outputs/task8/task8_templated_simple_memory_summary.json`;
- `outputs/task8/task8_templated_vector_memory_summary.json`.

Expected answer accuracy/leakage pairs are `1.000/0`, `0.455/150`, and
`0.455/100`, respectively.

## Fixed-schema LLM evaluation

```bash
python scripts/run_benchmark.py \
  --dataset data/llm_adversarial20.jsonl \
  --system llm_memverity \
  --model-name Qwen/Qwen2.5-1.5B-Instruct \
  --max-new-tokens 128 \
  --local-files-only \
  --no-guardrails \
  --output-dir outputs/llm_adv20_noguard
```

The recorded guardrails-off fixed-schema adversarial accuracy is 0.982. This is
not the open-world headline.

## Open-world matrix

```bash
bash scripts/run_task7_matrix.sh
```

The authoritative baseline files are named `task7_50_adversarial_*` and
`task7_200_adversarial_*`. A prompt-exemplar experiment abbreviated as
`task7_50_adv_*` was reverted because it regressed the model-only condition;
those obsolete outputs were removed in v0.3.0.

## Realistic-style conversations

```bash
python scripts/run_real_eval.py \
  --backend transformers \
  --model-name Qwen/Qwen2.5-1.5B-Instruct \
  --max-new-tokens 128 \
  --local-files-only \
  --output outputs/realstyle_eval.json
```

The dataset contains 10 author-constructed conversations and no human-subject
data. The script runs every turn through the actual agent and reports guardrails
on and off separately.

## Live Hy3 through MemVerity MCP

Install the MCP extra and authenticate Claude Code, then run:

```powershell
.venv\Scripts\python.exe scripts\run_hy3_mcp_eval.py
```

The runner requests `tencent/hy3:free`, pins every Claude Code model tier to
that identifier, and aborts if provider metadata contains another model. It
uses the 10 handcrafted conversations as eight fresh-session phases and runs
matched MCP and no-memory conditions. Temporary MCP configuration and memory
stores are deleted automatically. Results are stored in
`outputs/hy3_live/hy3_mcp_evaluation.json` and summarized in
`outputs/hy3_live/HY3_LIVE_EVALUATION.md`.

## Output interpretation

- `*_summary.json` files contain aggregate metrics.
- `*_details.json` files contain per-turn records, events, and final memories.
- Random UUIDs and timestamps in detail files may differ across reruns even when
  aggregate metrics are identical.
- `outdated_leakage=0` does not imply high answer accuracy.
- Exact normalized answer scoring may reject semantically equivalent responses.

## Provenance and integrity

`STATUS.md` is the authoritative result ledger. `HONEST_EVALUATION.md` records
the earlier evaluation leakage incident and the rules introduced in response.
Historical handoff/specification files are retained for auditability but are not
the source of current claims.

`ARTIFACTS.sha256` records checksums for the datasets, aggregate result files,
figures, and benchmark evidence used in the release. Regenerate it after an intentional
artifact change:

```bash
python scripts/generate_artifact_manifest.py
python scripts/generate_artifact_manifest.py --check
```
