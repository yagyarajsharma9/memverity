# Changelog

All notable public changes are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.2.0] - 2026-07-13

### Changed

- Adopted the MemVerity identity consistently across the project, Python
  package, commands, system identifiers, and public repository.
- Replaced the public Git history with a clean MemVerity root release.

### Removed

- Research manuscript, submission materials, paper-build workflow, and paper
  release asset from the software repository.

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
