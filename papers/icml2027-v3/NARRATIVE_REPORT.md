# Narrative report: CfFT preprint, version 3

> Status note, 2026-12-15: this is the input the pipeline started from. During the run the paper's owner (through the coordinator) changed three things that this report does not reflect: the frozen add-on test (claim C11 and the `\pending` placeholders) was dropped from the paper; the TUEV headline is the single best run 0.7134; defensive writing, including the Limitations section and the three-fact statement about T2, was removed. See `PAPER_IMPROVEMENT_LOG.md` and the waivers in `PAPER_ACCEPTANCE_CONTRACT.md`.

Date 2026-12-15. Venue ICML 2027 (`\usepackage[preprint]{icml2027}`), main body through the Conclusion at most 8 pages, appendix unlimited. Paths are relative to the repository root `cfm-operator/`. "v2" is the current manuscript `papers/icml2027/main.tex`, copied unchanged to `papers/icml2027-v3/main_v2_source.tex`; every number in v2 was checked against the experiment records in the earlier claim audit (`papers/icml2027/evidence/claim-audit.md`), and v3 copies v2 numbers at their printed precision.

## 0. One-sentence contribution

We measure what phase–amplitude coupling (PAC) is in clinical scalp EEG, derive three design consequences from the measurement, implement two of them in a 1.2M-parameter tokenizer (CfFT) that writes coupling into tokens and is competitive without pretraining, and act on the third through a measurement-driven extension whose single-run gain is put to a preregistered component-attribution test.

## 1. Story (the order the paper must follow)

The measurement comes first and shapes the design. The paper must not say that CfFT was derived chronologically from the measurement; it says that the measurement has design consequences, that CfFT implements two of them, and that ablations test all three.

1. **Problem.** Cross-frequency coupling is a physiological prior. EEG tokenizers compute band power or waveform, not relations between bands. Foundation models encode coupling only moderately yet depend on it (Tang et al.). A model pretrained to predict coupling statistics recovers them poorly (DeeperBrain).
2. **What measured coupling is in clinical scalp EEG.** A mixture over mechanism (nested rhythms, non-sinusoidal waveform, sharp transients, plus an unassigned class of sustained repeated broadband complexes) and source (pathological, normal, non-brain). On TUEV: PAC alone carries label information and adds to band power more than AAC does; the information concentrates in periodic discharges; non-brain coupling is near background; nested coupling is 0.1% of coupled δ–β units; the unassigned class holds most pathological units, consistent with discharge morphology.
3. **Three design consequences.** (i) Keep the coupling phase: a bispectral structure that power and AAC discard. (ii) Estimate locally in time over all lower bands. (iii) Do not assume the source.
4. **CfFT implements (i) and (ii).** A complex local moment over 0.25 s patches from 16 learnable Sinc bands; a guarded rotation of paired envelope and waveform content; zero fusion parameters; a two-axis encoder; 1.2M parameters.
5. **Tests.** Compact and competitive; coupling written into tokens at little cost to other descriptors; phase matters; the clinical effect of rotation depends on task and encoder; a real-window operator trace.
6. **The third consequence, acted on (new in v3).** T2 adds a 5 s second window and a broadband-alignment scalar, both derived from the mechanism measurement and both neutral at initialization. Single-run result and its exact uncertainty statement. Component attribution is the next test: the preregistered frozen add-on design. Its results are pending and appear as marked placeholders. The other selection arms (T1, T3) and the TUSZ artifact-augmentation trade-off are reported here too.
7. **Limits.** Stated once, in Limitations.

## 2. Claims and their evidence

Each claim lists its numbers and the file they come from. `v2:<label>` means the float or paragraph with that LaTeX label in `main_v2_source.tex`.

### C1. Problem (motivation, cited)

