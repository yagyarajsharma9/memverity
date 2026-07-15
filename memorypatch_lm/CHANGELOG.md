# Changelog

All notable public changes are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- **Answer-time read verifier** (`PatchVerifier.verify_answer`): the read-side
  mirror of the write verifier. It flags a draft answer that contains a
  superseded (archived) memory value whose key now has a different active value,
  closing the leak gap seen at answer time in the live Hy3 evaluation. Exposed
  as the `verify_answer` MCP tool so any client can gate replies before sending
  them. Deterministic, model-independent, and covered by regression tests.

### Changed

- Repository now ships the product only. Datasets, evaluation outputs, figures,
  dev/provenance docs, and research scripts were untracked and bundled into
  `research-bundle.zip` committed at the repo root. The private manuscript under
  `deliverables/` stays gitignored.
- `README.md`, `CONTRIBUTING.md`, and the repository map now point to
  `research-bundle.zip` instead of removed research files.
- CI "Evidence manifest" step removed (it depended on a research script that is
  no longer in the product tree).

## [0.3.1] - 2026-07-14

### Added

- Reproducible live `tencent/hy3:free` evaluation with matched MemVerity MCP
  and no-memory conditions, strict model-purity checks, detailed records, and
  memory-state snapshots.
- Regression coverage for sensitive writes attempted by MCP clients.
- SPDX license metadata for warning-free builds with current setuptools releases.

### Security

- Patch verification now rejects common authentication, financial, government
  identifier, and precise-address keys or contexts even when an external MCP
  agent chooses the wrong route.

## [0.3.0] - 2026-07-13

### Added

- Local MCP stdio server for plug-and-play use with Codex, Claude Code,
  OpenCode, and other MCP clients.
- Verified `remember`, dry-run `verify`, exact `recall`, active-memory `search`,
  audit `history`, archival `forget`, and store `status` MCP tools.
- Project-local JSONL persistence configurable through `MEMVERITY_STORE`.

### Changed

- Added MCP protocol testing to the Windows/Linux CI matrix.
- Made the retained benchmark shell scripts portable through the `PYTHON`
  environment variable instead of a machine-specific interpreter path.
- Updated public citation authorship to Yagyaraj Sharma.
- Moved PyTorch, Transformers, and Accelerate to the optional `models` extra so
  deterministic and MCP-only installations do not download the model stack.

### Removed

- Removed a scratch student-list script unrelated to MemVerity.
- Removed the tracked runtime memory store, superseded pilot datasets, partial
  matrix runners, duplicate audits, and reverted prompt-experiment outputs.

## [0.2.0] - 2026-07-13

### Changed

- Adopted the MemVerity identity consistently across the project, Python
  package, commands, system identifiers, and public repository.
- Replaced the public Git history with a clean MemVerity root release.

### Removed

- Research manuscript, submission materials, paper-build workflow, and paper
  release asset from the software repository. Research artifacts are now bundled
  in-repo as `research-bundle.zip` rather than attached as a separate release asset.

### Added

- Public architecture, reproducibility, contribution, citation, security, and
  governance documentation.
- GitHub Actions workflow for cross-platform code validation.
- Regression tests for benchmark writes, vector leakage, compaction retrieval,
  rollback, and JSONL persistence.

### Changed

- Vector-memory leakage is measured through its retrieval path.
- Compaction summaries retain exact virtual key-to-value mappings.
- Task 7 documentation excludes a reverted prompt experiment from headline results.
- Dependency metadata is aligned; 4-bit loading is an optional extra.

### Fixed

- Missing `MemoryStatus` import in the main benchmark runner.
- Compaction rollback incorrectly rejected every compaction patch with no old value.
- Multi-key compaction could previously make covered keys unaddressable.

## [0.1.0] - 2026-07-13

### Added

- Initial research implementation, datasets, experiment harnesses, HTTP service,
  and recorded outputs.
