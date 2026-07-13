# MemoryPatch-LM — Submission Plan

## Packaging update (2026-07-13)

An anonymous ACL/ARR short-paper source package now exists in
`submission/acl-style/`. It uses the official ACL review style and contains a
1,227-word pre-limitations manuscript plus a 144-word abstract, two result
tables, a focused Limitations section, and Ethical Considerations. Official ARR
rules allow four content pages for short papers, with Limitations, Ethical
Considerations, and references outside that content limit. The environment has
no TeX distribution, so final PDF compilation, A4/page-count/font checks, the
responsible-NLP form, author metadata, and OpenReview submission remain external
release steps.

**Paper:** `PAPER.md` (current draft, ~3,800 words body excluding appendices/refs)
**Contribution:** Independent training-free confirmation of verified-memory direction at 1.5B, with behavioral clone-and-simulate patch verifier (C1) and adversarial 4-cell honesty protocol (C2).

---

## Candidate Venues

### 1. ACL 2026 Workshop: "Trustworthy & Reliable Language Models" (or similar)
- **Deadline:** ~March 2026 (ACL 2026 main conference deadline ~Feb 2026; workshops typically 4-6 weeks later)
- **Format:** ACL-style LaTeX, 8 pages + unlimited references + appendices
- **Rationale:** Strong fit for "verification," "honest evaluation," and "small-model efficiency" themes. Workshop papers are non-archival (can later expand to journal/ARR), so a negative review doesn't burn the contribution. The 8-page limit forces crispness; our ~3,800-word body fits comfortably.
- **Pros:** Right audience (memory agents, evaluation methodology), non-archival = low risk, good visibility.
- **Cons:** Workshop acceptance can be competitive; must watch 2026 CFP for exact workshop list.

### 2. ARR (ACL Rolling Review) — Short Paper Track
- **Deadline:** Monthly (next cycle ~July 2026)
- **Format:** ACL-style LaTeX, 4 pages + unlimited references + appendices (short paper limit)
- **Rationale:** ARR is designed for "confirmation + engineering + honest protocol" contributions. Short paper track explicitly welcomes reproducibility studies, negative/partial results, and methodological artifacts. Our work is exactly that: an independent confirmation at smaller scale with a new evaluation protocol.
- **Pros:** Fast turnaround (2-3 months), reviewer pool understands evaluation integrity, short paper = less writing overhead, can revise and resubmit to next cycle.
- **Cons:** Must fit 4-page limit (we're at ~3,800 words ≈ 5-6 pages at ACL format; need compression). No proceedings — but ARR commitment is citable.

### 3. EMNLP 2026 Workshop: "Memory & Knowledge in LLMs" / "Efficient NLP"
- **Deadline:** ~May 2026 (EMNLP main ~March 2026; workshops later)
- **Format:** ACL-style, typically 8-9 pages + references
- **Rationale:** EMNLP workshops on memory/knowledge are a natural home. The paper's emphasis on "archive-don't-delete" and "verified patches" aligns with MemStrata/STALE/DCR discussions that cluster at EMNLP.
- **Pros:** Right community, 8-page limit fits comfortably.
- **Cons:** Same workshop risk as ACL; must wait for 2026 CFPs.

---

## Recommendation: **ARR Short Paper (Cycle 1: July 2026 submission)**

**Why:**
1. **Fit:** ARR short papers explicitly welcome "independent reproduction / confirmation" and "evaluation methodology" — our exact framing.
2. **Speed:** Monthly cycles; submit in July, decision by September, camera-ready by October. Beats waiting 8 months for a workshop CFP.
3. **No proceedings risk:** ARR commitments are citable and count as "peer-reviewed" for most purposes.
4. **Can expand later:** If accepted, we can expand to a full workshop/journal version with more experiments (real data, larger models, LoRA).

**Action items to meet 4-page limit:**
- Compress Section 2 (System) by 30% — merge 2.1-2.4 into one "Verified Patch Layer" subsection.
- Move Task 7 full matrix to appendix; keep only 50-user adversarial summary in body.
- Condense Related Work (Section 6) by 40% — cite the three pillars (MemStrata, STALE, DCR) with one sentence each.
- Drop the "Reproduction" section from body (keep in appendix).
- Target: ~2,500 words body + figures + refs = ~4 pages ACL format.

---

## Backup: ACL 2026 Workshop (if ARR short paper rejected)

Prepare a workshop version in parallel:
- Expand to 8 pages (ACL format)
- Add more detail on cross-model verification (Mythos Nano 3B results)
- Include STALE/DCR head-to-head as main body (not appendix)
- Submit to ACL 2026 "Trustworthy LMs" or "Efficient NLP" workshop when CFP drops (~Dec 2025)

---

## Timeline

| Date | Milestone |
|------|-----------|
| **2026-07-15** | Compress PAPER.md to 4-page ARR short paper (LaTeX) |
| **2026-07-31** | Submit to ARR Cycle 1 (July deadline) |
| **2026-09-15** | ARR reviews returned; address if revise-and-resubmit |
| **2026-10-15** | Camera-ready / ARR commitment |
| **2026-11-01** | If rejected: prepare 8-page workshop version for ACL/EMNLP 2026 |
| **2026-12-15** | Workshop submission deadline (estimate) |

---

## LaTeX Template & Conversion

Use ACL 2024/2025 LaTeX template (same for ARR). Convert PAPER.md sections:
- `## 1. Introduction` → `\section{Introduction}`
- `## 2. System` → `\section{Verified Patch Layer}`
- `## 3. Experimental Setup` → `\section{Experimental Setup}`
- `## 4. Results` → `\section{Results}`
- `## 5. Limitations` → `\section{Limitations}` (shortened)
- `## 6. Related Work` → `\section{Related Work}` (condensed)
- `## 7. Conclusion` → `\section{Conclusion}`
- Appendices (Reproducibility, Ethics) → `\appendix` sections

Figures: `figures/fig_task8.svg`, `figures/fig_task7.svg` — convert to PDF for LaTeX.

---

## Notes

- Do NOT target NeurIPS/ICLR/ICML main conferences — the contribution is confirmation + engineering + honest protocol, not a new paradigm.
- The ARR short paper track is the *correct* venue for this type of work (per ARR 2024-25 guidelines).
- Keep PAPER.md as the living Markdown source; LaTeX is generated from it for submission.
