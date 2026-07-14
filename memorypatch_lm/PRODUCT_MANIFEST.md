# Product Manifest — MemVerity v0.3.1
**What ships on GitHub (product-only repo).**  
Research artifacts (evidence, datasets, figures, dev docs, research scripts) are bundled in-repo as `research-bundle.zip`. The manuscript (`deliverables/*.docx`) stays gitignored/private and is **not** in the bundle.

---

## 1. Package (installable library + MCP server)

```
src/
└── memverity/
    ├── __init__.py
    ├── __main__.py
    ├── config.py
    ├── controller.py
    ├── embedder.py
    ├── ingestion.py
    ├── mcp_server.py
    ├── mcp_service.py
    ├── plugin.py
    ├── retrieval.py
    ├── storage.py
    ├── types.py
    └── utils.py
```

---

## 2. Packaging & entry points

| File | Purpose |
|------|---------|
| `pyproject.toml` | Build config, entry points, metadata |
| `requirements.txt` | Runtime deps (pins) |
| `LICENSE` | MIT |
| `CITATION.cff` | Citation metadata |

**Entry points (all point into package, not `scripts/`):**
- `memverity` → `memverity.__main__:main`
- `memverity-serve` → `memverity.mcp_service:main`
- `memverity-mcp` → `memverity.mcp_server:main`
- `memverity-verify` → `memverity.controller:verify_cli`
- `memverity-ingest` → `memverity.ingestion:ingest_cli`
- `memverity-canonicalize` → `memverity.utils:canonicalize_cli`
- `memverity-compact` → `memverity.controller:compact_cli`
- `memverity-consolidate` → `memverity.controller:consolidate_cli`
- `memverity-verify-source` → `memverity.retrieval:verify_source_cli`
- `memverity-ingest-text` → `memverity.ingestion:ingest_text_cli`
- `memverity-cross-source` → `memverity.retrieval:cross_source_cli`
- `memverity-ingest-pipeline` → `memverity.ingestion:pipeline_cli`

*(If any entry point is missing in `pyproject.toml`, add it before release.)*

---

## 3. Tests (regression suite — proves controller works)

```
tests/
├── __init__.py
├── test_canonicalization.py
├── test_compaction.py
├── test_consolidation.py
├── test_controller.py
├── test_cross_source.py
├── test_embedding.py
├── test_ingestion.py
├── test_memory_patching.py
├── test_mcp.py
├── test_plugin.py
├── test_retrieval.py
├── test_source_verification.py
└── test_text_ingestion.py
```

---

## 4. Product scripts (only scripts that back entry points)

| Script | Backs entry point |
|--------|-------------------|
| `scripts/serve.py` | `memverity-serve` |
| `scripts/run_canonicalization_tests.py` | `memverity-canonicalize` |
| `scripts/run_compaction_demo.py` | `memverity-compact` |
| `scripts/run_consolidation_demo.py` | `memverity-consolidate` |
| `scripts/run_source_verification_demo.py` | `memverity-verify-source` |
| `scripts/run_text_ingestion_demo.py` | `memverity-ingest-text` |
| `scripts/run_cross_source_benchmark.py` | `memverity-cross-source` |
| `scripts/run_ingestion_pipeline.py` | `memverity-ingest-pipeline` |
| `scripts/run_verification_benchmark.py` | `memverity-verify` |

*(Scripts NOT listed above — e.g., `run_benchmark.py`, `run_real_eval.py`, `run_hy3_mcp_eval.py`, `run_stale_headtohead.py`, `generate_benchmark.py`, `compare_results.py`, `run_router_experiment.py`, `compare_router_results.py`, `summarize_task7.py`, shell scripts — are **research tooling**, excluded from product repo.)*

---

## 5. Public documentation

| File | Purpose |
|------|---------|
| `README.md` | Usage, honest results table, quick-start |
| `ARCHITECTURE.md` | System design |
| `API.md` | Public API reference |
| `MCP.md` | MCP server + tools |
| `SECURITY.md` | Security policy / reporting |
| `CONTRIBUTING.md` | Contribution guide |
| `CODE_OF_CONDUCT.md` | CoC |
| `CHANGELOG.md` | Version history |

---

## 6. Configs (if any)

```
configs/
```
*(Currently empty — if you add runtime config templates, they go here.)*

---

## 7. Explicitly EXCLUDED from product repo

| Category | Examples | Goes instead to |
|----------|----------|-----------------|
| Manuscript | `deliverables/*.docx` | Gitignored / private (NOT in bundle) |
| Evidence | `outputs/*.json`, `data/*.jsonl` | `research-bundle.zip` (in-repo) |
| Figures | `figures/*.png`, `figures/*.svg` | `research-bundle.zip` (in-repo) |
| Dev/provenance docs | `STATUS.md`, `HONEST_EVALUATION.md`, `TECHNICAL_STATE.md`, `REPRODUCIBILITY.md`, `RUN_COMMANDS.md`, `EXPERIMENT_NOTES.md`, `DEVELOPMENT_LOG.md`, `GITHUB_RELEASE.md`, `RELEASE_CHECKLIST.md`, `HANDOFF_GPT.md` | `research-bundle.zip` (in-repo) |
| Research scripts | `run_benchmark.py`, `run_real_eval.py`, `run_hy3_mcp_eval.py`, `run_stale_headtohead*.py`, `generate_benchmark.py`, `compare_results.py`, `run_router_experiment.py`, `compare_router_results.py`, `summarize_task7.py`, `run_task7_matrix.sh`, `run_task8_compare.sh` | `research-bundle.zip` (in-repo) |
| Agent scaffolding | `.mimocode/`, `.claude/`, `.agents/` | Never committed |
| Runtime state | `.memverity/`, `data/memory_store.jsonl` | `.gitignore` |

---

## 8. Release workflow (when you lift local-only)

1. **Branch**: `release/product-v0.3.1` from `main`
2. **Files**: Only the items in sections 1–6 above
3. **Tag**: `v0.3.1-product`
4. **Research bundle**: Already committed in-repo as `research-bundle.zip` (datasets, evidence, figures, dev docs, research scripts). Manuscript `deliverables/*.docx` stays gitignored/private and is NOT in the bundle. No separate release asset needed for research.
5. **PyPI**: `pip publish` from the product tree

---

*Generated locally — no push performed. Edit `PRODUCT_MANIFEST.md` and `.gitignore` as needed before release.*