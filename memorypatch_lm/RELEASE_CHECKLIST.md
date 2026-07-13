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
- [x] No model weights are stored in Git.
- [x] Basic credential-pattern scan is clean.

## Documentation

- [x] Public README and quick start.
- [x] Architecture and API references.
- [x] Reproducibility instructions and evidence map.
- [x] Honest limitations and evaluation-integrity policy.
- [x] Contribution, security, conduct, citation, and changelog files.
- [x] Authoritative status ledger.

## Paper

- [x] Anonymous ACL review source prepared.
- [x] Official ACL style files included unchanged.
- [x] Abstract is below 200 words.
- [x] Required Limitations section included after the conclusion.
- [x] Ethical Considerations included.
- [x] Primary recent citations verified.
- [x] GitHub paper-build workflow included.
- [x] Compile and visually inspect the final three-page PDF (within the four-page content limit).
- [x] Confirm A4 size and embedded fonts.
- [ ] Complete the responsible-NLP checklist accurately.
- [ ] Confirm all authors and contribution statements.

## GitHub publication

- [x] Create the public GitHub repository.
- [ ] Replace generic citation authorship with the final author list.
- [x] Add `repository-code` to `CITATION.cff` after the URL is known.
- [x] Configure the Git remote and push the default branch.
- [x] Confirm both GitHub Actions workflows pass.
- [x] Enable private vulnerability reporting.
- [x] Add repository topics and a concise description.
- [x] Create GitHub release `v0.1.0` with release notes.
- [ ] Archive the release in Zenodo and add the DOI to `CITATION.cff` if desired.

## ARR submission

- [ ] Create/confirm OpenReview profiles for every author.
- [ ] Enter title and abstract as plain Unicode metadata.
- [ ] Upload the anonymous PDF and anonymized supplementary software/data.
- [ ] Complete all responsible-research fields without overstating evidence.
- [ ] Declare preprint and multiple-submission status accurately.
- [ ] Submit before the selected ARR cycle deadline.
