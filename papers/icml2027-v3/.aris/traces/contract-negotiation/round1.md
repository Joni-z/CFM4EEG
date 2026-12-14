# Reviewer trace: acceptance contract negotiation, round 1

- route: Agent tool, fresh subagent, model override `fable` (user-selected; Codex not used)
- reported model: claude-fable-5-2
- agent id: a76faa48c6a16aea0
- saved: 2026-12-14T18:28:00.068252Z
- executor model: claude-fable-5-2 (same family: provisional)

## Response (verbatim)

The contract is close, but I can't accept it as written: one assertion cannot be met by the current evidence, and several plan claims have no assertion covering them.

**What checks out**
- **A6:** matches `experiments/audits/coupling-selection-20261214.md` (0.7022, 0.6706, +0.032, 0.001 to 0.065), and all four record IDs are in `runs.csv`.
- **A9:** the numbers match v2 Table `tab:published`.
- **A16–A18:** v2 has the preprint option, the anonymous author block and an AI Use Statement, and all 30 planned cite keys are in `references.bib`.
- **Preregistration order:** the selection plan (`6a05738`) and the add-on plan (`ee280c5`, 00:36) were committed before their results, and the add-on addendum (`aa328cf`, 01:41) came after a validation-only pilot.
- **A1, A2, A3, A12, A13, A15, A19:** checkable as written.

**(c) Unsatisfiable as written**
- **A10, step-0 check.** The addendum records the step-0 result only for arms A and B (job 26588440, max difference 0.0) and says it "is repeated for the five final configs". A-ctrl, B-ctrl and A+B have no recorded step-0 value, so the paper cannot report step-0 equality for all five arms as a non-placeholder.
- **A14 with A17 (risk, not a blocker).** v2's body already ended on page 8, going by the existing `main.aux`, which may be stale. v3 adds two figures, a table and about 1.2 pages. A14 has no fallback if nine floats do not fit.

**(a) Too loose to grade**
- **A11:** "implies" is ungradeable, and searching "nest" will hit dozens of legitimate uses.
- **A4:** "generic limitations" is left to judgement, and nothing says what the Limitations paragraph must contain.
- **A9:** it is unclear whether the abstract must carry the numbers or only name the two places.
- **A5:** it covers the abstract only, so body and caption numbers have no traceability assertion.

**(b) Missing coverage**
- **K7 counter-evidence:** nothing requires the CBraMod-stem result (κ 0.7381, above CfFT), identity at 0.6991, or the additive arm leading its block (0.7041 vs 0.6736). "Competitive" can then read as "because of coupling".
- **K8:** nothing requires the within-class boundary (readout at most 0.068 within class), although the narrative says it must be stated where the claim is made. H2 can also drift to "held" instead of 9 of 10.
- **K10 and the K9 cross-dataset column:** negative signs (enriched CHB-MIT, IIIC) and the "cross-environment pairs" label are not required.
- **K12:** nothing requires disclosing that the pilot did not raise validation κ above T0 (0.6058 and 0.6089 vs 0.6108), or that the recipe was fixed after the pilot while the predictions were fixed before it. Nothing bounds the word "preregistered" either.
- **K13:** A3(f) requires a "report" but no numbers or the P3 failure.
- **Corrections:** §6 of the narrative lists five v2 passages to remove; A7 bans three phrases but not the abstract's "did not separate from run-to-run variation" or the Limitations clause about +0.032.

CONTRACT_ACCEPTED: no

1. **A10:** state that step-0 equality is reported as recorded for arms A and B only; for A-ctrl, B-ctrl and A+B it is described as a required precondition, or sits in `\pending`.
2. **A5:** extend to every number in the main body and its captions — each appears in `NARRATIVE_REPORT.md` §2 or `main_v2_source.tex` at the same precision or a correct rounding. Fold A6 in as its named instance.
3. **New (K7 and K9 scope):** the paper states the CBraMod-stem 0.7381 and identity 0.6991 results with a main-body pointer, and §5.3 states the additive arm scored highest in its block. No sentence attributes the Table 1 standing to rotation or coupling.
4. **New (K8 and K10):** §5.2 states the within-class readout bound and H2 as 9 of 10 (seed 0 complexity failing). §5.4 gives the CHB-MIT and IIIC negative signs, and the cross-dataset PAC − AAC values are labelled cross-environment.
5. **New (K12 honesty):** §6.2 or its appendix section states the pilot's null validation result, that predictions preceded the pilot, and that the recipe was fixed after it. "Preregistered" is used only for the feature profile, the selection plan and the add-on plan.
6. **A3(f):** require T1 and T3 deltas with intervals, the TUSZ −0.090 and −0.016 figures, and that P3 did not hold.
7. **A7:** add that none of the five v2 passages listed in narrative §6 survives, including the appendix paragraph.
8. **A11:** replace "states or implies" with "no sentence asserts", and narrow the search terms to phrases ("nested rhythm" stated as the finding, "derived from", "uses coupling", "attributable to").
9. **A4:** add that the Limitations paragraph includes the eight items in the plan's §7.
10. **A9:** say the abstract names both shortfalls and §5 gives the numbers.
11. **A14:** name which floats may move to the appendix if A17 fails (suggest the operator trace and the readout table); the others are mandatory.
12. **To stay at 20 or fewer:** merge A16–A18 into one format assertion, A12 into A11, and A6 into A5. That gives 19.
