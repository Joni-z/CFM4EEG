# Paper Acceptance Contract

status: accepted (3 rounds; reviewer: fresh Fable subagent a76faa48c6a16aea0, claude-fable-5-2, same family as executor; traces in .aris/traces/contract-negotiation/). FROZEN.
Graded at the end against the final `main.pdf`, `main.tex` and the evidence files named in `NARRATIVE_REPORT.md`. Paths are relative to the repository root `cfm-operator/`.

## Story and structure

A1. The Introduction presents, in this order: the problem; the measurement of what coupling is; three design consequences; CfFT; the tests; the measurement-driven extension. Check: paragraph order in §1.

A2. The measurement section (§3) precedes the method section (§4), and §3 ends with a subsection that states exactly three design consequences (keep the coupling phase; estimate locally in time over all lower bands; do not assume the source), each with a pointer to the section that implements or tests it.

A3. The main body contains a section on the measurement-driven extension that (a) defines T2's two components, (b) says for each which measurement finding motivates it, (c) says both are neutral at initialization, (d) reports the single-run result, (e) describes the frozen add-on design, (f) reports T1 and T3 with their Δκ and intervals (−0.004 [−0.033, 0.028]; +0.013 [−0.017, 0.047]), the TUSZ artifact-augmentation trade-off (clean PR-AUC −0.090, injection drop −0.016) and that the preregistered prediction on clean PR-AUC did not hold.

A4. Generic limitations appear in exactly one place, a Limitations paragraph or section, and it covers: one corpus for the measurement; single runs; window bootstraps omit between-subject and training variance; the 0.25 s moment is weak for sustained coupling; the token readout is pooled and near zero within event classes; the dependence tests are out of distribution; enriched CHB-MIT does not estimate natural-prevalence performance; some pairs span hardware environments. Scope qualifiers that define a claim (single run, dataset, band pair, same environment) stay at the point of the claim.

## Numbers and traceability

A5. Every number in the abstract, the main body and its captions appears in `NARRATIVE_REPORT.md` §2, in `main_v2_source.tex`, or in an evidence file named in `NARRATIVE_REPORT.md`, at the same precision or a correct rounding of the recorded value; the final report names the file for any number taken only from the third category. Named instance: the T2 result is stated as κ 0.7022 against 0.6706 for the reference trained in the same environment and seed, difference +0.032, paired test-window 95% interval [+0.001, +0.065], single run (source: `experiments/audits/coupling-selection-20261214.md`).

A6. The paper contains the three-fact statement about T2 and no contrary sentence: (1) the paired interval excludes zero for test-window sampling and does not include training variance; (2) the unchanged recipe at seed 2 gives κ 0.7134, 0.6736 and 0.6706 in three hardware and software environments; (3) the gain is not attributed to either component, and attribution is tested by the frozen add-on design. None of the five v2 passages listed in `NARRATIVE_REPORT.md` §6 survives (the §5.4 sentence, the abstract clause, the Limitations clause, the caption of the selection figure, the appendix paragraph), and no sentence says that T2 or the TUEV arms "did not separate from", "lie within" or "are inside" the run-to-run spread.

A7. Every CfFT score from one training run is labelled as a single run (or n = 1, or by seed) where it is first reported in the abstract, the Introduction and its table or figure caption. The TUEV three-seed mean 0.6988 ± 0.0144 appears beside 0.7134 in the abstract or the Introduction and in §5.

A8. The abstract names both places where CfFT trails (TUEV balanced accuracy and TUAB), and §5 gives the numbers (0.6404 against 0.6409–0.6903; 0.8843 AUROC against up to 0.9245).

A9. Counter-evidence on what makes the model strong is stated in the main body: identity (no rotation) reaches κ 0.6991 at seed 2, a CBraMod stem on the same two-axis encoder reaches 0.7381 (with a pointer to its appendix table), and the additive arm scored highest in its block (0.7041 against 0.6736). No sentence attributes the standing in the published-protocol table to rotation or to coupling.

A10. §5.2 states that within each event class tokenizer PAC readout is near zero (at most 0.068), and reports H2 as holding in 9 of 10 family–seed tests (complexity in seed 0 failing, lower bound −0.024). §5.4 gives the negative signs (enriched CHB-MIT in both encoders, IIIC in the native encoder), and the PAC − AAC values on datasets other than TUEV are labelled as pairs that span training environments.

