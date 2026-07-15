# Product Manifest — MemVerity v0.3.1

**What ships on GitHub (product-only repo).**
Research artifacts (evidence, datasets, figures, dev docs, research scripts) are bundled in-repo as `research-bundle.zip`. The manuscript (`deliverables/*.docx`) stays gitignored/private and is **not** in the bundle.

> **Accuracy note:** this manifest was rewritten on 2026-07-15 to match the
> actual `src/memverity/` tree and `pyproject.toml`. An earlier version
> described a `controller.py`/`config.py`/`storage.py`-style layout that no
> longer exists after the final refactor. The authoritative package layout is
> the files on disk; the entry points below are copied verbatim from
> `pyproject.toml`.

---

## 1. Package (installable library + MCP server)

```
src/
└── memverity/
    ├── __init__.py          # exports MemoryStore, MemVerityAgent, MemVerityMCPService
    ├── agent.py             # MemVerityAgent + baseline agents (NoMemory, FullContext, SimpleMemory)
    ├── baselines.py         # baseline memory systems (simple append, vector) for leakage comparison
    ├── canonicalize.py      # stable memory-key canonicalization
    ├── compaction.py        # verified compaction (cluster -> summary, key addressability preserved)
    ├── extractors.py        # fact / question-key / correction extraction (regex)
    ├── ingestion.py         # text + web ingestion CLIs
    ├── knowledge.py         # cross-source knowledge consolidation
    ├── llm_backend.py       # LLMAnalyzer: local Transformers + OpenAI-compatible router
    ├── mcp_server.py        # FastMCP stdio server (7 tools -> MemVerityMCPService)
    ├── mcp_service.py       # MemVerityMCPService: load/persist/verify/recall/search/forget
    ├── memory.py            # MemoryStore: JSONL store, archive-don't-delete, compaction lookup
    ├── openai_backend.py    # OpenAI-compatible model backend
    ├── patches.py           # PatchVerifier / PatchManager: simulate-on-clone invariant checks
    ├── plugin.py            # plugin shim
    ├── schema.py            # dataclasses: Memory, Patch, MemoryStatus, PatchStatus, etc.
    └── sources.py           # source-trust verification
```

*(There is no `controller.py`, `config.py`, `embedder.py`, `retrieval.py`,
`storage.py`, `types.py`, `utils.py`, or `__main__.py`. Those names from an
earlier draft of this manifest were removed during the refactor.)*

---

## 2. Packaging & entry points

Build config: `pyproject.toml`, `requirements.txt` (= `requests`), `LICENSE`
(MIT), `CITATION.cff`. The installable entry points below are taken **verbatim
from `pyproject.toml`** — every target module's `main()` was verified to exist.

| Entry point | Target |
|-------------|--------|
| `memverity-benchmark` | `scripts.run_benchmark:main` |
| `memverity-real-eval` | `scripts.run_real_eval:main` |
| `memverity-canonicalization-tests` | `scripts.run_canonicalization_tests:main` |
| `memverity-compaction-demo` | `scripts.run_compaction_demo:main` |
| `memverity-consolidation-demo` | `scripts.run_consolidation_demo:main` |
| `memverity-cross-source-benchmark` | `scripts.run_cross_source_benchmark:main` |
| `memverity-ingestion` | `scripts.run_ingestion_pipeline:main` |
| `memverity-source-verification-demo` | `scripts.run_source_verification_demo:main` |
| `memverity-text-ingestion-demo` | `scripts.run_text_ingestion_demo:main` |
| `memverity-verification-benchmark` | `scripts.run_verification_benchmark:main` |
| `memverity-serve` | `scripts.serve:main` |
| `memverity-mcp` | `memverity.mcp_server:main` |

The package is installed editable (`pip show memverity` -> v0.3.1); `memverity-mcp`
and `memverity-serve` are on PATH.

> **Known caveat (repo, not manifest only):** `memverity-benchmark`
> (`scripts.run_benchmark`) and `memverity-real-eval` (`scripts.run_real_eval`)
> are wired as product entry points in `pyproject.toml`, but §7 of this manifest
> and `STATUS.md` classify those two scripts as *research tooling* (they need a
> served model / GPU and are not part of the deterministic product surface).
> Decide one of: (a) drop these two entry points from `pyproject.toml`, or
> (b) reclassify them as product eval scripts. Left as-is for now; flag, don't
> silently change `pyproject.toml`.

---

## 3. Tests (regression suite — proves controller works)

```
tests/
├── test_core.py          # benchmark regressions: annotated write, vector stale retrieval,
│                         #   compaction key preservation + rollback, store round-trip
├── test_mcp_protocol.py  # stdio initialize + tools/list + write/recall round trip (needs mcp extra)
└── test_mcp_service.py   # verified correction + restart, rejected writes, dry-run,
                          #   search/forget/status, sensitive-key rejection
```

