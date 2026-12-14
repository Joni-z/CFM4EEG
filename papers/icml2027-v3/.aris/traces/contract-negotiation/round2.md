# Reviewer trace: acceptance contract negotiation, round 2

- route: Agent tool, fresh subagent, model override `fable` (user-selected; Codex not used)
- reported model: claude-fable-5-2
- agent id: a76faa48c6a16aea0
- saved: 2026-12-14T18:28:20.942925Z
- executor model: claude-fable-5-2 (same family: provisional)

## Response (verbatim)

All twelve demands are in the revised text, and one assertion now contradicts the revised plan.

**Demands, checked against the new text**
1. Step-0 for arms A and B only: adopted in A11.
2. Body and caption traceability, with the T2 result folded in: adopted in A5, but see the defect below.
3. Counter-evidence (identity 0.6991, CBraMod stem 0.7381, additive 0.7041): adopted in A9.
4. Within-class bound, H2 as 9 of 10, negative signs, cross-environment label: adopted in A10. The signs match the narrative (CHB-MIT negative in native and BIOT, IIIC −0.0266 native).
5. Pilot null and ordering: adopted in A12. The commit order supports it: add-on plan `ee280c5` precedes addendum `aa328cf`; source plan `f813edd` and mechanism plan `cc03c1d` precede their result commits, so "preregistered" for those analyses is satisfiable.
6. T1, T3, TUSZ numbers and P3: adopted in A3(f); the numbers match the narrative.
7. Five v2 passages removed: adopted in A6.
8. "Asserts" and narrowed search phrases: adopted in A13.
9. Limitations content: adopted in A4.
10. Abstract names, §5 gives numbers: adopted in A8.
11. Float fallback order: adopted in A15, and it agrees with plan revision 7.
12. Merges: adopted, giving 18 assertions.

**Defect: A5 against plan revisions 5 and 6**

A5 limits sources to `NARRATIVE_REPORT.md` §2 or `main_v2_source.tex`. The revised plan now requires numbers that are in neither:
- **Rotation − identity intervals** (+0.068 [+0.002, +0.138] and +0.014 [−0.018, +0.050]). These are recorded only in `experiments/audits/tuev-source-attribution-20261213.md` line 39. A main-body table printing them fails A5 as written.
- **"75% predictable from band power"** for B's scalar. This is only in `experiments/audits/frozen-addon-plan-20261215.md` line 75. It fails A5 only if it lands in the main body; the plan allows the appendix. The narrative's only figure for B-ctrl is a Pearson correlation of 0.077, a different statistic, so if both appear the text should say what each measures.

Both numbers are real and recorded, so this is a wording fault in A5, not missing evidence.

**Minor, no change demanded**
- A7's three-seed mean "in the abstract or the Introduction" is looser than plan revision 4 (abstract, §1 and §5.1). The contract's version is gradeable and sufficient.
- A9's "no sentence attributes" and A14 are judgement calls a reader can make; fine.

CONTRACT_ACCEPTED: no

1. A5: widen the source set to "`NARRATIVE_REPORT.md` §2, `main_v2_source.tex`, or an evidence file named in `NARRATIVE_REPORT.md`", and have the final report name the file for any number taken from the third category.
