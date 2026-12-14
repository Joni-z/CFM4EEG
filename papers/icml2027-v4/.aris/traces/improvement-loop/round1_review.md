# Round 1 review — "Cross-Frequency Coupling in Clinical EEG: Morphology over Nesting for Foundation Model Tokenization"

Reviewed cold from `main.pdf` (32 pages; pages 1–10 and 13–31 inspected as rendered) and `main.tex`.
Out of scope by the owner's decision and not counted: absence of a Limitations section and of hardware/seed/comparability prose; single runs and seed counts; the red `[pending: ...]` placeholders (Table 2, the two readings in Section 6.5, Section 7.4).

## Summary

The paper argues that phase–amplitude coupling produced by waveform shape, which the neuroscience literature treats as a confound, is label-relevant signal in clinical scalp EEG, and it supports this with a source-by-mechanism measurement on the TUEV test set (PAC adds +0.102 kappa to coarse band power; 0.1% of gated delta–beta units meet the nested criteria). From this it states four tokenizer principles and builds Couplet, a 1.2M-parameter scratch model that rotates each band token by a 0.25 s cross-band moment, plus two proposed morphology operators. The measurement is careful and the appendix is unusually complete, but the main text claims more than the measurement and the ablations show: the "morphology" reading rests on elimination plus a post hoc description, three of the four principles rest on null results, and several appendix results that bear directly on the main claims are not carried into the body.

## Strengths

- A clear and interesting question: what measured PAC actually is in clinical scalp EEG, asked before any model is built.
- The measurement protocol is disciplined: rules committed before test statistics, synthetic validation of the row rule, block-bootstrap intervals, an honest unassigned row, the rule not changed after seeing 69.5% unassigned.
- The main body already avoids three overclaims I checked for: it does not say the tokenizer separates mechanisms or sources (Principle 4 says the opposite); Section 7.2 limits the swap result to dependence on the window's own coupling tensor; Section 4 reports rotation as task-dependent, with negative IIIC and CHB-MIT deltas.
- Figure 2 is a good teaching figure; the (b)/(c) pair makes the band-power argument in one glance.
- Operator definitions (Eqs. 7–9) are compact, bounded, zero-initialised so training starts from the core, and each has a matched phase control.
- Main-body floats are referenced in order (Fig. 1, Fig. 2, Table 1, Fig. 3, Table 2, Fig. 4, Table 3). Prose is free of hype words.

## Issues

### CRITICAL

**1. The central claim is stated more strongly than the measurement supports.**
Location: abstract ("morphology-driven coupling is diagnostic signal"), Section 1 ("Waveform-driven coupling is therefore diagnostic signal ... Direct measurement ... bears this out"), Section 3.3 ("it measures cross-band phase alignment at sharp, often repeated events").
What the paper shows is (a) PAC summaries carry label information and (b) the nested criteria are almost never met. That coupling is *waveform-driven* is not measured: only 4.9% of coupled units enter the Waveform row, 69.5% (83.5% pathological) are unassigned, the description of the unassigned units is post hoc, and Appendix J says "the split between W and T is unresolved for most TUEV coupling". The step "not nested, therefore morphology" is elimination.
Fix: state the claim as measured. Suggested replacement for the Section 3.3 opening: "On TUEV, coupled delta–beta units almost never meet the nested criteria (0.1%). Post hoc, coupled pathological units are sustained (55.9%), broadband-aligned (59.8% high) and not carrier-locked (77.1%), the profile expected of repeated sharp complexes whose shape varies from cycle to cycle; the pre-specified Waveform row captures 4.9%." Use "consistent with" wherever the morphology reading is given, including the abstract's third sentence and the conclusion. Report W recall 0.63 in the main text, since Waveform is the row the thesis depends on.

**2. The evidence is about periodic discharges, but the argument is motivated by spikes and sharp waves.**
Location: Section 1 paragraph 3; Principle 2.
The introduction builds the "flip" on spikes (20–70 ms) and sharp waves (70–200 ms). In the paper's own tables SPSW is the weakest case: PAC ratio 1.20, 165 coupled units (1.8%), PAC adds +0.001 AUC over frequency summaries (interval includes zero), Couplet SPSW recall 0.042 (seed 0), and AAC rotation recalls SPSW better than PAC rotation (0.145 vs 0.042). 35,496 of the 39,489 coupled pathological units are GPED.
Fix: scope the claim to periodic discharges. "In clinical scalp EEG, periodic discharges repeat a sharp morphology at nearly regular intervals (Hirsch et al., 2021); on TUEV they carry most of the measured coupling (GPED 4.37x, PLED 1.89x background), while isolated spikes and sharp waves carry little (SPSW 1.20x)." Remove "spikes ... match 0.25 s patches" as a motivation (see issue 6).