- Tang et al. (arXiv 2605.11410v2): three frozen foundation models, five tasks, 63 descriptors; cross-frequency features linearly encoded only moderately (spectral features reach median probe R² 0.70–0.85); erasing them gave the largest family-median drop in 6 of 15 model–task cells. Source: v2 Introduction paragraph 2; `papers/icml2027/evidence/logic-chain-audit-20261202.md` §1; `docs/1-motivation.md` §1.
- DeeperBrain (arXiv 2601.06134): pretrained to predict per-patch neurodynamic statistics; reports a low correlation for its coupling statistics against r = 0.82 for alpha power. Source: v2 Introduction paragraph 2; `papers/icml2027/evidence/cfc-reading-list-20261210.md` item 2. Use the v2 wording ("low correlation"); do not print the three per-statistic values.

### C2. Coupling carries label information on scalp EEG (no neural model)

Source: `experiments/audits/pac-power-increment-20261123.md`, `cfc-pac-closure-20261122.md`, `pac-readout-chbmit-twoaxis-20261204.md`; printed in v2 §3.1 (`sec:raw-pac`) and v2 Fig. `fig:motivation-readout`.

- TUEV, 18 whole-epoch Tort-MI summaries, class-weighted L2 logistic regression: κ 0.344 vs −0.001 for five Gaussian controls.
- Added to 30 band-power features: 0.374 → 0.476 (+0.102, 95% CI [0.097, 0.108]); 12 AAC features 0.453 (+0.078, CI [0.074, 0.083]); PAC − AAC +0.024 (CI [0.019, 0.029]); Gaussian features 0.374 ± 0.002. Matched θ–γ pairs: PAC 0.456 vs AAC 0.449.
- Enriched CHB-MIT: AUC-PR 0.187 vs 0.017 (paired recording-level difference +0.170, 95% CI [0.075, 0.310], 31 test recordings).
- Validation-only family analysis: placebo-adjusted gain of the cross-frequency family −0.0069 on TUEV and +0.0567 on IIIC (v2 `app:feature-families`).

### C3. Source: on TUEV coupling information sits in periodic discharges

Source: `experiments/audits/tuev-source-attribution-20261213.md` (plan: `source-attribution-plan-20261213.md`); printed in v2 §3.2, Fig. `new:fig:origins` (a), Tables `new:tab:app-origins-strength`, `new:tab:app-origins-auc`.

- δ–β PAC, class median ÷ BCKG median: GPED 4.37 [3.25, 5.49], PLED 1.89 [1.71, 2.08], SPSW 1.20 [1.10, 1.67], EYEM 1.15 [1.09, 1.22], ARTF 0.98 [0.89, 1.14].
- PAC alone, pooled pathological vs background: AUC 0.909, increment over frequency features +0.018; pooled non-brain: 0.538, increment +0.002.
- Test set: 29,421 windows; intervals are 95% block-bootstrap (368-window blocks, 2,000 resamples).

### C4. Mechanism: nesting is nearly absent; most pathological coupling is an unassigned sustained broadband class

Source: `experiments/audits/tuev-mechanism-grid-20261214.md` (plan: `mechanism-grid-plan-20261214.md`); printed in v2 §3.2, Fig. `new:fig:origins` (b), Tables `new:tab:app-origins-occ`, `-share`, `-posthoc`, `-label`, `-other`, `-synth`.

- Coupled δ–β units (90th-percentile gate): 52,202. Nested 0.1%, waveform 4.9% (pathological windows only), transient 25.5%, unassigned 69.5%. Pathological units: 0.2 / 6.5 / 9.9 / 83.5%. Normal (BCKG): 79.6% transient, 20.4% unassigned. Non-brain: 32.6% transient, 67.4% unassigned.
- Coupled pathological units (all of them, not only the unassigned) are sustained or intermediate in duration, broadband-aligned and mostly not carrier-locked (v2 Table `new:tab:app-origins-posthoc`: persistence 10.4 / 33.7 / 55.9 brief / intermediate / sustained; 77.1% not locked; 59.8% high broadband; median nine slow cycles). The 83.5% that fit none of the three rows are therefore consistent with repeated broadband complexes of discharge morphology. It is a post hoc description; the synthetic validation had no such class.
- Indicators validated on synthetic signals only for δ–β (accuracy among assigned units 0.96; N recall 0.90). Coupled noise falls into N, so N occupancy is an upper bound.
- 53.6% of δ–β MI lies below the gate.

