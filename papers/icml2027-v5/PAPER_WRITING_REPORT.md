# Paper writing pipeline report: v5 (2026-12-15)

**Input:** research framework of 2026-12-15 (sections 0–5 and 11) and its evidence map. **Venue:** ICML 2027 preprint style. **Assurance:** draft. Contract negotiation and the kill argument were skipped on instruction.

| Phase | Result | Output |
|---|---|---|
| Plan | done | [PAPER_PLAN.md](PAPER_PLAN.md) |
| Figures | five existing figures reused; new stage-comparison figure, design-ablation table and trimmed benchmark table; coupling-selection figure and table reduced to T0–T3 and S0/S2 | [floats/](floats) |
| Writing | Antigravity on Gemini 4 Neon, from [WRITER_SPEC.md](WRITER_SPEC.md) | [parts/](parts), assembled by [build.py](build.py) into [main.tex](main.tex) |
| Compile | tectonic; 31 pages; main body ends at the top of page 8; no undefined references, no overfull boxes | main.pdf (not tracked) |
| Improvement, one round | Fable review 5/10 before fixes (about 6 expected by the reviewer after them); 14 findings, all wording-level; applied via [review/ROUND1_FIXES.md](review/ROUND1_FIXES.md) | — |
| Final claim audit | 68 claim groups: 36 exact, 28 rounding, 1 mismatch (caption of the design table, corrected afterwards), 1 literature value outside the records (spike and sharp-wave durations; confirmed against the glossary by the citation audit), 2 ambiguous (corrected) | [PAPER_CLAIM_AUDIT.md](PAPER_CLAIM_AUDIT.md) |
| Citation audit | WARN: 55 cited entries all exist with correct metadata; five citation sentences reworded and one caption note added afterwards; one uncited entry removed | [CITATION_AUDIT.md](CITATION_AUDIT.md) |

Review findings not applied, because the owner's rulings fix the wording: the sentence that longer windows do not improve classification, the name of the fourth principle (do not assume the source), and "the other families are kept".

The audit files record the state before their corrections were applied; no re-audit was run after them.
