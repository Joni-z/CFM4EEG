# Revision 2: strengthen the chain of reasoning (review round 1)

Re-read `main.tex` first; the orchestrator changed Table 1 (shorter caption, a three-seed-mean row) and figure labels. Edit in place. Same hard rules as before. An independent review scored the draft 4/10: the evidence is honest, but the inferential chain is thin at two joints, compression made the body telegraphic, and defensive sentences sit outside Limitations. This revision repairs the reasoning. Numbers do not change.

Space: the main body currently ends about halfway down page 8, so roughly 350 words may be added in total. Spend them where listed below; cut where listed.

## 1. Abstract and Introduction: order and emphasis

- Abstract order: tokenizers omit relations between bands → measured PAC is a mixture → what it is on TUEV (0.344; 4.37×; 0.1%) → three consequences → CfFT implements two → what the tests support: rotation writes PAC into tokens (preregistered ΔR² +0.156 and +0.142 in two seeds) and cross-band phase carries more than magnitude or AAC in single TUEV runs → compact and competitive (1.2M parameters; TUEV κ three-seed mean 0.6988, best single run 0.7134; ISRUC 0.7680 single run; trails on TUEV balanced accuracy and TUAB) → T2 single-run difference with its interval → the preregistered frozen add-on test. Do not open with "We measure".
- Introduction: same paragraph order as now. In the CfFT paragraph put the supported tokenizer results first (token readout, phase ablations) and the benchmark standing second, as "compact and competitive", with the mean before the best run. Delete "not a chronological account of how it was built" (simply do not make that claim). Rewrite the T2 sentence as two plain sentences: the result with its interval; then what it leaves open (one run per arm, two components changed together) and that the frozen add-on test addresses it.
- Give the DeeperBrain sentence its content: a model pretrained to predict per-patch neurodynamic statistics recovers alpha power (r = 0.82) but reports a low correlation for its coupling statistics.

## 2. Section 3.3, the three consequences: make each one follow

- (i) Keep the coupling phase. Evidence chain: coupled pathological units are broadband-aligned (59.8% high) and mostly not carrier-locked (77.1%), i.e. the coupling is a phase alignment across bands at events; such alignment is bispectral structure that band power and envelope correlation discard (Kovach et al.); consistent with this, PAC adds more to band power than AAC (+0.102 vs +0.078). Then reconcile in one clause the validation-only family analysis in §3.1 (−0.0069 on TUEV): it uses a different, larger spectral baseline (16 descriptors, six summaries each) and a combined PAC+AAC family, so it does not isolate a PAC increment.
- (ii) Estimate locally in time over all lower bands. State it as a two-scale reading of the measurement: each complex or transient is local and broadband, which is why the moment is estimated per short patch over every lower band; whether complexes repeat is an epoch-scale property (coupled pathological units: median nine slow cycles, 55.9% sustained; background: 81.8% brief), which a 0.25 s moment cannot register. CfFT implements the local part; §5.3 tests replacing it by a 5 s window; §6 adds the long window beside it. This removes the appearance that the same evidence argues for 0.25 s here and for 5 s later.
- (iii) Do not assume the source. Evidence chain: a window's coupling may come from pathology, normal activity or non-brain sources, and through different mechanisms; the tokenizer cannot know which. Two ways of acting on this are tested in §6: give the model unlabeled statistics along the axes on which the measurement found kinds of coupling to differ (duration and broadband alignment), or gate and suppress coupling by source. Say plainly what the measurement predicts for the second: non-brain coupling sits at background on TUEV (AUC 0.538), so there is little for a source gate to remove there.
- Keep the closing sentence on measurement statistic versus tokenizer statistic, shortened.

## 3. Section 5: give each experiment its duty