### C5. Three design consequences (reasoning, tested by ablation)

- (i) *Keep phase.* PAC statistics estimate bispectral structure, which second-order measures (power, cross-spectra, envelope correlation) index poorly (Kovach et al. 2018; `papers/icml2027/evidence/pac-origins-20261213.md` §1–2). Discharge morphology appears as cross-band phase alignment, so the statistic should be complex and its preferred phase should enter the token. Supported in the measurement by PAC adding more than AAC to band power (C2).
- (ii) *Estimate locally, over all lower bands.* Coupling on TUEV occurs in discharges and transient events rather than stationary nested rhythms (C4), and it is broadband rather than confined to one band pair; so the moment is computed per short patch and aggregated over every lower source band.
- (iii) *Do not assume the source.* Coupling is a mixture whose non-brain part carries almost no label information (C3), and whose mechanism classes differ by source (C4). Whether and how coupling can be selected by mechanism or source is therefore an empirical question. CfFT itself treats all coupling alike; the extension (C10) acts on this consequence.

### C6. CfFT (method; unchanged from v2 §4 and v2 `app:impl`)

Source: `docs/2-method-data.md`; v2 `sec:method`, `app:impl`, Proposition `prop:invariance`.

- 16 learnable 201-tap Sinc bands, FFT Hilbert analytic split, local moment over 0.25 s patches (L = 50 samples at 200 Hz), conjugate-aligned phase reference over lower bands, guarded coordinate-wise rotation of K = 64 complex coordinates, no fusion parameters beyond the linear projections.
- Two-axis encoder: six blocks, d = 128, four heads; 1,224,486 trainable parameters on TUEV (9,760 tokenizer; 2,048 band embeddings; 17,408 spatial; 1,194,240 encoder; 1,030 head). 5,120 tokens per TUEV window.
- Proposition (norm preservation above the guard; invariance of the reference to independent constant source phase shifts) and its proof carry over verbatim.

### C7. Compact and competitive (single runs)

Source: `experiments/runs.csv`; `papers/icml2027/evidence/published-baselines.md`, `comparability.md`; v2 Tables `tab:published`, `tab:same-pipeline`, `tab:app-tuev-seeds`, `tab:app-repro-vs-reported`, Fig. `new:fig:published`.

- TUEV κ 0.7134 (seed 2, single run; BAcc 0.6404, wF1 0.8513); three-seed mean 0.6988 ± 0.0144. ISRUC κ 0.7680 (seed 0, single run; BAcc 0.7921, wF1 0.8198; single 30 s epochs). Both exceed every compared author-reported pretrained κ (TUEV best baseline CSBrain 0.6833; ISRUC best REVE-Base 0.7500).
- Trails: TUEV balanced accuracy 0.6404 vs 0.6409–0.6903 (LaBraM-Base, LaBraM-Huge, CBraMod, REVE-Base, CSBrain); TUAB 0.8039 BAcc / 0.8843 AUROC vs up to 0.8315 / 0.9245.
- Shared protocol: TUSZ AUC-PR 0.658 (n = 1; FFCL 0.545 ± 0.030), IIIC κ 0.467 (n = 1; REVE 0.436 ± 0.003), enriched CHB-MIT 0.614 ± 0.014 (n = 2; TFM 0.627 ± 0.025).
- Counter-evidence kept in the appendix: scratch CBraMod stem on the CfFT two-axis encoder reaches TUEV κ 0.7381 (seed 0); identity (no rotation) reaches 0.6991 at seed 2. Strength comes largely from the encoder and recipe.

### C8. Coupling is written into the tokens at little cost to the other descriptors

