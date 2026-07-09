# MemoryPatch-LM

Open-world verified memory control for small language-model agents.

This project has rule-based baselines plus an LLM-backed MemoryPatch agent using `Qwen/Qwen2.5-1.5B-Instruct` through Transformers. Heavy LoRA training is not active yet; current experiments are inference-only.

## Updated Goal

Build an open-world memory controller around a small LLM.

The user may ask anything. MemoryPatch-LM should not assume fixed prompts or fixed questions. It should decide:

- whether the message is normal chat,
- whether something should be remembered,
- whether the memory is new, duplicate, correction, contradiction, or dangerous,
- whether to store, update, reject, archive, or ask clarification,
- how to answer using current active memory without leaking outdated memory.

In simple words:

```text
small LLM + memory decision layer + verified patch system = safer local assistant memory
```

The system should:

- remembers important facts,
- updates outdated facts,
- detects corrections,
- proposes patches,
- verifies patches before applying them,
- avoids repeated mistakes,
- answers normal non-memory questions without forcing them into memory,
- handles open-ended user statements beyond fixed keys,
- can later use a local quantized LLM and LoRA patches.

The current fixed-key benchmark is only Phase 1. It proves the memory-patch mechanism is measurable. The research goal is to move from fixed keys to open memory schemas and messy real conversations.

## Quick Start

Use the existing conda environment:

```powershell
cd C:\Users\yagya\OneDrive\Desktop\LLM_research\memorypatch_lm
```

Generate a synthetic benchmark:

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\generate_benchmark.py --users 50 --levels 5 --output data\synthetic_users.jsonl
```

Run lightweight baselines:

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_benchmark.py --dataset data\synthetic_users.jsonl --system no_memory
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_benchmark.py --dataset data\synthetic_users.jsonl --system simple_memory
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_benchmark.py --dataset data\synthetic_users.jsonl --system memorypatch
```

Run the cached LLM-backed agent:

```powershell
& "C:\Users\yagya\.conda\envs\ad_research\python.exe" scripts\run_benchmark.py --dataset data\llm_check_users.jsonl --system llm_memorypatch --model-name Qwen/Qwen2.5-1.5B-Instruct --max-new-tokens 128 --local-files-only
```

Results are written to `outputs/`.

## Evaluation Honesty (read this before trusting any 1.0)

Earlier versions reported `accuracy=1.0` and `route_accuracy=1.0`. Those numbers
were inflated: the benchmark sentences matched the extractor regexes word-for-word,
the "open-world" guardrails were hardcoded to the exact benchmark sentences, and
the patch verifier's regression/contradiction checks were hardcoded `True`.

This has been corrected. See **[HONEST_EVALUATION.md](HONEST_EVALUATION.md)** for
the full explanation and the command matrix. In short:

- The patch verifier now runs real before/after simulation on a cloned store.
- Guardrails can be disabled with `--no-guardrails` to measure the LLM alone.
- `generate_benchmark.py --variant adversarial` paraphrases the facts so they
  dodge the regexes/guardrails — the honest generalization test.
- Report the **adversarial + guardrails-off** number as the headline. A credible
  0.7 there is worth more than a rigged 1.0.

## Does this project require training / fine-tuning?

**No.** The contribution is the memory-control layer (verified patches,
archive-don't-delete, `outdated_leakage` metric), which is model-independent. A
frozen Qwen2.5-1.5B-Instruct is enough to demonstrate every claim. LoRA/fine-tuning
is an optional Phase-3 experiment and only makes sense *after* you have an honest
guardrails-off baseline to compare against.

## Current Status

- Rule baselines work.
- LLM-backed MemoryPatch mode works with cached Qwen2.5-1.5B-Instruct.
- Patch accept/reject, memory archiving, and stale-leakage metrics are implemented.
- Patch verification is now behavioral (before/after invariants on a cloned store),
  not hardcoded booleans.
- Deterministic guardrails still exist but are now optional (`--no-guardrails`) and
  must be reported separately from LLM-only performance.
- The benchmark now has a `templated` (easy) and an `adversarial` (honest) variant.
- Current benchmark is still narrow and synthetic; the next goal is scaling the
  adversarial open-world set.
- 4-bit mode needs `bitsandbytes`; the current environment does not have it installed.
- Fine-tuning/LoRA training is not implemented yet (and is not required — see above).