- §5 lead: one sentence stating that §5.1 establishes that the host model is a credible benchmark competitor, and §5.2–5.4 isolate what the tokenizer contributes.
- §5.1: state the result positively and once, mean first: three-seed TUEV mean 0.6988 ± 0.0144 and best single run 0.7134, against the highest author-reported mean 0.6833; ISRUC 0.7680 single run against 0.7500. Then where it trails. Then, replacing "cannot be credited to rotation or coupling": "The encoder and recipe set this level: without rotation the model reaches 0.6991 at seed 2, and a scratch CBraMod stem on the same encoder reaches 0.7381 (single run). §5.2–5.4 therefore isolate the tokenizer's contribution."
- §5.2: define H1 and H2 in words when introduced; define "identity" (the same model with the rotation replaced by the identity, u_j = 1) at first use; say where the plan was registered ("committed to the project repository before extraction; reproduced in the appendix") once, here, and afterwards use "preregistered" without repetition. State the within-class result as a finding in its own sentence without "However": the readout gain is a between-class and background effect.
- §5.3: retitle the claim in the text to what the evidence supports: on TUEV, cross-band phase carries more than coupling magnitude or envelope correlation. Three controls agree in direction (own-band phase −0.1128, magnitude only −0.0516, AAC −0.0315, each a single run), and rotation against identity has a paired interval that excludes zero at seed 0 (+0.068 [+0.002, +0.138]) and includes it at seed 2 (+0.014 [−0.018, +0.050]). Additive coefficients: phase helps through either route; rotation is the zero-parameter one. Keep the window sentence as the test of the local half of (ii), and say what it shows: a long window in place of the local one does not help TUEV, which is why §6 adds it beside the local one. Name the training environments once as "three hardware and software environments (labelled MI210, A100 and L40S)".
- §5.4: three sentences. The sign of rotation minus identity varies with task: positive on TUEV, TUSZ and ISRUC, negative on IIIC and enriched CHB-MIT in the native encoder; in a BIOT host positive on TUEV and IIIC and negative on enriched CHB-MIT (one number each; table in the appendix). The pairs differ in more than rotation (environment, adapter, optimization), so they establish a task dependence, not an encoder-by-rotation interaction. One sentence on the swap test as now. Define "enriched CHB-MIT" at first use in the paper (seizure-centred positives appended; it does not estimate natural-prevalence performance).

## 4. Section 6: make the link to consequence (iii) explicit

- Lead: the two ways of acting on (iii) from §3.3, and which arms belong to each: T2 (unlabeled, mechanism-resolved); T1, T3, S1, S2 (gating or suppression). All arms: one run at seed 2 against a reference trained in the same environment, neutral at initialization, preregistered.
- §6.1: keep the content. Present the three facts as plain consecutive sentences, without the announcement "Three facts govern this result" and without the numbering. All three must remain: the interval excludes zero for test-window sampling and does not include training variance; the unchanged recipe gives 0.7134, 0.6736 and 0.6706 in three environments, T2 and T0 sharing one; two components changed together, so the gain is not attributed to either.
- §6.2: move "Advance limits are..." to the appendix section (it is already there); keep the logic, metric, predictions, failure conditions, order of commitments, pilot, and the two `\pending` sentences. Add one sentence on why the outcome is informative either way: if a component beats its twin, that part of the gain is a coupling effect at the measured axis; if not, T2's difference remains a single-run observation.
- §6.3: open with the prediction from §3.3 (little to gain from source gating on TUEV), then the results; end with what S1 shows (suppressing non-brain coupling by augmentation costs more clean AUC-PR than the robustness it buys).

## 5. Method: small changes

- §4.3: argue the choice positively in one sentence: rotation injects the preferred phase with zero fusion parameters and preserves the norm of each coordinate pair; the additive alternative is compared in §5.3. Delete "remain untested" here.
- Proposition (ii): do not change it.
- Define "unit" ((window, channel) pair for a band pair) and "coupled" (MI at or above the 90th percentile of the training split) in §3.2 in one clause; "53.6% of δ–β MI lies below this gate".

## 6. Limitations and Conclusion

- Limitations: keep as is, and add the two items moved out of the body: the dependence tests, and that the add-on components are T2's components as built.
- Conclusion: end on what the measurement established and what the add-on test will decide; no trailing concession. About 80 words.

## 7. Appendix paragraph "Environments and attribution"

Replace "and we do not claim that the tokenizer separates coupling mechanisms" with a positive statement of what the result is: a single-run difference under test.

## Do not

- Do not add references. Do not change numbers, floats, equations or labels. Do not remove any scope qualifier that defines a claim (single run, seed, same environment, TUEV, δ–β). Do not write any sentence anticipating an add-on result.
- Keep the main body within 8 pages: after editing, run `tectonic main.tex` and check that "Impact Statement" starts on page 9 (`pdftotext -f 9 -l 9 main.pdf - | head`). If the Conclusion spills onto page 9, trim §4.1, §4.4 and §2 first.

When done, update `WRITER_NOTES.md` and report completion.