Source: `experiments/audits/feature-profile-preregistration-20261213.md`, `feature-profile-tuev-20261213.md`, `pac-token-readout-twoaxis-20261113.json`, `pac-readout-chbmit-twoaxis-20261204.md`; v2 §5.1 (`sec:represent`), Table `tab:readout-ablation`, Fig. `new:fig:profile`, Table `new:tab:profile`, Fig. `new:fig:within-class`.

- Preregistered 63-descriptor profile (Tang et al. descriptors), tokenizer ΔR² rotation − identity: PAC +0.156 [0.053, 0.242] (seed 0) and +0.142 [0.083, 0.190] (seed 2): H1 held in both seeds. H2 (lower bound above −0.02 for five other families) held for all five in seed 2 and four of five in seed 0 (complexity lower bound −0.024, point estimate +0.043).
- Per-pair tokenizer readout, TUEV seed 2: rotation 0.444 / 0.257 / 0.231; magnitude only 0.332 / 0.220 / 0.192; identity 0.154 / 0.059 / 0.113; own phase 0.058 / 0.000 / 0.149. Enriched CHB-MIT δ–β 0.087 → 0.220 (seed 0), 0.089 → 0.184 (seed 2).
- Boundary of the claim, stated where the claim is made: within each event class tokenizer PAC readout is near zero (at most 0.068), so the pooled readout comes mainly from background windows and between-class variance; encoder-layer differences reverse sign.

### C9. Phase matters; the clinical effect of rotation depends on task and encoder

Source: `experiments/audits/cfft-aac-control-20261123.md`, `injection-controls-torch-20261205.md`, `identity-controls-20261203.md`, `pac-window-5s-20261203.md`; v2 Table `tab:design-study`, `tab:rotation-effect`, `tab:transplants`, `tab:app-hosts`, §`app:aac-recall`.

- Same environment, seed 2 (MI210 block): rotation 0.7134; identity 0.6991 (−0.0143); magnitude only 0.6618 (−0.0516); own-band phase 0.6005 (−0.1128).
- Same environment, seed 2 (A100 block): PAC rotation 0.6736; AAC rotation 0.6421 (−0.0315; PLED recall 0.654 vs 0.379); identity 0.6608; additive complex coefficients 0.7041 (+0.0305), the best arm of that block. All single runs.
- PAC − AAC on other datasets (cross-environment pairs): TUSZ +0.0154, ISRUC +0.0234, enriched CHB-MIT +0.0279, IIIC −0.0187.
- Rotation − identity, native encoder: TUEV +0.0682 (seed 0), +0.0143 (seed 2); TUSZ +0.0054; ISRUC +0.0100; IIIC −0.0266; enriched CHB-MIT −0.0599 (seed 0), −0.0266 (seed 2). BIOT host: TUEV +0.2012, IIIC +0.1175, TUSZ +0.0044, enriched CHB-MIT −0.1645.
- Dependence tests are out of distribution (coupling swap collapses κ to 0.173 / 0.182; same-class swap 0.245 / 0.253): they show dependence on a window-matched coupling tensor, not use of coupling as label information. Erasure does not separate PAC from shuffled targets (0.4629 vs 0.4711).
- Window: 5 s separately trained model, TUEV κ 0.6964 vs 0.6932, BAcc 0.5885 vs 0.6124; synthetic sustained-coupling AUC 0.525 / 0.662 / 0.723 at 0.25 s vs 0.909 / 0.981 / 0.994 at 5 s.

### C10. Measurement-driven extension (new main-body section)

Source: `experiments/audits/coupling-selection-plan-20261214.md` (preregistration, commit `6a05738`), `coupling-selection-20261214.md` and `.json`, `experiments/runs.csv` records `10086a63fc0a16499b0e` (T0), `bbdc5f866e65f69beac4` (T2), `45f54552dcdcf8d5522b` (A100), `55ab79f81fa6a6377b3e` (MI210); `docs/4-decisions.md` D-014, D-068.

