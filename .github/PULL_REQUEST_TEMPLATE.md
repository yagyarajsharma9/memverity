## Summary

Describe the user-visible or research-visible change.

## Validation

- [ ] `python -m unittest discover -s tests -v`
- [ ] patch verifier remains 10/10
- [ ] canonicalization remains 12/12
- [ ] relevant benchmark or demo was run

## Evaluation integrity

- [ ] No benchmark-specific guardrail was introduced
- [ ] Guardrails-on and guardrails-off are reported separately where applicable
- [ ] Metric denominators and excluded systems are documented
- [ ] Changed claims are reflected in `STATUS.md`, `PAPER.md`, and reproducibility docs

## Data and security

- [ ] No model weights, credentials, private conversations, or personal data are included
