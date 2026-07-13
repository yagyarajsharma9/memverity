# Honest Evaluation Guide

Last updated: 2026-07-14

This file exists because the early benchmark numbers (`accuracy=1.0`,
`route_accuracy=1.0`) looked stronger than they actually were. This document
explains why, what was fixed, and how to produce numbers you can defend.

## Live provider and MCP rules

- Record the exact provider model ID from every response, not only the CLI
  argument. Abort a single-model run if an auxiliary model appears.
- Give matched conditions the same current messages and session boundaries.
- Report MCP tool-execution failures as end-to-end failures; do not silently
  replace missing model writes with direct controller calls.
- Preserve per-turn records, provider usage, and memory snapshots while deleting
  temporary credentials, configuration, and runtime stores.
- A no-memory system with zero stale leakage is not safer if it remembered
  nothing. Report answer and write accuracy beside leakage.
- Provider-reported nominal cost is not proof of billing, even when the selected
  route contains `:free`.

## The problem with the original 1.0 metrics

Three things were quietly coupled to each other:

1. **The benchmark generator emitted the exact sentences the extractor regexes
   matched.** `generate_benchmark.py` produced `"My name is X."`; `extractors.py`
   matched `\bmy name is ...`. So `accuracy=1.0` was true *by construction*, not
   because anything generalized.

2. **The "open-world" guardrails were hardcoded to the benchmark's literal
   sentences.** For example `llm_backend.py` matched the regex
   `\bI hate long explanations unless I ask for detail\b`, which is the Level-6
   turn verbatim. `route_accuracy=1.0` largely measured whether hand-written
   rules matched the sentences they were written for — the LLM was barely
   involved on the passing cases.

3. **The patch verifier was theater.** `regression_test` and
   `contradiction_test` were hardcoded `True`, and the "suspicious values" set
   contained `"asdfghjkl"` — which is exactly the planted Level-5 bad value.
   "Rejecting the bad patch" was a string match against a value we planted.

Net effect: the headline metrics measured "did my rules match the sentences I
wrote for them," which is close to a tautology.

## What was fixed

- **`patches.py` — real before/after verification.** The verifier now clones the
  store, applies the patch on the clone, and checks genuine invariants:
  - `target_test`: the target key now returns the new value.
  - `regression_test`: no *other* key's active answer changed.
  - `forgetting_test`: no previously-known key silently disappeared.
  It also rejects gibberish via a general keyboard-mash heuristic (long
  consonant runs / very low vowel ratio) instead of a hardcoded string.

- **Guardrails can be turned off.** `LLMConfig.use_guardrails` /
  `LLMAnalyzer(use_guardrails=...)` gate every deterministic guardrail. Run with
  `--no-guardrails` to measure the **LLM alone**.

- **Adversarial benchmark variant.** `generate_benchmark.py --variant
  adversarial` keeps the same facts but paraphrases them so they do NOT match
  the regexes/guardrails. This is the real generalization test.

- **Generic open-world retrieval.** `OpenWorldMemVerityAgent._answer` no longer
  hardcodes `brother`/`explanation_style`/`expires`. It uses token-overlap
  retrieval over active memory, which generalizes to unseen keys.

## How to produce defensible numbers

Run the four cells of the honesty matrix and report **all four**, not just the
best one. The interesting result is the *gap* between them.

```
                | templated data        | adversarial data
----------------+-----------------------+------------------------
guardrails ON   | easy baseline (~1.0)  | guardrail-assisted
guardrails OFF  | LLM on easy phrasing  | LLM true generalization  <-- the honest headline
```

Rule-based systems (`memverity`) do not use the LLM, so `--no-guardrails` does
not change them; run the adversarial variant to see them drop. The LLM systems
(`llm_memverity`, `open_world_llm`) are where the four cells differ.

### Commands

```powershell
# Two datasets: easy (templated) and honest (adversarial)
python scripts\generate_benchmark.py --users 50 --levels 5 --variant templated   --output data\templated_users.jsonl
python scripts\generate_benchmark.py --users 50 --levels 5 --variant adversarial --output data\adversarial_users.jsonl

# Rule baseline on both (no LLM, so guardrail flag is irrelevant)
python scripts\run_benchmark.py --dataset data\templated_users.jsonl   --system memverity --output-dir outputs\templated
python scripts\run_benchmark.py --dataset data\adversarial_users.jsonl --system memverity --output-dir outputs\adversarial

# LLM system, honesty matrix (small user count because inference is slow)
python scripts\generate_benchmark.py --users 5 --levels 5 --variant templated   --output data\llm_templated.jsonl
python scripts\generate_benchmark.py --users 5 --levels 5 --variant adversarial --output data\llm_adversarial.jsonl

python scripts\run_benchmark.py --dataset data\llm_templated.jsonl   --system llm_memverity --model-name Qwen/Qwen2.5-1.5B-Instruct --max-new-tokens 128 --local-files-only --output-dir outputs\llm_templated_guard
python scripts\run_benchmark.py --dataset data\llm_templated.jsonl   --system llm_memverity --model-name Qwen/Qwen2.5-1.5B-Instruct --max-new-tokens 128 --local-files-only --no-guardrails --output-dir outputs\llm_templated_noguard
python scripts\run_benchmark.py --dataset data\llm_adversarial.jsonl --system llm_memverity --model-name Qwen/Qwen2.5-1.5B-Instruct --max-new-tokens 128 --local-files-only --output-dir outputs\llm_adv_guard
python scripts\run_benchmark.py --dataset data\llm_adversarial.jsonl --system llm_memverity --model-name Qwen/Qwen2.5-1.5B-Instruct --max-new-tokens 128 --local-files-only --no-guardrails --output-dir outputs\llm_adv_noguard
```