**How T2 follows from the measurement.**
- The mechanism measurement found that most pathological coupling is sustained over the window (median nine slow cycles, 55.9% sustained) while background coupling is brief (81.8% brief, median two slow cycles). A 0.25 s moment separates sustained synthetic coupling from independent envelope fluctuations only weakly (AUC 0.525–0.723) and a 5 s moment does so well (0.909–0.994). Hence a *second* estimation window of 5 s, added beside the 0.25 s window, not replacing it.
- Nearly all coupled units are broadband-aligned (0.3% have low broadband alignment), the signature of sharp events. Hence a *broadband-alignment scalar*: per electrode and 0.25 s patch, the mean over all 120 slow-to-fast band pairs of |Z_ij| divided by the temporal standard deviation of A_j, added to the tokens through a learned per-band vector.
- Both are neutral at initialization: the two-window projection starts as "pass the 0.25 s tokens" and the alignment vector starts at zero, so T2 initially computes its reference T0. T2 has 1,259,430 parameters (T0: 1,224,486; +34,944).

**Result (single run, seed 2, one L40S environment shared with T0).**
- TUEV κ: T2 0.7022 [0.641, 0.758] vs T0 0.6706 [0.601, 0.732]; difference +0.032, paired test-window 95% CI [+0.001, +0.065] (80 blocks of 368 windows, 2,000 resamples). Balanced accuracy 0.6796 vs 0.6245.
- Per-class recall T0 → T2: SPSW 0.028 → 0.215, GPED 0.816 → 0.822, PLED 0.599 → 0.666, EYEM 0.736 → 0.833, ARTF 0.679 → 0.636, BCKG 0.889 → 0.905. Description only: argmax recall moved as much between two runs of the unchanged recipe (SPSW 0.210 vs 0.028).
- Learned weights (description): Frobenius norm of the projection 10.86 for the 0.25 s half and 1.93 for the 5 s half (started at 0); alignment vector norm 0.09–0.16 per band (started at 0).

**The uncertainty statement the paper must make, exactly (this corrects v2).** v2 said the TUEV arms "did not separate from the run-to-run spread of the unchanged recipe (κ 0.6706–0.7134)". That is wrong as a comparison: the spread comes from runs in different hardware and software environments, whereas T2 and T0 shared one environment and one seed. v3 states three separate facts:
1. T2's paired interval excludes zero for test-window sampling; it does not include training variance (one run per arm).
2. The unchanged recipe at seed 2 gives κ 0.7134 (MI210), 0.6736 (A100) and 0.6706 (L40S, this is T0) in three environments, a range of 0.6706–0.7134.
3. T2 changed two components at once, so the gain is not attributable to either; attribution is tested by the frozen add-on design.

**Other selection arms and the TUSZ trade-off.**
- T1 learned pair gate: κ 0.6669, Δ −0.004 [−0.033, 0.028]. T3 source-supervised gate: κ 0.6839, Δ +0.013 [−0.017, 0.047]. Preregistered prediction P1 (no arm lowers κ by more than 0.01) held on point estimates for all three; only T2's interval excludes the threshold.
- TUSZ (seed 2, 46,091 test windows, 2,727 seizure): reference S0 clean PR-AUC 0.6787, injected 0.6532, drop 0.0256. S1 artifact augmentation: clean 0.5885 (Δ −0.090 [−0.145, −0.042]), drop 0.0094 (Δ −0.016 [−0.025, −0.008]), injected 0.5791. S2 frozen T3 gate: clean 0.6556 (Δ −0.023 [−0.044, −0.003]), drop 0.0221 (Δ −0.003 [−0.008, 0.001]). Artifact augmentation bought 0.016 robustness for 0.090 clean PR-AUC and stayed below S0 even on the injected test set. P2 held for S1; P3 (clean PR-AUC not lowered by more than 0.01) did not hold.
- No arm of this study enters the main model.

### C11. Frozen add-on design (preregistered; results pending)

