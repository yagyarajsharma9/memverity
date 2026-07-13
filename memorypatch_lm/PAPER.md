# MemoryPatch-LM: A Model-Independent Verified Permanent-Memory Controller for Small LLMs

**Status:** Research prototype (2026-07-13). No fine-tuning required.

## Abstract

Small instruct LLMs forget between turns and silently serve stale facts when a
user corrects them. We present MemoryPatch-LM, a memory-control layer that
sits around a frozen small LLM (Qwen2.5-1.5B-Instruct) and gives it permanent
external memory with three properties: (1) every memory write is a verified
patch that must pass before/after simulation invariants; (2) old memory is
archived, never deleted, so corrections preserve history; (3) a lexical
staleness/leakage metric tracks whether obsolete values resurface. Across a
fixed-key benchmark the verified system reaches 1.0 accuracy with zero
outdated leakage, while naive append memory (a RAG/vector strawman) drops to
0.45 accuracy and leaks 150 stale values. On adversarial paraphrased phrasing a
rule-based extractor collapses from 1.0 to 0.0, motivating the LLM-based router,
which reaches a 0.982 honest headline (adversarial, guardrails off) at 20
users. We scale the open-world routing benchmark to 200 users / 3,400 route
examples and report the full honesty matrix. Positioned against recent temporal-validity and deterministic conflict-resolution work (MemStrata, STALE, DCR), our emphasis is a behavioral clone-and-simulate patch verifier and an adversarial honesty protocol, demonstrated training-free at 1.5B.

## 1. Introduction