### MAJOR

**3. "Band power discards it" holds only against the coarse baseline; the appendix contradicts the general form.**
Location: abstract, Section 1, Section 3.1, conclusion ("diagnostic label information per-band power loses").
+0.102 kappa is over 30 coarse band-power features. Against 96 frequency summaries PAC adds +0.018 AUC (frequency alone 0.951). In Appendix M the cross-frequency family adds -0.0069 kappa on TUEV over a 16-descriptor spectral baseline. Table 26 further shows the PAC summaries separate pathological from background at AUC 0.857 in windows with *no* coupled channel, so the label information is not tied to the gated units the mechanism grid analyses.
Fix: say "adds +0.102 kappa to 30 coarse band-power features and +0.018 AUC to 96 frequency summaries", cite Appendix M in Section 3.1 rather than leaving it unreferenced, and add one sentence linking Table 26 to the grid.

**4. The "flip" overstates what neuroscience does, and the paper's own citations show it.**
Location: abstract sentence 2; Section 1 paragraph 2; conclusion ("waveform-shape coupling neuroscience discards as spurious").
Cole and Voytek (2017), cited for the "spurious" view, argue that waveform shape is itself physiologically informative. Amiri et al. (2016) and Edakawa et al. (2016), cited in Related Work, already use PAC as an epilepsy marker. Sakakura et al. (2023) is an atlas of physiological coupling and does not support "linked to ... epilepsy".
Fix: "Work on nested oscillations treats waveform-driven PAC as a confound (Kramer 2008; Aru 2015; Gerber 2016), while Cole and Voytek (2017) argue the shape itself is informative. We take the second view to clinical scalp EEG and measure it." Cite Amiri/Edakawa for the epilepsy link in sentence 1.

**5. Section 5 says each principle is "backed by ablation evidence"; this is true only for Principle 1, and Principle 1's own wording does not follow.**
Location: Section 5, first line and paragraph 1.
(a) "cross-band phase information is what matters, and rotation injects it with zero fusion parameters": in the same block, additive coefficients (0.7041) beat rotation (0.6736) by more than rotation beats identity (0.0128). The additive arm uses alpha_ij * eta_ij (magnitude and phase) and has no magnitude-only additive control, so it does not isolate phase. Replace with: "The same coefficients added to unrotated tokens reach 0.7041; rotation carries them with no added weights at a cost of 0.0305 kappa in this block."
(b) Sign error: "Delta kappa = -0.0315; paired 95% interval [0.0235, 0.0393]". Give one direction: "PAC minus AAC +0.0315 [0.0235, 0.0393]".
(c) The principle is stated generally while IIIC, the cohort made of periodic and rhythmic patterns, goes the other way: rotation minus identity -0.0266 and AAC above PAC (0.4852 vs 0.4665). The thesis predicts IIIC should benefit. State this in Principle 1 and scope the principle to TUEV.
(d) Table 1 bolds the additive arm in a table that argues for rotation; the block labels "MI210 environment"/"A100 environment" are undefined in the body. Rename "Block A/Block B" and say in the caption only that numbers compare within a block.

