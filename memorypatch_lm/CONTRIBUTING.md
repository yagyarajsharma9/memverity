# Contributing

Thank you for contributing to MemVerity. This is research software, so
changes must preserve both code correctness and evaluation integrity.

## Development setup

```bash
python -m venv .venv
python -m pip install --upgrade pip
python -m pip install -e .
```

Run fast validation before opening a pull request:

```bash
python -m unittest discover -s tests -v
python scripts/run_verification_benchmark.py
python scripts/run_canonicalization_tests.py
python scripts/run_cross_source_benchmark.py
python scripts/run_compaction_demo.py
```

## Pull requests

- Keep changes focused and explain the observable behavior being changed.
- Add a regression test for every bug fix.
- Do not weaken patch-verifier invariants to improve a benchmark score.
- Do not add benchmark-specific strings to general guardrails or safety checks.
- Report guardrails-on and guardrails-off results separately.
- Never replace recorded outputs without documenting the command and code state.
- Update [`research-bundle.zip`](research-bundle.zip) and `CHANGELOG.md` when
  claims or results change. The evidence ledger and honest-evaluation numbers
  live in the research bundle, not the product tree.
- Do not commit model weights, credentials, private conversations, or API tokens.

## Code style

- Support Python 3.10+.
- Prefer dataclasses and standard-library functionality where practical.
- Keep scripts thin; reusable behavior belongs under `src/memverity/`.
- Preserve archive-don't-delete semantics.
- Use explicit types for public functions and non-obvious state.

## Research integrity

A result is not acceptable if the evaluator reconstructs ground truth from the
same annotation it is scoring, if a guardrail memorizes the benchmark wording,
or if a metric silently excludes an incompatible baseline. Discuss unexpected
negative results instead of removing them.

## Reporting bugs and vulnerabilities

Use a GitHub issue for ordinary bugs. Follow `SECURITY.md` for vulnerabilities
or accidental disclosure of sensitive information.
