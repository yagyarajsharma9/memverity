# Public Release Checklist

## Source and tests

- [x] MIT license included.
- [x] Package metadata includes README, license, classifiers, and Python versions.
- [x] Runtime requirements match `pyproject.toml`.
- [x] Core regression tests pass.
- [x] Patch verification passes 10/10.
- [x] Canonicalization passes 12/12.
- [x] Cross-source and compaction deterministic checks pass.
- [x] GitHub Actions validates Windows/Linux and Python 3.10/3.12.
- [x] MCP stdio discovery and write/recall round trip pass in CI.
- [x] No model weights are stored in Git.
- [x] Basic credential-pattern scan is clean.

## Documentation

- [x] Public README and quick start.
- [x] Architecture and API references.
- [x] Reproducibility instructions and evidence map.
- [x] Honest limitations and evaluation-integrity policy.
- [x] Contribution, security, conduct, citation, and changelog files.
- [x] Authoritative status ledger.
- [x] MCP client setup and development-maintenance log.

## GitHub publication

- [x] Create the public GitHub repository.
- [x] Replace generic citation authorship with Yagyaraj Sharma.
- [x] Add `repository-code` to `CITATION.cff` after the URL is known.
- [x] Configure the Git remote and push the default branch.
- [x] Confirm both GitHub Actions workflows pass.
- [x] Enable private vulnerability reporting.
- [x] Add repository topics and a concise description.
- [x] Create GitHub release `v0.2.0` with release notes.
- [x] Create GitHub release `v0.3.0` after final CI passes.
- [ ] Create GitHub release `v0.3.1` after final CI passes.
- [ ] Archive the release in Zenodo and add the DOI to `CITATION.cff` if desired.