**6. Principle 2 ("estimate locally") does not follow from its evidence and conflicts with the measurement.**
Location: Section 5 paragraph 2.
The 5 s model scores 0.6964 against 0.6932: this shows window length does not matter on TUEV, not that local is better. The parenthesis "(synthetic clean AUC 0.909–0.994 vs 0.525–0.723)" does not say which window is which; it is the 0.25 s moment that is near chance at telling coupled from independent-envelope signals (delta–beta AUC 0.526, phase error 27 degrees). T2, which *adds* a 5 s window, is the only selection arm with an interval excluding zero (+0.032 [0.001, 0.065]). And Section 3.2 finds pathological coupling sustained over a median of nine slow cycles, which argues for longer context and is the stated reason for the repetition operator. "matching the 0.1% nested occupancy" is a non sequitur. "Spikes (20–70 ms) ... match 0.25 s patches" is loose: the patch is 3.5–12 times the spike.
Fix: "2. A local moment suffices; relate patches separately. A 0.25 s moment tracks coupling strength (rho 0.79–0.97) but does not detect coupling on its own (AUC 0.53–0.72, against 0.91–0.99 at 5 s). On TUEV a 5 s moment does not change kappa (0.6964 vs 0.6932). Because pathological coupling is sustained (median nine slow cycles), long-range structure is given to a separate operator (Section 6.5); adding a 5 s window and an alignment scalar gains +0.032 [0.001, 0.065] (T2)."

**7. Principles 3 and 4 rest on null results.**
Location: Section 5 paragraphs 3–4.
Principle 3: T1 is a learned re-weighting initialised at the reference; "no resolvable gain" from it does not show that all lower bands are needed. No arm restricts the reference to chosen pairs or to the nearest lower band. The broadband-alignment statistic is computed on gated delta–beta units over seven fixed sub-bands, not on the model's 16 learned bands.
Principle 4: non-brain coupling near background means there is little to gate, which is a different statement from "do not assume the source"; T3 is a null result.
Fix: either add the restricting ablation for Principle 3 or reword both as what was observed: "3. No pair selection is needed: a learned pair gate changes kappa by -0.004 [-0.033, 0.028]." "4. No source gate is needed on TUEV: a source-supervised gate changes kappa by +0.013 [-0.017, 0.047]." Change the section's first line to "... yield four tokenizer principles; the first rests on ablations, the others on measurements and on controls that left kappa unchanged."

**8. "Explicit coupling becomes readable" is not specific to coupling and not specific to explicit computation.**
Location: Section 7.1 heading and text; abstract ("leaving PAC implicit and weakly encoded"; "raises token PAC readout").
(a) Figure 4/Table 28: rotation raises every family; in seed 2 time-domain (+0.171) and frequency (+0.170) rise more than PAC (+0.142). H1 holds, specificity does not.
(b) Table 12: scratch LaBraM (0.415), CBraMod (0.393) and TFM-Tokenizer (0.458), none of which computes coupling, match or exceed Couplet (0.444, 0.391).
(c) Table 14: the same probes have validation-split R^2 of 0.000 for delta–beta and theta–gamma at the tokenizer in every Couplet arm, while the test values are 0.154–0.444. The main text never mentions this; ridge strength is "validation-selected", so the reader needs to know what was selected on.
(d) The numbers 0.083 (LaBraM) and 0.151 (CBraMod) for released weights appear in no table; Table 12 has only the fine-tuned rows. The released TFM-Tokenizer row (0.421) contradicts "released pretrained ... tokenizers carry little" and is omitted from the text.
Fix: retitle "Rotation raises tokenizer readout of PAC and of other families". State: "Relative to its identity control, rotation raises PAC readout (+0.156, +0.142) and does not lower the other five families." Add the two missing rows to Table 12, name TFM-Tokenizer as the exception, and add a sentence on the validation-split values. In the abstract replace "implicit and weakly encoded" with "implicit".

**9. Appendix results that change the reading of the headline numbers are absent from the body.**
Location: Section 7.3; abstract last sentence; Appendix F (Table 10).
A CBraMod patch stem on the same two-axis encoder reaches kappa 0.7381, above every Couplet run, and the identity control already reaches 0.6991, above every baseline in Table 3. The body places "raises token PAC readout" next to "reaches TUEV kappa 0.7134", which reads as attribution to the coupling tokenizer. Frozen-model erasure (Table 11) removes as much with shuffled targets as with PAC targets (0.4711 vs 0.4629), which also belongs next to Section 7.2.
Fix: one sentence in Section 7.3: "On the same encoder the identity control reaches 0.6991 and a CBraMod patch stem 0.7381 (Table 10); the benchmark result belongs to the tokenizer–encoder pair." Section 7.3 also never mentions TUAB or TUEV balanced accuracy, where Couplet is below most rows of its own table; add "On TUAB Couplet is below the larger pretrained models (AUROC 0.8843 vs 0.9245)". Change "Compact" to "parameter-compact" (5,120 tokens per window).