Source: `experiments/audits/frozen-addon-plan-20261215.md` (committed before any arm was trained; addendum fixes the recipe from a validation-only pilot). Reasoning for why this design is needed (use for reasoning only, do not cite): the method audit found that one from-scratch run per arm cannot attribute a gain (per-class recall moves as much between two runs of the identical recipe as T2 moved it), that a gain needs matched controls to be attributed to coupling, and that swapping or ablating coupling at inference is out of distribution.

**Design.**
- Every arm is the T0 model plus new parameters. All T0 weights are loaded from the T0 checkpoint and frozen; only the new parameters train. Both additions are neutral at their starting value, so each arm starts as T0 exactly and every change of a test logit is caused by the trained addition.
- Arms and trained parameters:
  - A: second PAC window of 5 s through the two-window projection (32,896 parameters).
  - A-ctrl: coupling-destroyed twin of A. The 5 s moment is computed after every band's envelope is circularly shifted in time against the phases by one offset per window (between 1.25 s and 3.75 s). Each band's phase series and envelope distribution are preserved; their alignment in time is broken. The 0.25 s moment is untouched. Same parameters as A.
  - B: broadband-alignment scalar through a zero-initialized per-band vector (2,048 parameters).
  - B-ctrl: band-power twin of B. Same path, shape and zero start; the scalar is the mean over the 16 bands of log(1 + mean envelope) in the patch, mapped by a fixed affine map to B's mean and standard deviation. No phase enters. Same parameters as B.
  - A+B: both additions, the add-on analogue of T2 (34,944 parameters).
- Step-0 equality: each arm's logits on the first 256 test windows are compared with T0's before training; the experiment stops above 1e-5. Recorded in the addendum: maximum absolute logit difference 0.0 for arms A and B.
- Recipe: same data, augmentation, loss, batch size, clipping and seed 2 as T0; AdamW on the new parameters only; weight decay 0; cosine schedule. Learning rate and epochs fixed from a pilot on the validation split only: A and A-ctrl 1e-3, 5 epochs; B and B-ctrl 1e-4, 5 epochs; A+B 1e-4, 5 epochs. B-ctrl affine constants measured on 512 train windows: coupling scalar mean 0.3162, SD 0.0535; band-power statistic mean 0.7253, SD 0.3439; Pearson correlation 0.077.
- Noted in the addendum before the final arms: in the pilot neither addition raised validation κ above T0's 0.6108 (best pilot values: A 0.6058, B 0.6089).
- Metrics: κ and balanced accuracy; one-vs-rest AUC per class; paired log-odds of the true class per window, l_m(n) = log p_m(y_n) − log(1 − p_m(y_n)), d(n) = l_a(n) − l_b(n), reported per class, as the class-balanced mean (primary) and as the all-window mean. Intervals: paired block bootstrap, 80 blocks of 368 windows, 2,000 resamples. Argmax recall is description only.
- Preregistered predictions ("held" = point estimate on the predicted side and interval excludes zero; "held, not resolved" = right side, interval includes zero; "not held" otherwise):
  1. A beats its control: class-balanced paired log-odds of A against A-ctrl > 0.
  2. B beats its control: class-balanced paired log-odds of B against B-ctrl > 0.
  3. Where A's gain is: mean over GPED and PLED of the per-class log-odds of A against A-ctrl, minus the mean over SPSW, EYEM, ARTF and BCKG, > 0 (sustained repeated coupling marks periodic discharges).
  4. Where B's gain is: mean over SPSW, EYEM, ARTF and BCKG of the per-class log-odds of B against B-ctrl, minus the mean over GPED and PLED, > 0.
  5. The add-on analogue of T2 helps: class-balanced paired log-odds of A+B against T0 > 0.
- Failure conditions fixed in advance: if a component does not beat its control with a resolved interval, a gain over T0 is not attributed to coupling of that kind; if component and control both exceed T0 by a similar amount, the gain belongs to the added path; if no arm exceeds T0 with a resolved interval, add-on training does not reproduce T2's gain and T2's +0.032 stays unattributed.
- Limits known in advance (state the material ones): one training run per arm; the paired intervals cover test sampling for a difference caused only by the addition, not the randomness of the add-on's own training; the test set is not fresh (T2's pattern on it is known); class is not mechanism; these are T2's components as built.