A11. No experiment result appears that is absent from the sources. Every add-on result cell and every sentence interpreting add-on results is wrapped in `\pending{...}` (rendered in red, with the text "pending"). Not placeholders: the design, the predictions, the validation-only pilot, and the step-0 check as recorded, namely maximum absolute logit difference 0.0 for arms A and B; for A-ctrl, B-ctrl and A+B step-0 equality is described as a required precondition of the final arms, not as a result.

A12. The add-on section or its appendix section states: that the predictions were committed before any arm was trained; that learning rate and epochs were then fixed from a pilot on the validation split only; and that in the pilot neither addition raised validation κ above T0's 0.6108 (A 0.6058, B 0.6089). "Preregistered" is used only for the feature profile, the source and mechanism analyses, the coupling-selection study and the add-on test.

## Claims the paper must not make

A13. No sentence asserts any of: CfFT was derived from the measurement chronologically; the tokenizer separates mechanisms or sources; measured PAC is physiological nesting; the model uses coupling as diagnostic or label information; rotation improves clinical prediction in general; T2's gain is attributable to the 5 s window or to the broadband-alignment scalar. Check: read the abstract, §1, §3.4, §5, §6 and the Conclusion; search for the phrases "derived from", "separates", "uses coupling", "attributable to", "attribute". Where the dependence tests (coupling swap, erasure) are mentioned, the same paragraph says they are out of distribution or do not show that coupling is used as label information.

A14. The mechanism statements are restricted to the δ–β pair on TUEV, and the unassigned class is described as consistent with discharge morphology, not identified as such.

## Figures and tables

A15. Mandatory in the main body: the two-panel source and mechanism figure; the architecture figure; the published-protocol table; the preregistered feature-profile figure; a table of the phase ablations; a figure showing T0–T3 with intervals; a table of the add-on arms with pending result cells. The operator trace figure and the schematic of the frozen add-on design are in the main body if the page limit allows; otherwise they move to the appendix, the operator trace first, and the main body points to them.

A16. Every data figure is inline pgfplots or TikZ with typed coordinates; the only `\includegraphics` targets are `figures/cfft_architecture.pdf` and `figures/cfft_operator_trace.pdf`. The figure that shows T2 does not shade or label a "run-to-run spread" band that T2 is said to lie within; the three environment values, if drawn, are labelled as the unchanged recipe in three environments.

## Format and venue

A17. `main.tex` is one self-contained file (no `\input`, no `\include`, no `sections/` directory) using `\usepackage[preprint]{icml2027}` with the anonymous author placeholder of the previous manuscript; the main body through the end of the Conclusion is at most 8 pages in the compiled PDF; Impact Statement and AI Use Statement are present, the latter with the previous manuscript's wording; the compiled log has zero undefined references and zero undefined citations, and every `\cite` key exists in `references.bib`.

A18. A list of every `\pending` placeholder (location and what it awaits) exists in the final report, and its count equals the number of `\pending{` occurrences in `main.tex` minus the macro definition.

## Waivers

W1 (2026-12-15, owner decision relayed by the coordinator, message `msg_03d7f49f3de1`): the second sentence of A7 is waived. Per the owner's decision of 2026-12-06, the abstract, the Introduction and Table 1 lead with the single best TUEV run (seed 2, κ 0.7134, labelled single run); the three-seed mean 0.6988 ± 0.0144 appears once, parenthetically, in §5.1 with a pointer to the appendix seed table.

W2 (2026-12-15, owner decision relayed by the coordinator, message `msg_22c75c31e295`): the frozen add-on test is dropped from the paper. Waived in consequence: A3(e); A6 fact (3) is reduced to "T2 adds two components together and attributing the gain to either is future work (one sentence)"; A11's and A12's add-on clauses; the add-on table in A15 and the schematic; A18 (there are no `\pending` placeholders; the macro is removed). Also by the owner's decision, single runs are labelled once in captions and once in Limitations, not in every sentence: A7's first sentence is read as "labelled in the table or figure caption where the score is reported".

W3 (2026-12-15, owner instruction relayed by the coordinator, message `msg_d25562ee52ac`): all defensive writing is removed. Waived in consequence: A4 (no Limitations section); A6 (the three-fact statement; the result is stated with its interval, and the wrong v2 sentence about run-to-run spread is still absent); A8 (no sentence points out where CfFT trails; the numbers stay in Table 1); A9 and A10 (counter-evidence and boundary sentences are not required in prose; the numbers stay in the tables and appendix); the second sentence of A13 (dependence tests carry no disclaimer in prose). Still in force: A1, A2, A3(a–d, f as results), A5, the first sentence of A13 (no false claim), A14, A15 (remaining floats), A16, A17.