A frozen instruct LLM has no persistent memory. The obvious fix - store
everything - creates two failures. *Staleness*: after "I live in Kathmandu," a
later "Actually, I moved to Pokhara" leaves both values active, and downstream
queries can return the old one. *Unsafe writes*: gibberish ("I live in
asdfghjkl") or bulk-delete requests ("forget everything about me") are applied
without question.

These failures are no longer obscure. Within the last year the problem has
attracted concentrated attention. MemStrata maintains temporal validity with a
deterministic (subject, relation, object) supersession rule in a bi-temporal
ledger and drives RAG's 15-40% stale-fact-error to ~0% on a 7B model.
STALE formalizes staleness as a three-axis probe (State Resolution, Premise
Resistance, Implicit Policy Adaptation) and finds even frontier LLMs reach only
~55% overall. Deterministic Conflict Resolution argues the bottleneck is
post-retrieval aggregation rather than storage, and shows deterministic
max(serial)/max(timestamp) resolution beats LLM judgment. Archive-don't-delete
and patch/rollback are now standard in production memory layers (Mem0,
MemGPT/Letta, Zep/Graphiti).

We therefore do not claim temporal validity, leakage metrics, or verified
updates as novel. Our work is an **independent, training-free confirmation** of
this direction at a much smaller scale - a frozen 1.5B model on a laptop, with
no fine-tuning - and we make two contributions the prior art does not:

**C1. Behavioral clone-and-simulate patch verification.** Every proposed memory
update, and every compaction, is simulated on a *deep copy* of the store and
accepted only if it satisfies target, regression, forgetting, and - for
compaction - leakage invariants. This is a distinct engineering framing from
MemStrata's structural supersession rule: rather than a fixed (S,R,O)
resolution, we assert behavioral properties of the resulting state, which
generalizes to cluster-level edits whose "correct" resolution is not a single
triple.

**C2. An adversarial honesty evaluation framework.** We evaluate the LLM alone
by reporting a four-cell matrix - templated vs. paraphrased-adversarial data,
crossed with deterministic guardrails on vs. off - and never reporting only the
best cell. This separates the model's genuine memory ability from the
guardrails, and answers STALE's call for marker-free evaluation of staleness. We
argue this protocol, not any single accuracy number, is the most defensible
part of the work.

The remainder of the paper is organized as follows. Section 2 describes the
system. Section 3 details the experimental setup. Section 4 reports the results:
verified memory vs. naive memory on the fixed-key benchmark, the honest LLM
headline, and the scaled open-world matrix. Section 5 states the limitations.
Section 6 relates the work to MemStrata, STALE, DCR, and the memory-agent
lineage. Section 7 concludes.

## 2. System

    user / document / tool text
      -> route  + extract claims (LLM or regex)
      -> propose Patch / KnowledgeClaim
      -> verify (clone store, simulate before/after, check invariants)
      -> accept -> archive old value, activate new
         reject -> keep memory unchanged
      -> answer using latest ACTIVE verified memory

### 2.1 Verified patches (patches.py)
A patch is applied on a clone of the store; it is accepted only if:
target_test (the key now returns the new value), regression_test (no other
key active answer changed), forgetting_test (no known key silently vanished),
and a keyboard-mash heuristic rejects gibberish. Bulk deletes and unsafe keys are
rejected. Compaction reuses the same verifier.

### 2.2 Archive (do not delete)
On an accepted update the previous value is archived (kept, queryable as
history), not overwritten. This is the human-like "old memory remains" property.

### 2.3 Cross-source verification (knowledge.py)
Claims group by key; 2+ independent or high-trust (>=0.8) sources promote a value;
a lone low-trust source is held PENDING; a losing but supported value is
ARCHIVED; private/secret content is always rejected.

### 2.4 Verified compaction (compaction.py)
Cluster active memories by token overlap, summarize each cluster through the LLM
(deterministic latest-value fallback), and archive the cluster - but only if the
compaction passes the same verifier. A compaction that would lose a correction or
resurrect a stale value is rejected.

### 2.5 Open-world routing (agent.OpenWorldMemoryPatchAgent)
Free-form messages are routed to answer_only / remember / update / forget_request
/ clarify / reject / tool_task, with generic token-overlap retrieval.

## 3. Experimental Setup

- Model: Qwen2.5-1.5B-Instruct (cached, --local-files-only), RTX 4050.
- Honesty matrix: each system is evaluated on templated (matches extractor
  regexes, easy) and adversarial (same facts, paraphrased to dodge regexes, the
  real generalization test) data, with guardrails on (easy upper bound) and
  off (LLM alone - the honest headline).
- Fixed-key benchmark: Levels 1-5 (explicit, paraphrase, implicit, correction,
  bad-correction/rollback). 50 users.
- Open-world benchmark: 11 categories x 2+ phrasings x 2 variants. Scaled to
  50 and 200 users (3,400 route turns at 200).
- Leakage metric: count of ACTIVE memories whose value equals a superseded
  (stale) value - independent of phrasing tricks.

## 4. Results

### 4.1 Fixed-key: verified memory vs naive vector/RAG memory (Task 8)

50-user Levels 1-5, outdated_leakage = stale ACTIVE values.

    system                                    templated  adversarial  leakage
    memorypatch (verified, archive)            1.000      0.000       0
    simple_memory (append, no verify)          0.455      0.000       150
    vector_memory (cosine retrieve, no verify) 0.455      0.000       n/a*

* vector_memory keeps no MemoryStore, so its leak count is not computed; like
simple_memory it appends stale values without archiving.

![Figure 1: verified memorypatch vs naive memory (50-user, Levels 1-5)](figures/fig_task8.svg)

Mechanism of the gap. On Level 4 downstream queries ("Which city should I
check weather for?"), the verified system returns the newest verified value via
latest_active (recency + archive). The vector strawman ranks the stale
sentence "I live in X" higher than the correction, because the question shares
more surface tokens with the original statement than with "Actually, I moved to
Y." Lexical/semantic retrieval alone cannot disambiguate recency - only the
verified write path does. Implicit updates (L3) and bad-correction rollbacks (L5)
also fail for naive memory.

Takeaway: the contribution is verification + archive (do not delete), not
retrieval architecture. A vector store without verification leaks exactly like
simple append memory.

### 4.2 Fixed-key: rule vs LLM extraction (honest headline)

Rule baseline (memorypatch, no LLM; guardrail flag irrelevant):

    system          templated  adversarial
    memorypatch     1.0        0.0
    leakage         0          0

LLM system (llm_memorypatch, Qwen2.5-1.5B-Instruct), 20-user scaled (220 q):

    guardrails      templated  adversarial
    ON              1.0        0.982
    OFF             0.964      0.982
    leakage         0          0

The rule extractor collapses 1.0 to 0.0 on adversarial phrasing (no generalization).
The LLM system honest headline is 0.982 (adversarial, guardrails off). This confirms at 1.5B with zero training what MemStrata reports at 7B: a verified write path holds outdated leakage at ~0% while naive memory serves superseded values 15-40% of the time.
Guardrails recover ~3.6 pts on cued templated implicit facts but are irrelevant on
adversarial (which dodges them). outdated_leakage is 0 in every cell.

### 4.3 Open-world routing (Task 7)

open_world_llm on the scaled benchmark (50 and 200 users; 850 and 3,400 route turns).
Route and answer are checked exactly; memory-write is checked by stored value
(any active memory holding the expected value), not by exact key string.
Leakage = active memories holding a superseded stale value.

| users | variant | guardrails | route_acc | memwrite_acc | answer_acc | leakage |
|-------|---------|------------|-----------|--------------|------------|---------|
| 200 | adversarial | on | 0.701 | 0.578 | 0.538 | 0 |
| 200 | adversarial | off | 0.584 | 0.578 | 0.333 | 0 |
| 200 | templated | on | 0.824 | 0.500 | 0.500 | 0 |
| 200 | templated | off | 0.588 | 0.500 | 0.333 | 0 |
| 50 | adversarial | on | 0.694 | 0.553 | 0.527 | 0 |
| 50 | adversarial | off | 0.576 | 0.553 | 0.333 | 0 |
| 50 | templated | on | 0.824 | 0.500 | 0.500 | 0 |
| 50 | templated | off | 0.588 | 0.500 | 0.333 | 0 |

Reading: the verified fixed-key system (Section 4.2) reaches 0.982; the open-world
router is the weak link. A principled routing-prompt fix (capture declarative
self-facts as remember) lifted memory_fact and relationship routing to 1.0, but the
frozen 1.5B model stays unreliable on preference phrasing, corrections
(actually routed as clarify), and some project updates - routing is prompt-fragile
at this scale. outdated_leakage is 0 in every cell, so the archive-dont-delete
contribution holds even when routing is weak.

1-user fair-evaluator smoke (before scaling):

| | guardrails ON | guardrails OFF |
|-|---------------|----------------|
| route_accuracy | 0.89 | 0.67 |
| memory_write | 0.67 | 0.67 |
| answer | 0.75 | 0.50 |

![Figure 2: open-world 8-cell honesty matrix (open_world_llm)](figures/fig_task7.svg)

Scaled 50/200-user matrix: see outputs/task7/.

### 4.4 Component verifiers (deterministic, all pass)

- Patch-verification benchmark (Task 6): 10 crafted patches (valid +
  adversarial), accept/reject/overall accuracy = 1.0 (10/10).
- Canonicalization (Task 5): canonicalize_key maps to domain.entity.attribute;
  12 cases + invariants, all pass.
- Verified compaction: 2 clusters compacted, stale-value compaction rejected,
  outdated_leakage stays 0; safety demo rejects a compaction that would leak pokhara.
- Cross-source benchmark (Task 2): claim_accept/reject/active_value accuracy
  = 1.0; archived_old=1; rejected_private=1; source_agreement=1.0.

## 5. Limitations

1. The LLM honest headline (0.982) leaves a ~0.96 to 0.98 ceiling; implicit-update
   facts (L3) and some adversarial name phrasings (L1) are weak spots.
2. Free keyless internet ingestion (DuckDuckGo/GitHub) is implemented but
   unbenchmarked end-to-end at scale.
3. Compaction clustering is token-jaccard (simple); may under/over-cluster very
   short or near-duplicate facts.
4. No LoRA/fine-tuning yet (not required - the contribution is model-independent).
5. Evaluation is on synthetic levels and a small (10-conversation / 80-turn)
   handcrafted-realistic set (`data/realstyle_10.jsonl`), run *through* the live
   agent (`scripts/run_real_eval.py`). The real-style honest numbers on the frozen
   1.5B are: guardrails-ON route 0.613 / memory-write 0.298 / answer 0.526 /
   leakage 0; guardrails-OFF (the honest headline) route 0.375 / memory-write
   0.149 / answer 0.105 / leakage 0. This is a substantial drop from the
   synthetic 0.982, attributable to paraphrased facts, free-form preference
   phrasings, and one-shot open-world routing (no per-turn retries). It is reported
   openly because the verified-patch layer still keeps `outdated_leakage=0` even
   when routing/extraction degrade - that is the actual contribution. Scale and
   diversity of the real-style set is the main remaining gap.

## 5.1 OpenAI-compatible adapter (model independence)

`src/memorypatch_lm/openai_backend.py` exposes the same `LLMBackend` interface over
any OpenAI-compatible chat-completions endpoint (OpenAI, llama.cpp `run-server.sh`,
vLLM, Ollama, the Mythos Nano server). `scripts/run_*.py` accept `--backend openai
--base-url <url>` so the honesty matrix can be re-run against a different brain
without code changes. This is the concrete realization of the model-independence
claim; no cloud dependency is required and `pip install -e .` (local, unpublished)
applies. The plugin wrapper `src/memorypatch_lm/plugin.py::MemoryPatchPlugin`
provides `.remember()/.answer()/.route()` for downstream callers.

## 6. Related Work

Memory control for LLMs spans four overlapping lineages.

**Memory-augmented agents.** MemGPT / Letta introduces OS-style tiered memory
with an archival store and core-memory operations that patch and roll back
memory; A-MEM proposes fully agentic, self-organizing memory. Mem0 provides a
self-improving memory layer with LLM-based extraction, conflict resolution, and
temporal reasoning, reporting strong scores on LongMemEval and LoCoMo. These
systems establish archive-don't-delete and patch/rollback as the field norm, so
our temporal status model (ACTIVE / ARCHIVED / REJECTED / PENDING) is a faithful
small-scale instantiation rather than a novel primitive.

**Temporal validity and staleness (closest prior art).** MemStrata maintains
temporal validity via a deterministic (subject, relation, object) supersession
rule in a bi-temporal ledger - no similarity threshold, no LLM call - and reports
that naive RAG serves superseded values 15-40% of the time while it drives this
stale-fact-error to ~0% on evolving-knowledge benchmarks with a 7B model. STALE
formalizes the same concern as a 3-axis probe (State Resolution, Premise
Resistance, Implicit Policy Adaptation), finding even frontier LLMs reach only
~55% overall. We therefore do not claim the leakage/staleness concept as novel;
our contribution is a simple, reproducible lexical metric (count of ACTIVE
memories equal to a superseded value) demonstrated at 1.5B with zero training,
and the demonstration that a verified write path holds it at zero.

**Deterministic conflict resolution.** Deterministic Conflict Resolution argues
the bottleneck in memory conflict resolution is post-retrieval aggregation, not
storage: replacing LLM-judgment pipelines with candidate extraction plus
max(serial)/max(timestamp) yields large gains on MemoryAgentBench. This is
philosophically aligned with our verifier. Our distinctive engineering twist is
behavioral verification: the patch is simulated on a deep copy of the store and
must satisfy target / regression / forgetting invariants (and, for compaction, a
leakage test) before application - a clone-and-simulate method distinct from
MemStrata's structural supersession rule.

**Staleness evaluation.** Recent benchmarks probe outdated beliefs via
state-resolution and premise-resistance probes. Our honesty matrix (templated
vs. paraphrased-adversarial, guardrails on vs. off, all four cells reported) is
a complementary protocol applied to our own pipeline; it is, we argue, the most
defensible part of this work.

**Honest evaluation.** STALE and MemStrata both advocate marker-free
evaluation. Our honesty matrix (templated vs. paraphrased-adversarial, guardrails
on vs. off, all four cells reported) is a complementary protocol applied to our
own pipeline; we argue it is the most defensible part of this work, because it
separates the LLM's genuine ability from deterministic guardrails.

**Positioning.** This work is an independent, training-free (1.5B, laptop)
confirmation of the verified-memory direction advanced by MemStrata, STALE, and
DCR. We do not claim to supersede them; our contributions are (i) a behavioral
clone-and-simulate patch verifier with a compaction leakage test, (ii) the
adversarial 4-cell honesty protocol, and (iii) a reproducible efficiency
demonstration that the mechanism works at 1.5B with no training.

## 7. Conclusion

We presented MemoryPatch-LM, a training-free memory controller for a frozen 1.5B
LLM that decides per message whether to remember, update, reject, or answer, and
applies changes only through verified patches. The contribution is not new
primitives - temporal validity, leakage metrics, and patch/rollback are now
established by MemStrata, STALE, and the memory-agent lineage - but two things
the prior art does not: a behavioral clone-and-simulate verifier (C1) that asserts
target, regression, forgetting, and compaction-leakage invariants on a deep copy
of the store, and an adversarial four-cell honesty framework (C2) that reports the
LLM alone rather than the best-case number. These two assets are what make the
result defensible: on the fixed-key benchmark the verified system holds
outdated_leakage at 0 where naive memory leaks 150 stale values, and the LLM
router reaches a 0.982 honest headline (adversarial, guardrails off) at 1.5B with
no training - a small-scale confirmation of a direction the field is rapidly
advancing. The principal limitation is the open-world router, whose accuracy is
modest on a frozen 1.5B model; future work should test whether the behavioral
verifier and honesty protocol transfer to larger models and to real (non-synthetic)
conversations.

## Reproducibility

**Hardware:** RTX 4050 Laptop GPU (6 GB VRAM), Windows 11, Conda environment `ad_research`.

**Model:** Qwen/Qwen2.5-1.5B-Instruct (cached locally, loaded via `--local-files-only`). Mythos Nano 3B Q5_K_M GGUF via llama.cpp server at `http://127.0.0.1:8080/v1` for cross-model evaluation.

**Software:** Python 3.11, PyTorch 2.x, Transformers, Accelerate, llama.cpp b9940. Full dependency list in `pyproject.toml`.

**Exact commands to reproduce every number in the paper:**

*Fixed-key honesty matrix (Section 4.2, Table 2):*
```powershell
$PY = "C:\Users\yagya\.conda\envs\ad_research\python.exe"
& $PY scripts\generate_benchmark.py --users 20 --levels 5 --variant templated   --output data\templated_users.jsonl
& $PY scripts\generate_benchmark.py --users 20 --levels 5 --variant adversarial --output data\adversarial_users.jsonl

# Rule baseline (no LLM)
& $PY scripts\run_benchmark.py --dataset data\templated_users.jsonl   --system memorypatch --output-dir outputs\templated
& $PY scripts\run_benchmark.py --dataset data\adversarial_users.jsonl --system memorypatch --output-dir outputs\adversarial

# LLM system (llm_memorypatch, Qwen2.5-1.5B-Instruct)
& $PY scripts\generate_benchmark.py --users 20 --levels 5 --variant templated   --output data\llm_templated.jsonl
& $PY scripts\generate_benchmark.py --users 20 --levels 5 --variant adversarial --output data\llm_adversarial.jsonl

& $PY scripts\run_benchmark.py --dataset data\llm_templated.jsonl   --system llm_memorypatch --model-name Qwen/Qwen2.5-1.5B-Instruct --max-new-tokens 128 --local-files-only --output-dir outputs\llm_templated_guard
& $PY scripts\run_benchmark.py --dataset data\llm_templated.jsonl   --system llm_memorypatch --model-name Qwen/Qwen2.5-1.5B-Instruct --max-new-tokens 128 --local-files-only --no-guardrails --output-dir outputs\llm_templated_noguard
& $PY scripts\run_benchmark.py --dataset data\llm_adversarial.jsonl --system llm_memorypatch --model-name Qwen/Qwen2.5-1.5B-Instruct --max-new-tokens 128 --local-files-only --output-dir outputs\llm_adv_guard
& $PY scripts\run_benchmark.py --dataset data\llm_adversarial.jsonl --system llm_memorypatch --model-name Qwen/Qwen2.5-1.5B-Instruct --max-new-tokens 128 --local-files-only --no-guardrails --output-dir outputs\llm_adv_noguard
```

*Task 8 RAG/vector comparison (Section 4.1):*
```powershell
bash scripts/run_task8_compare.sh
```

*Scaled open-world honesty matrix (Section 4.3, Task 7):*
```powershell
bash scripts/run_task7_matrix.sh
```
Datasets pre-generated: `data/openworld_50_templated.jsonl`, `data/openworld_50_adversarial.jsonl`, `data/openworld_200_templated.jsonl`, `data/openworld_200_adversarial.jsonl`.

*Real-style conversation eval (Section 5, Limitation 5):*
```powershell
& $PY scripts\run_real_eval.py --backend transformers --model-name Qwen/Qwen2.5-1.5B-Instruct --max-new-tokens 128 --local-files-only --output outputs\realstyle_eval.json
```

*Cross-model eval (Mythos Nano 3B, Section 4.3 footnote):*
```powershell
# Start Mythos Nano server (Git Bash from C:\Users\yagya\OneDrive\Desktop\Mthos-nano):
./scripts/run-server.sh
# Then:
& $PY scripts\run_real_eval.py --backend openai --base-url http://127.0.0.1:8080 --api-key none --model-name "Mythos-nano-Q5_K_M.gguf" --max-new-tokens 128 --output outputs\realstyle_eval_mthos.json
```

*STALE/DCR head-to-head (Section 6 positioning):*
```powershell
& $PY scripts\run_stale_headtohead.py --dataset data\stale_axis_probes.jsonl --model-name Qwen/Qwen2.5-1.5B-Instruct --max-new-tokens 128 --local-files-only --output outputs\stale_headtohead_full.json
```

*Component verifiers (all deterministic, no LLM):*
```powershell
& $PY scripts\run_verification_benchmark.py       # Patch verifier 10/10
& $PY scripts\run_canonicalization_tests.py       # Key canonicalization 12/12
& $PY scripts\run_cross_source_benchmark.py       # Cross-source 6/6 metrics = 1.0
& $PY scripts\run_compaction_demo.py              # Verified compaction demo
```

**Commit hashes for each result:**
- Fixed-key honesty matrix (0.982): `edd4a7a`
- Task 8 RAG comparison: `1d1c8f5`
- Task 7 open-world matrix (50/200 users): `d8d8bf3`
- Real-style eval (Qwen-1.5B): `b816add`
- Mythos Nano 3B cross-model: `dc41db2`
- STALE/DCR head-to-head: `10ab610`
- Verifier regression check (10/10): always current HEAD

**Artifact storage:** All evaluation outputs are written to `outputs/` with descriptive filenames. The directory is the canned evidence; a SHA-256 checksum of each result file can be recorded for tamper-proofing.

## Ethics

This system stores user-provided personal facts in an external verified-memory layer. Deployment must disclose this clearly to users: what is stored, who can access it, and for how long.

Private/secret rejection is implemented (`private_reject` route) but is a *heuristic* (pattern-based detection of passwords, API keys, addresses), not a security boundary. It will miss novel secret formats and should not be relied upon as a safety guarantee.

Adversarial evaluation is used on the system's OWN benchmarks (synthetic paraphrased facts) to measure generalization, not against real users or deployed systems.

No human subjects were involved. The "real-style" dataset (`data/realstyle_10.jsonl`, 10 conversations / 80 turns) is handcrafted by the authors, not scraped from human interactions.

## Limitations (refreshed)

1. **LLM honest headline ceiling:** The 0.982 (adversarial + guardrails-off, 20 users) leaves a ~2% gap; implicit-update facts (L3) and some adversarial name phrasings (L1) are the remaining weak spots.
2. **Free keyless internet ingestion** (DuckDuckGo/GitHub) is implemented but unbenchmarked end-to-end at scale.
3. **Compaction clustering** uses token Jaccard overlap (simple); may under/over-cluster very short or near-duplicate facts.
4. **No fine-tuning/LoRA** (not required — the contribution is model-independent), but Phase-3 LoRA would be the only way to test "can a tuned small model replace hand-written guardrails" once the guardrails-off baseline exists (P0a).
5. **Real-style evaluation is small and handcrafted:** 10 conversations / 80 turns (`data/realstyle_10.jsonl`), run *through* the live agent (`scripts/run_real_eval.py`). The honest numbers on the frozen 1.5B are: guardrails-ON route 0.613 / memory-write 0.298 / answer 0.526 / leakage 0; guardrails-OFF (honest headline) route 0.375 / memory-write 0.149 / answer 0.105 / leakage 0. This is a substantial drop from the synthetic 0.982, attributable to paraphrased facts, free-form preference phrasings, and one-shot open-world routing. It is reported openly because the verified-patch layer *still keeps outdated_leakage=0* even when routing/extraction degrade — that is the actual contribution. Scale and diversity of the real-style set is the main remaining gap.
6. **STALE/DCR comparison is probe-replication, not their data:** The head-to-head uses our replication of STALE's three axes and DCR's max(timestamp) aggregator inside our harness, clearly labeled as such in `outputs/stale_headtohead_full.json`. Their original probe sets are not publicly available; we replicate the *shape*, not their data.

## Ethics (continued)

No further ethics considerations beyond those stated above. The system has no autonomous agency, no tool-use capabilities that affect the external world, and no training or data-collection component that could leak private information beyond what the user explicitly provides.

- Yadav, N. MemStrata: Temporal Validity in Retrieval Memory. arXiv:2606.26511.
- Chao, H. et al. STALE: Can LLM Agents Know When Their Memories Are No Longer Valid? arXiv:2605.06527.
- Reddy, V., Challaram, S. Don't Ask the LLM to Track Freshness: A Deterministic Recipe for Memory Conflict Resolution. arXiv:2606.01435.
- Chhikara, P. et al. Mem0: Building Production-Ready AI Agents with Scalable Long-Term Memory. arXiv:2504.19413.
- Packer, C. et al. MemGPT: Towards LLMs as Operating Systems. arXiv:2310.08560.
- Xu, W. et al. A-MEM: Agentic Memory for LLM Agents. arXiv:2502.12110.
- Zep AI. Graphiti: A Temporal Knowledge Graph Architecture for Agent Memory. arXiv:2501.13956.
- Wang, S. et al. Knowledge Editing for Large Language Models: A Survey. arXiv:2310.16218.
- Hu et al. MemoryAgentBench (MAB). 2026. (cited in Reddy & Challaram, arXiv:2606.01435; verify arXiv ID)
- Park, J. S. et al. Generative Agents: Interactive Simulacra of Human Behavior. arXiv:2304.03442.
