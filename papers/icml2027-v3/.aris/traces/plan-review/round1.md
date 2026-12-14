# Reviewer trace: paper-plan review

- route: Agent tool, fresh subagent, model override `fable` (user-selected; Codex not used)
- reported model: claude-fable-5-2
- agent id: a1d21357ddfc30046
- saved: 2026-12-14T18:28:00.028006Z
- executor model: claude-fable-5-2 (same family: provisional)

## Response (verbatim)

**Review of PAPER_PLAN.md (v3)**

Spot-checks against the audits passed: the T2 numbers, H1/H2 (9 of 10), the mechanism occupancies and the add-on design all match the plan.

**What is already right**
- Measurement first, with no chronological-derivation claim and a concrete excluded-claims list.
- The three-fact T2 statement correctly replaces v2's wrong "within run-to-run spread" comparison.
- K8 states its within-class boundary at point of use, K7 states where CfFT trails, and K9 admits the additive arm scores best.
- The add-on design is sound: frozen T0, neutral start, step-0 equality, matched twins, failure conditions fixed in advance.
- Front-loading is adequate: a skim reader has the measurement, method and extension before §4.

**CRITICAL**

1. **§6 does not act on consequence (iii).** T2 (5 s window, broadband-alignment scalar) acts on the mechanism finding of duration and broadbandness, not on source. The arms that do act on source are T1/T3 (null) and S1 (negative), which the plan demotes to §6.3.
   - Fix: reword (iii) as "the measurement does not license selecting by source", tested by T1/T3/S1 with results consistent with it. Retitle §6 as revisiting the estimation scale, with T2 following from the sustained/broadband finding.

2. **Consequence (ii) is contradicted by its own evidence and untested in the main body.** C4 says pathological coupling is sustained (55.9%, median nine slow cycles), and a 0.25 s moment detects sustained coupling weakly (AUC 0.525–0.723). The same measurement is then used to justify the 5 s window. The only test (5 s vs 0.25 s, κ 0.6964 vs 0.6932) is null and moved to the appendix, and K5's "tested by K8–K10" is false for (ii).
   - Fix: state (ii) as "resolve coupling in time; one scale is insufficient". Give the window null and synthetic AUCs one sentence in §5.3. Let that weakness motivate §6, which closes the loop in finding 1.

3. **Pending cells need a contingency, and the pilot already points to a null.** Neither addition raised validation κ above T0's 0.6108 (A 0.6058, B 0.6089). The plan spends 1.2 pages, two HIGH figures and a contribution bullet on a section whose likeliest outcome is "T2 stays unattributed". Red placeholders are tolerable in a draft, not in the submitted PDF.
   - Fix: pre-write §6.2 text for each preregistered failure branch.
   - Fix: report the pilot in the main body.
   - Fix: define a fallback layout if results miss the deadline: design to appendix, §6 at 0.6 page.
   - Fix: phrase the contribution bullet as "a controlled attribution test", valid under any outcome.

**MAJOR**

4. **K7 conflicts with the new Fig. 5.** Fig. 5 shows the unchanged recipe at 0.7134 / 0.6736 / 0.6706, and two of those fall below CSBrain's 0.6833. The headline then reads as best-of-three against five-seed means.
   - Fix: pair 0.7134 with the three-seed mean 0.6988 (still above 0.6833) in the abstract, §1 and Table 1.

5. **Encoder counter-evidence is buried.** A CBraMod stem on the same encoder reaches 0.7381 and identity reaches 0.6991, yet the paper's subject is the tokenizer.
   - Fix: one sentence in §5.1 saying the strength comes largely from the encoder and recipe, and the tokenizer's contribution is K8–K9.

6. **K10 overclaims "depends on encoder".** v2 itself says the observations "do not isolate an encoder-by-rotation interaction".
   - Fix: "varies in sign across tasks and configurations".

7. **K9 has no intervals.** PAC − AAC (−0.0315) and rotation − identity (−0.0143) are the size of the differences Fig. 5 displays for the unchanged recipe. Only own-phase (−0.113) and magnitude-only (−0.052) are clearly larger.
   - Fix: lead with the large effects and call the rest directional. If logits are stored, add the same paired block-bootstrap intervals T2 gets; that is analysis, not a new run.

8. **Add-on limits recorded in the preregistration are omitted.** The audit found B's scalar 75% predictable from band power and expects B ≈ B-ctrl. A's row normalization discards the magnitude that separates sustained from transient coupling. A-ctrl's shift preserves moment size for periodic rhythms, exactly where prediction 3 lives. The selection audit also speaks of "three changes" in T2, not two.
   - Fix: state these in §6.2 and reconcile two versus three.

9. **Page budget is infeasible for §6.** Two figures and a table leave about 0.5 page for the T2 definition, three facts, design, five predictions, failure conditions, T1/T3 and TUSZ. Ten main-body floats, four of them full-width, take about 2.5 pages.
   - Fix: move Fig. 3 (operator trace) and Fig. 6 (schematic) to the appendix, with Table 4 carrying arms and predictions.
   - Fix: fold Table 2 into Fig. 4's caption or text.
   - Fix: amend acceptance contract A14 to match.

**MINOR**

10. The abstract carries about twelve numbers; keep six (0.344, 4.37×, 0.1%, 1.2M, 0.7134 with 0.6988, +0.032 with its CI).
11. K2 drops the validation family analysis (−0.0069 on TUEV, +0.0567 on IIIC). K3 should print the small increment over frequency features (+0.018) beside AUC 0.909.
12. "Preregistered" should be defined as a plan committed before training and reproduced verbatim in the appendix; a repository link breaks anonymity.
13. §3.4 should say the measurement is whole-epoch Tort MI on fixed δ–β, while the tokenizer computes a 0.25 s moment over 120 learned pairs. θ–γ and α–γ failed synthetic validation.
14. §4.3 needs one sentence on why rotation and not the better-scoring additive arm: zero fusion parameters, and additive readability is untested.
15. The related-work claim of "no prior source-by-mechanism measurement" needs hedging against Vaz and Giehl.

**Score: 5/10.** The evidence and its honesty are strong, but the mapping from consequences to tests to extension is broken at (ii) and (iii), and §6 is over-budgeted for a likely null.

PLAN_READY: no
