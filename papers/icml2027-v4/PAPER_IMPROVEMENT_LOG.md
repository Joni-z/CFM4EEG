# Paper improvement log (v4)

Reviewer for every round: a fresh Fable subagent (claude-fable-5-2, Agent tool), same model family as the executor. Writer: Antigravity on Gemini 4 Neon, one session kept across rounds (briefs in `.aris/writer/`). Every reviewer and auditor was told that defensive writing was removed on purpose and that seed count and pending results are out of scope by the owner's decision.

## Before the loop
- Plan review: 6/10, PLAN_READY: no. All 14 fixes adopted (`PAPER_PLAN.md`, last section).
- Acceptance contract: accepted in round 2 after 12 demands were adopted.
- Coordinator's record check (three corrections): the cross-model tokenizer readout has two setups that are not mixed; source gating "gives no resolvable gain"; Δκ in the phase table is computed from unrounded scores.
- Draft (brief 1) ran to page 9; revision 1 cut about 1,200 words. `main_round0_original.pdf` is the result: 32 pages, main body within 8.
- Figure review: 6.5/10. Fixed: illustration (time shifted so no spike is cut, common y-range for (b) and (c), titles carry the message, direct curve labels), Waveform labels in the mechanism panel, H2 shading limited to the five H2 families, benchmark table moved next to its text with citations in the caption, architecture figure enlarged. Not done: redrawing the architecture PDF without in-box formulas.
- Proof audit (run 1): WARN, eight MINOR wording issues, all adopted in revision 2.
- Pre-loop claim audit: WARN, no number mismatch; seven wording, sign, denominator or citation fixes, all adopted (two rows added to the appendix tokenizer-readout table).

## Round 1
Score 4.5/10, borderline leaning weak reject (`.aris/traces/improvement-loop/round1_review.md`).

Adopted (revision 2, `.aris/writer/REVISION_2.md`): the central claim worded as "consistent with" and scoped to periodic discharges; the flip stated accurately against Cole & Voytek 2017; both increments of PAC stated side by side; the sign error in the PAC-versus-AAC sentence; principle 2 rewritten (a local moment sees one complex; repetition is a relation between patches); principles 3 and 4 worded as "no pair selection / no source gate is needed on TUEV"; "each with its evidence"; the profile subsection retitled and the rise of the other families stated; released TFM-Tokenizer value added; §4 closed with an answer; the class-level readout reconciled with the window-level dependence; operator wording (band order, arg R, graded statistic); definitions of jargon; less repetition of headline numbers.

Not adopted, by the owner's rules: reporting T2 in the main body (appendix only); sentences on the CBraMod stem (0.7381), on erasure against shuffled targets, on TUAB and TUEV balanced accuracy in prose, and on the validation-split readout (these are statements of where the model trails or caveats; the numbers stay in the tables and appendix); a new chosen-pairs ablation (no new experiments in this run).

`main_round1.pdf` is the text after revision 2 (32 pages, main body within 8).

## Round 2 (cold)
Score 5/10, borderline (`.aris/traces/improvement-loop/round2_review.md`). The reviewer found none of the three forbidden claims in the body and no inconsistent headline number.

Adopted (revision 3, `.aris/writer/REVISION_3.md`):
- C1, a technical correction. By Proposition 1(ii) the core's reference is invariant to the preferred phases: the core uses the coupling phase to align lower bands and does not write the preferred phases into the token. The text no longer says the rotation "injects" or "writes" the preferred phase; the phase-concordance operator is now motivated as the operator that writes that pattern.
- M1: the flip is stated as an expectation from how discharges are defined, and the measurement "supports this for periodic discharges".
- M2: "weakly encoded" removed from the abstract. M3: the hand-over from §4 to §5 reworded. M4: "a 0.25 s moment suffices on TUEV"; persistence is "consistent with repeated complexes". M5: T1 "adds nothing resolvable"; the TUSZ frozen-gate result (S2) added under the fourth principle. M6: §7.1 retitled. M7: "every Couplet result in the main text uses this core".
- Minor items m1, m2, m5–m8, m10, m12, m13 and a magnitude-only variant added to the verification plan (m9).

Not adopted: new analyses (phase-randomized surrogate, grid on IIIC, a chosen-pairs arm); the validation-split readout and the CBraMod-stem result in the body (owner's rule on defensive writing; both stay in the appendix); interval columns added to appendix tables (m3).

`main_round2.pdf` is the text after revision 3.

## After the loop (final audits; the final text was not scored again)
- Proof audit on the round-2 text: two MAJOR and six MINOR wording issues, fixed with the auditor's wording (what arg c_ij is for bands below about 4 Hz; the magnitude-only variant as the control against which the phase-pattern effect is read; the fallback qualifier on the invariance statement). The verification table gained a "magnitude only" row.
- Final claim audit: no number, configuration or aggregation mismatch; four wording items fixed.
- Citation audit: PASS after one citation-site rewording; six uncited entries removed from `references.bib`.
- Kill argument: WARN (2 answered, 5 partially answered, 0 unresolved); all recommended rewordings applied except "should be diagnostic signal" in the abstract.
- Delta check of every post-audit edit (`.aris/traces/post_audit_edits.diff`): no wrong number; three inaccurate sentences corrected.
- Format: 32 pages, main body ends on page 8, zero undefined references or citations, zero overfull boxes.