**Results: PENDING.** A separate worker is running the five arms. v3 leaves the results table cells and every sentence that interprets them as `\pending{...}` placeholders. No add-on test number exists yet; do not invent or anticipate any.

## 3. What the paper must not claim

- That CfFT was derived chronologically from the measurement.
- That the tokenizer separates mechanisms or sources.
- That measured PAC is physiological nesting.
- That the model uses coupling as diagnostic information (the dependence tests are out of distribution).
- That rotation improves clinical prediction in general.
- That T2's gain is attributable to either component.
- Single runs must be labelled as single runs.

## 4. Figures and tables

| Item | Status | Content | Source |
|---|---|---|---|
| Fig. origins (2 panels) | reuse v2 `new:fig:origins` | class PAC ratio; mechanism occupancy by source | C3, C4 |
| Fig. architecture | reuse `figures/cfft_architecture.pdf` | tokenizer and encoder | C6 |
| Fig. operator trace | reuse `figures/cfft_operator_trace.pdf` | one real TUEV window through the operator | C6 |
| Table published | reuse v2 `tab:published` | TUEV / TUAB / ISRUC vs author-reported | C7 |
| Fig. profile | reuse v2 `new:fig:profile` | preregistered ΔR² by family | C8 |
| Table readout | reuse v2 `tab:readout-ablation` (left panel in main body; right panel to appendix) | per-pair tokenizer readout | C8 |
| Table phase | reduced from v2 `tab:design-study` (phase blocks in main body; remaining blocks to appendix) | rotation vs identity, magnitude, own phase, AAC, additive | C9 |
| **Fig. extension (new)** | new pgfplots, two panels | (a) TUEV κ of T0–T3 with 95% CIs and the unchanged recipe in three environments as labelled points; (b) paired Δκ of T1–T3 against T0 with CIs | C10 |
| **Fig. add-on design (new)** | new TikZ schematic | frozen T0, the five arms, matched twins, step-0 equality, the five predictions | C11 |
| **Table add-on results (new)** | new, cells `\pending` | per arm: κ, BAcc, mean AUC, class-balanced log-odds vs control and vs T0, prediction verdicts | C11 |
| Table selection arms | reuse v2 `new:tab:select` (appendix; TUSZ part summarized in main text) | T0–T3, S0–S2 | C10 |
| Appendix floats | reuse all v2 appendix tables and figures | | v2 |

## 5. Structure and page budget (main body ≤ 8 pages)

1. Introduction (about 1 page; four contribution bullets).
2. Related Work (about 0.3 page).
3. What Measured Coupling Is in Clinical Scalp EEG (about 1.1 pages; ends with the three design consequences).
4. CfFT: Method (about 1.7 pages with two figures).
5. Experiments: testing the design (about 2.2 pages): compact and competitive; coupling written into tokens; phase matters; the clinical effect of rotation depends on task and encoder.
6. Acting on the Third Consequence: a Measurement-Driven Extension (about 1.2 pages): T2; what the single run does and does not show; the frozen add-on design; pending results; other arms and the TUSZ trade-off.
7. Limitations (one paragraph, the only place for generic limits). 8. Conclusion.
Then Impact Statement, AI Use Statement (v2 wording), references, appendix (v2 appendix carried over, with the corrected attribution paragraph and a new appendix section for the add-on design details).

## 6. Corrections against v2

- Remove "No TUEV arm separated from the run-to-run spread of the unchanged recipe" (v2 §5.4), the abstract's "did not separate from run-to-run variation", the Limitations clause "lie within the unchanged recipe's run-to-run spread", the caption of v2 `new:fig:select` ("T2 lies within this hardware spread") and the v2 appendix paragraph "Run-to-run spread and attribution". Replace each with the three-fact statement of C10.
- T2 moves from the appendix to a main-body section; the frozen add-on design is new.