**10. Section 4 does not answer its own title, and two of its findings pull against each other.**
Location: Section 4; Section 7 first line.
(a) The section ends without an answer. Add a closing sentence: "Coupling matters on TUEV at the feature level and, modestly, at the model level; on IIIC and enriched CHB-MIT rotation lowers the score."
(b) "Partial recovery by a strong encoder": the data show identity reading PAC *better* than rotation at the selected layer (-0.087 [-0.108, -0.058]). Retitle "The encoder recovers coupling without rotation" and drop "strong" (it is the same six-block encoder).
(c) "Class-level, not within-class" (Section 4) and "depends on each window's own coupling tensor rather than a class-typical profile" (Section 7.2) look contradictory. Add: "The readout concerns whole-epoch summaries; the swap concerns the local tensor that sets every token's rotation, so replacing it changes the token coordinates themselves."
(d) Section 7 opens with coupling being "relied upon"; the swap is an out-of-distribution intervention and shows dependence only. Use "depended on".
(e) Section 4 has no main-body float; all its evidence is in Table 18 and Figures 7 and 9. Page 7 has half a column free and Table 3 sits alone on page 8: move Figure 7(a) or the native panel of Table 18 into Section 4.

**11. Operator definitions: several statements are loose or unsupported.**
Location: Section 6.3, Section 6.5.
(a) Filters are trained "without enforced ordering", yet the reference uses "all strictly lower bands i < j" and Section 6.5 speaks of "slow band i" and "fast band j". Say whether i < j is by index or by centre frequency, and whether order is preserved after training.
(b) "At a sharp event the fast envelopes of all bands peak together, so the arguments over all pairs record ... the cross-band phase pattern that defines its shape" is asserted. For slow bands whose period exceeds the 0.25 s patch the argument is poorly determined (the paper's own assay: 27–45 degrees error for delta and boundary pairs). Write "that characterises" and cite Table 8.
(c) "arg R(tau) is their weighted mean phase difference": it is the argument of the coupling-weighted resultant of per-pair phase differences, not a mean. |R| is large when the phase *difference* is the same across pairs, including a common offset; "agreeing phase patterns" should read "phase patterns that differ by a common rotation".
(d) The measurement says 77.1% of pathological units are not carrier-locked and vary cycle to cycle. State what this predicts for the phase-sensitive repetition operator against its phase-free control, and that the locking indicator (fast-carrier phase) and arg c_ij (slow-band phase) are different quantities.
(e) "Concordance" names an agreement statistic, but Eq. 8 is a linear projection of the coefficient vector. Call it a "shape code" throughout or define the concordance statistic.
(f) T2 is the one arm with a resolved gain and its alignment scalar is the mean modulus of c (Appendix C). This is the best motivation for the operator and is not in the main text; add it to Section 6.5.
(g) "Broadband alignment" names two different quantities (the sub-band phasor indicator of Section 3.2 and T2's mean |Z|/sigma). Rename one.
(h) The measurement uses whole-window Tort MI on fixed bands; the operators use a 0.25 s mean-vector moment on learned bands. Say so where Section 6.5 claims derivation from the measurement.
(i) Eq. 2: a constant divisor c_Z = 100 does not "stabilize silent channels"; alpha and eta are scale-invariant, so c_Z only sets where epsilon_z bites. Say that.

**12. Scope of the mechanism claim.**
Location: abstract, Section 1 ("Measured PAC in clinical scalp EEG thus indexes ..."), Section 3.2.
The grid is validated for one pair (delta–beta), one dataset, the top decile of units (53.6% of MI is below the gate), with thresholds set on synthetic signals. For the other two pairs the appendix reports 5.4% and 12.6% in the N column. In Section 3.2, "validated on synthetic delta–beta signals (...), so mechanism rows report delta–beta" does not give the reason; the reason (harmonicity fails on the other pairs) is in Appendix J.
Fix: "thus" sentence becomes "On TUEV, gated delta–beta PAC thus ...". In Section 3.2: "The indicators separate the three rows on synthetic delta–beta signals (accuracy among assigned units 0.96; recall N 0.90, W 0.63, T 0.96) and fail for theta–gamma and alpha–gamma (Appendix J), so mechanism rows report delta–beta only."

### MINOR

13. Abstract and introduction use terms a cold reader cannot parse: "the three preregistered rows", "coupled units", "token PAC readout", "guarded rotation", "enriched CHB-MIT", later "H1/H2", "T0/T1/T3", "Closure". Define each at first use or remove it from the abstract. Suggested abstract sentence: "... and 83.5% of strongly coupled pathological channel-windows fit none of three pre-specified mechanism classes, consistent with repeated discharges of varying shape."
14. The pair 0.344 / +0.102 appears in the abstract, Section 1, Section 3.1, Section 4 and Section 5. The first finding of Section 4 only restates Section 3.1; cut it to one clause.
15. Section 3.1: the 18 PAC, 30 band-power and 12 AAC features are not defined in the body, and the cited Appendix D does not define them. "matched theta–gamma pairs keep this ordering (0.456 vs. 0.449)" does not say what is compared. "enriched CHB-MIT" is used before definition.
16. Section 1: "(72 features in Tang et al. 2026b)" is unreadable as written; "reporting a low correlation for its coupling statistics" needs the number. "Per-band power destroys it" should be "discards it".
17. "Seed 0" refers to three different TUEV rotation checkpoints across the paper (0.6846, 0.6932, 0.685). Name them once.
18. Related Work closes by contrasting Couplet with FiLM and RoPE, which are not coupling methods; contrast with the PAC decoders only.
19. Figure 2: the top row shows real signals, not "analytic signals". Report the coupling value (MI or |c|) for each panel so "same signature" and "no longer concentrates" are numbers; panel (c) is still 2 Hz-periodic, so its envelope remains partly phase-locked.
20. Figure 1 caption: "(53.6% of MI lies below)" should read "units below the gate hold 53.6% of total MI". Figure 3: text inside the boxes is too small to read at column scale. Figure 4: y tick labels are cramped at 3.25 cm height; raise the height.
21. Layout: Table 3 is alone on page 8 with most of the page blank while page 7 has half a column empty; the left reference column on page 9 has large vertical gaps; the Appendix L heading is stranded on page 31 away from its figure; Tables 6/7, 19, 26/27 sit on near-empty float pages.
22. The body cites Tables 21, 25, 26, 18 and Figures 7, 9 before Table 1; a reader meets "Table 21" on page 2. Either move one key appendix float forward or write "Appendix J, Table 21".
23. Notation collisions: R_ij (AAC moment) and R^(p)(tau); H1 (hypothesis) and "physical H1 ref."; p as patch index and as set ("patch p subset W_p") in Proposition 1(ii).
24. "preregistered" is used eight times with no registration to point to; "pre-specified (committed before test statistics were computed)" is accurate and sufficient.
25. Section 7.4 is titled "Next Analyses" inside a results section; retitle when filled ("Sleep contrast and pretrained-model probe").

## Requested checks

- Central claim stated precisely and supported? Partly. Label information: yes, on TUEV. "Not nested": yes for gated delta–beta units under the stated criteria. "Waveform-driven": inferred, not measured (issues 1, 2, 3, 12).
- Do the four principles follow? Principle 1 partly; 2 does not; 3 and 4 are null results reworded as principles (issues 5–7).
- Operators clear and motivated? Definitions are clear; motivation for repetition is good (sustained, repeated units); motivation for the shape code is asserted, and the best evidence (T2) is not cited (issue 11).
- Forbidden statements in the main body? None found for "separates mechanisms or sources" and "rotation improves clinical prediction in general". "relied upon" in the first line of Section 7 goes slightly beyond dependence (issue 10d).
- Style: plain and free of hype, but telegraphic and number-dense to the point of being hard to follow; slash-separated runs of values should become sentences or go to tables.
- Float order: correct for main-body floats.

## Score and verdict

**4.5 / 10 — Borderline, leaning weak reject**, judged within the stated scope.
The measurement is a real contribution and the appendix is honest. The score is held down by the gap between what is measured and what the abstract, Section 3.3 and Section 5 assert (issues 1, 2, 5–8), and by appendix results that the body does not reconcile (issues 3, 8, 9). All of these can be fixed by rewording and by moving existing numbers into the body; none requires a new experiment except the restricting ablation for Principle 3. With issues 1–9 addressed I would expect 6–6.5.