## How to read the outcome

- If **adversarial + guardrails-off** stays high (say > 0.8), you have a real
  result: the LLM genuinely extracts and routes memory. Report that number as
  the headline.
- If it drops a lot (say to 0.4), that is *also* a real and publishable result:
  "a frozen 1.5B model is not reliable enough alone; the verified-patch layer and
  targeted guardrails are what make it safe." That honest story is stronger than
  a rigged 1.0.
- Either way, `outdated_leakage` should stay near 0 for `memverity`. That
  metric is the actual contribution and does not depend on the phrasing tricks.

## Measured Results (run 2026-07-09, Qwen2.5-1.5B-Instruct, RTX 4050)

Four-cell honesty matrix actually executed. Outputs in `outputs/templated`,
`outputs/adversarial`, `outputs/llm_templated_guard`, `outputs/llm_templated_noguard`,
`outputs/llm_adv_guard`, `outputs/llm_adv_noguard`.

Rule baseline (`memverity`, no LLM; guardrail flag irrelevant):

```
                 | templated | adversarial
-----------------+-----------+------------
memverity      | 1.0       | 0.0
outdated_leakage | 0         | 0
```

LLM system (`llm_memverity`, Qwen2.5-1.5B-Instruct) — 5-user smoke (55 q):

```
                 | templated | adversarial
-----------------+-----------+------------
guardrails ON    | 1.0       | 1.0
guardrails OFF   | 1.0       | 1.0
outdated_leakage | 0         | 0
```

LLM system — **20-user scaled run (220 q)**, the defensible headline:

```
                 | templated | adversarial
-----------------+-----------+------------
guardrails ON    | 1.0       | 0.982
guardrails OFF   | 0.964     | 0.982   <-- honest headline
outdated_leakage | 0         | 0
```

By level (20-user, guardrails OFF, adversarial): L1 0.967, L2 1.0, L3 0.90,
L4 1.0, L5 1.0. Implicit-update facts (L3) and some adversarial name phrasings
(L1) are the weak spots; everything else is at ceiling.

### Reading

- The **rule baseline collapses 1.0 -> 0.0** on adversarial phrasing. This is the
  cautionary result: regex/guardrail-based memory does NOT generalize. The
  `outdated_leakage=0` contribution holds in both variants, independent of phrasing.
- The **LLM system's honest headline is 0.982** (adversarial + guardrails-off, 20
  users), not a fake 1.0. So Qwen2.5-1.5B genuinely extracts and routes memory.
- **Guardrails matter on templated implicit facts** (templated: 1.0 ON vs 0.964 OFF,
  the gap is entirely level-3 "implicit update" turns like "Moving to X office"). On
  adversarial data the LLM alone already reaches 0.982 with or without guardrails,
  because adversarial phrasings dodge the regexes anyway. This quantifies the
  verification/guardrail layer's real contribution (~3.6 pts on cued phrasing).
- `outdated_leakage` is 0 in every LLM cell. That is the actual contribution and
  does not depend on the phrasing tricks.
- Earlier 5-user run showed 1.0 everywhere; scaling to 20 users exposed the real
  ~0.96-0.98 ceiling and the level-3 weakness. Always report the 20-user numbers.

### Open-world routing guardrail experiment (2026-07-09)

The literal guardrails in `llm_backend.py::_open_world_guardrail` for "my brother
lives in X", "I hate long explanations unless I ask for detail", and "remind me my
X expires in Y" were benchmark-shaped (they matched the exact Level-6 turns). They
were removed so the guardrails-off headline is interpretable. Re-running the Level-6
smoke with a FAIR evaluator (remember≈update; memory-write checked by stored VALUE,
not exact key string) gives:

```
                 | guardrails ON | guardrails OFF
-----------------+---------------+---------------
route_accuracy   | 0.89          | 0.67
memory_write_acc | 0.67          | 0.67
answer_accuracy  | 0.75          | 0.50
```

Reading: the LLM genuinely stores the brother-city and passport-expiry facts (value
present and correctly retrieved), but it does NOT recognize the oddly-phrased
preference sentence "I hate long explanations unless I ask for detail" as
memory-worthy without the literal rule — that turn is a real miss, not a metric
artifact. So the old `route_accuracy=1.0` was carried by the hardcoded rules. The
fair metric exposes the true LLM routing capability (~0.67–0.89 on this tiny 1-user
smoke). Scale before quoting.

## Does this project require model training / fine-tuning?

**No.** The contribution is the memory-control system (verified patches,
archive-don't-delete, leakage metric), which is model-independent. A frozen
instruct model is sufficient to demonstrate every claim. LoRA/fine-tuning is an
*optional* later experiment ("can a small tuned model replace the guardrails?"),
and it only becomes meaningful once the guardrails-off baseline above exists to
compare against. Do not train before you have that baseline.