`python -m unittest discover -s tests` -> **10 tests, all pass** (the MCP
protocol test runs only when the `mcp` extra is installed; it passed here).

*(The earlier manifest listed 13 test files — `test_canonicalization.py`,
`test_controller.py`, etc. — none of which exist. The real suite is the 3 files
above.)*

---

## 4. Product scripts (back the entry points in §2)

| Script | Backs entry point | Purpose |
|--------|-------------------|---------|
| `scripts/serve.py` | `memverity-serve` | Rule-based local HTTP memory service |
| `scripts/run_verification_benchmark.py` | `memverity-verification-benchmark` | 10/10 patch-verification cases |
| `scripts/run_canonicalization_tests.py` | `memverity-canonicalization-tests` | key canonicalization cases |
| `scripts/run_compaction_demo.py` | `memverity-compaction-demo` | verified compaction demo |
| `scripts/run_consolidation_demo.py` | `memverity-consolidation-demo` | cross-source consolidation demo |
| `scripts/run_cross_source_benchmark.py` | `memverity-cross-source-benchmark` | cross-source crafted metrics |
| `scripts/run_source_verification_demo.py` | `memverity-source-verification-demo` | source-trust verification demo |
| `scripts/run_text_ingestion_demo.py` | `memverity-text-ingestion-demo` | text ingestion demo |
| `scripts/run_ingestion_pipeline.py` | `memverity-ingestion` | local + web ingestion pipeline |
| `scripts/run_benchmark.py` | `memverity-benchmark` | fixed-key benchmark (research; see §2 caveat) |
| `scripts/run_real_eval.py` | `memverity-real-eval` | open-world agent eval (research; see §2 caveat) |

---

## 5. Public documentation

| File | Purpose |
|------|---------|
| `README.md` | Usage, honest results table, quick-start |
| `ARCHITECTURE.md` | System design |
| `API.md` | Public API reference |
| `MCP.md` | MCP server + tools, client configs |
| `SECURITY.md` | Security policy / reporting |
| `CONTRIBUTING.md` | Contribution guide |
| `CODE_OF_CONDUCT.md` | CoC |
| `CHANGELOG.md` | Version history |

---

## 6. Configs

```
configs/
```
*(Currently empty — runtime config templates go here if added.)*

---

## 7. Explicitly EXCLUDED from product repo

| Category | Examples | Goes instead to |
|----------|----------|-----------------|
| Manuscript | `deliverables/*.docx` | Gitignored / private (NOT in bundle) |
| Evidence | `outputs/*.json`, `data/*.jsonl` | `research-bundle.zip` (in-repo) |
| Figures | `figures/*.png`, `figures/*.svg` | `research-bundle.zip` (in-repo) |
| Dev/provenance docs | `STATUS.md`, `HONEST_EVALUATION.md`, `TECHNICAL_STATE.md`, `REPRODUCIBILITY.md`, `RUN_COMMANDS.md`, `EXPERIMENT_NOTES.md`, `DEVELOPMENT_LOG.md`, `GITHUB_RELEASE.md`, `RELEASE_CHECKLIST.md`, `HANDOFF_GPT.md` | `research-bundle.zip` (in-repo) |
| Research scripts | `compare_results.py`, `compare_router_results.py`, `create_stale_probes.py`, `generate_artifact_manifest.py`, `generate_benchmark.py`, `run_hy3_mcp_eval.py`, `run_router_experiment.py`, `run_stale_headtohead.py`, `run_stale_headtohead_simple.py`, `run_task7_matrix.sh`, `run_task8_compare.sh`, `summarize_task7.py` | `research-bundle.zip` (in-repo) |
| Agent scaffolding | `.mimocode/`, `.claude/`, `.agents/` | Never committed |
| Runtime state | `.memverity/`, `data/memory_store.jsonl` | `.gitignore` |

---

## 8. Release workflow (when you lift local-only)

1. **Branch**: `release/product-v0.3.1` from `main`
2. **Files**: Only the items in sections 1–6 above
3. **Tag**: `v0.3.1-product`
4. **Research bundle**: Already committed in-repo as `research-bundle.zip`
   (datasets, evidence, figures, dev docs, research scripts). Manuscript
   `deliverables/*.docx` stays gitignored/private and is NOT in the bundle.
   No separate release asset needed for research.
5. **PyPI**: `pip publish` from the product tree

*Generated locally — no push performed. Edit `PRODUCT_MANIFEST.md` and
`.gitignore` as needed before release.*
