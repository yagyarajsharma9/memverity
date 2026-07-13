# ACL/ARR short-paper package

This directory uses the official ACL review style downloaded from
`acl-org/acl-style-files` on 2026-07-13.

Files:

- `memorypatch_lm.tex` — anonymous review manuscript.
- `references.bib` — references used by the manuscript.
- `acl.sty`, `acl_natbib.bst` — official ACL style files.

Compile with:

```bash
pdflatex memorypatch_lm.tex
bibtex memorypatch_lm
pdflatex memorypatch_lm.tex
pdflatex memorypatch_lm.tex
```

The review version must remain anonymous. Official ACL guidance permits four
pages of short-paper content plus unlimited references. This environment does
not contain a TeX distribution, so the package must be compiled in Overleaf or
on a machine with TeX Live before submission. Verify page count and resolve all
overfull boxes after compilation.

The repository's `.github/workflows/paper.yml` compiles this package on every
paper-source change and uploads the PDF as a workflow artifact.
