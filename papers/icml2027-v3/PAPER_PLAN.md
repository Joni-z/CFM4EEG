# Paper Plan

**Title**: CfFT: Cross-Frequency Fusion for EEG Tokenization (unchanged; anonymous preprint)
**Venue**: ICML 2027, `\usepackage[preprint]{icml2027}`; main body through the Conclusion ≤ 8 pages; appendix unlimited
**Type**: empirical method paper with a measurement study in front
**Input**: `NARRATIVE_REPORT.md` (claims C1–C11); previous manuscript `main_v2_source.tex`
**Format constraints**: one self-contained `main.tex` (no `\input`), every number hard-coded, data figures as inline pgfplots/TikZ, two existing PDF figures reused.

## One-sentence contribution

We measure what phase–amplitude coupling is in clinical scalp EEG, draw three design consequences, implement two in a 1.2M-parameter tokenizer that writes coupling into tokens and is competitive without pretraining, and act on the third with a measurement-driven extension whose single-run gain is put to a preregistered component-attribution test.

## Claims-Evidence Matrix

| # | Claim (as the paper states it) | Evidence | Status | Section |
|---|---|---|---|---|
| K1 | Tokenizers do not compute relations between bands; foundation models encode coupling moderately yet depend on it; a model trained to predict coupling statistics recovers them poorly | Tang et al.; DeeperBrain (C1) | Cited | §1 |
| K2 | On TUEV, PAC alone carries label information (κ 0.344) and adds +0.102 to band power, ahead of AAC | C2 | Supported | §3.1 |
| K3 | The information concentrates in periodic discharges (GPED 4.37× background); non-brain coupling is near background | C3 | Supported (TUEV only) | §3.2 |
| K4 | Nested coupling is 0.1% of coupled δ–β units; most pathological units fall in an unassigned sustained broadband class consistent with discharge morphology | C4 | Supported for δ–β; the unassigned class is a post hoc description | §3.3 |
| K5 | Three design consequences follow: keep phase; estimate locally over all lower bands; do not assume the source | C5 (reasoning from K2–K4) | Argument. (i) tested by K8–K9; (ii) tested by the window comparison in §5.3 (replacing 0.25 s by 5 s: κ 0.6964 vs 0.6932, BAcc 0.5885 vs 0.6124) and revisited in §6; (iii) acted on and tested in §6 (K11–K13) | §3.4 |
| K6 | CfFT implements the first two with zero fusion parameters; rotation preserves coordinate norm and is invariant to constant source phase shifts | C6, Proposition 1 | Proved | §4 |
| K7 | A 1.2M-parameter scratch model is competitive: single runs exceed every compared author-reported κ on TUEV (0.7134) and ISRUC (0.7680); it trails on TUEV balanced accuracy and TUAB | C7 | Supported, single runs | §5.1 |
| K8 | Rotation writes coupling into tokens at little cost to the other descriptors (preregistered H1 held in both seeds; H2 held in 9 of 10 family–seed tests) | C8 | Supported; pooled readout, not within-class | §5.2 |
| K9 | Phase matters: on TUEV, rotation by PAC scores above AAC, magnitude-only and own-phase in same-environment single runs; additive complex coefficients score best | C9 | Supported on TUEV, single runs | §5.3 |
| K10 | The clinical effect of rotation depends on task and encoder configuration: its sign varies (positive on TUEV, negative on enriched CHB-MIT, sign change on IIIC between native and BIOT host); the pairs do not isolate an encoder-by-rotation interaction | C9 | Supported as stated (a dependence, not a general gain) | §5.4 |
| K11 | A measurement-driven extension (T2: 5 s second window + broadband-alignment scalar) scores κ 0.7022 vs 0.6706 for its same-environment reference, +0.032, paired test-window 95% CI [+0.001, +0.065], single run | C10 | Supported as a single-run difference; not attributable to a component | §6.1 |
| K12 | Attribution to components is tested by a preregistered frozen add-on design with matched controls | C11 | Design reported; **results pending** | §6.2 |
| K13 | Source-aware gates did not change TUEV κ beyond their intervals; artifact augmentation on TUSZ traded 0.090 clean PR-AUC for 0.016 robustness | C10 | Supported, single runs | §6.3 |

Claims the plan excludes (narrative report §3): chronological derivation of CfFT from the measurement; that the tokenizer separates mechanisms or sources; that measured PAC is physiological nesting; that the model uses coupling as diagnostic information; that rotation improves clinical prediction in general; that T2's gain is attributable to either component.

## Structure

### Abstract (about 200 words)
- What: a measurement of what PAC is in clinical scalp EEG, and a tokenizer built on its consequences.
- Why hard: measured PAC is a mixture over mechanism and source; tokenizers ignore it or would treat it as one thing.
- How: three consequences; CfFT implements two; ablations test them; an extension acts on the third.
- Evidence and numbers to carry: κ 0.344 and +0.102; GPED 4.37×; nested 0.1%; 1.2M parameters; TUEV 0.7134 and ISRUC 0.7680 (single runs) with the two places it trails; ΔR² readout; PAC vs AAC 0.674 vs 0.642; T2 +0.032 [+0.001, +0.065] single run with attribution under test.
- No pending result in the abstract; the abstract says the component test is preregistered.

### §1 Introduction (about 1 page)
1. Coupling as a physiological prior (2–3 sentences, existing citations).
2. Tokenizers leave coupling implicit; two observations that this is costly (Tang; DeeperBrain).
3. But measured coupling is not one thing; we therefore measure it first. Headline measurement results.
4. Three design consequences, stated as consequences the design implements and the ablations test.
5. CfFT in two sentences; what the tests show.
6. The third consequence acted on: T2 and the add-on design.
7. Contributions: four bullets (measurement; tokenizer that is compact and competitive and writes coupling into tokens; tests of the consequences including what does not hold; the measurement-driven extension and its preregistered attribution test).
- Front-loading check: a skim reader knows the measurement result, the method and the extension before §4.

### §2 Related Work (about 0.3 page)
Two paragraphs, as in v2: EEG tokenization and foundation models; cross-frequency coupling, its estimation pitfalls, higher-order spectra, and rotational conditioning (FiLM, RoPE). Position: no tokenizer computes a coupling statistic; no prior work reports a source-by-mechanism measurement on a clinical scalp corpus used as a tokenizer design input.

### §3 What Measured Coupling Is in Clinical Scalp EEG (about 1.1 pages, Fig. 1)
- 3.1 Coupling carries label information (K2).
- 3.2 Source (K3). 3.3 Mechanism (K4). One figure, two panels (v2 `new:fig:origins`).
- 3.4 Three design consequences (K5): each consequence in one short paragraph with its reason from 3.1–3.3 and a forward pointer to where it is implemented and tested.
- Scope sentence at point of use: TUEV, δ–β pair for the mechanism rows, labels as source proxy.

### §4 CfFT (about 1.7 pages, Figs. 2 and 3)
- 4.1 Filterbank and analytic split. 4.2 Local moment (implements "estimate locally"). 4.3 Conjugate-aligned rotation (implements "keep phase"); Proposition 1 stated compactly, proof in the appendix. 4.4 Two-axis encoder and recipe (compressed; parameter breakdown to the appendix).
- The matched AAC control definition moves to the appendix with one sentence in the main text.
- Operator trace figure (real TUEV window) closes the section as the qualitative check of the operator.

### §5 Experiments: Testing the Design (about 2.2 pages, Tables 1–3, Fig. 4)
- 5.1 Compact and competitive (K7): Table 1 (published protocols); shared-protocol results in text with the table in the appendix.
- 5.2 Coupling is written into the tokens (K8): Fig. 4 (preregistered profile) and the tokenizer readout table (v2 left panel); within-class boundary stated here.
- 5.3 Phase matters (K9): reduced table with the two same-environment seed-2 blocks (rotation, identity, magnitude only, own phase; PAC, AAC, identity, additive) and the cross-dataset PAC − AAC column. Window and CFC-operator rows move to the appendix.
- 5.4 The clinical effect of rotation depends on task and encoder (K10): numbers in text, table and figure in the appendix; dependence tests are out of distribution (one sentence).

### §6 Acting on the Third Consequence: A Measurement-Driven Extension (about 1.2 pages, Figs. 5–6, Table 4)
- 6.1 From measurement to T2 (K11): what the two components are and why the measurement suggests them; neutral initialization; single-run result; the three-fact uncertainty statement.
- 6.2 Attribution by a frozen add-on design (K12): design figure; arms and matched twins; step-0 equality; predictions on per-window log-odds and per-class AUC; failure conditions; results table with `\pending` cells and `\pending` interpretation sentences.
- 6.3 Other selection arms and the TUSZ trade-off (K13).

### §7 Limitations (one paragraph) and §8 Conclusion (one paragraph)
- Limitations is the only place for generic limits: one corpus for the measurement; single runs; window bootstraps omit between-subject and training variance; 0.25 s moment is weak for sustained coupling; readout is pooled; dependence tests out of distribution; enriched CHB-MIT prevalence; cross-environment pairs.
- Conclusion restates measurement → consequences → what holds → what is under test.

### Appendix
v2 appendix A–K carried over (implementation and proof; datasets and protocols; synthetic assays; diagnostics; extended results; rotation effect; transplants; origins methods; within-class readout, dependence tests and coupling selection; glance figure; feature families), with: the corrected attribution paragraph; the design-study blocks moved from the main body; the encoder-readout panel moved from the main body; a new section "Frozen Add-On Test: Preregistered Design" (arms, recipe, pilot, metrics, predictions, failure conditions, limits known in advance, pending per-class table).

## Figure Plan

| ID | Type | Description | Data source | Priority |
|---|---|---|---|---|
| Fig. 1 | pgfplots, 2 panels, full width | Source and mechanism of δ–β PAC on TUEV | v2 `new:fig:origins` | HIGH (hero: the measurement) |
| Fig. 2 | PDF | CfFT architecture | `figures/cfft_architecture.pdf` | HIGH |
| Fig. 3 | PDF | Operator trace on one real window | `figures/cfft_operator_trace.pdf` | MEDIUM |
| Fig. 4 | pgfplots, single column | Preregistered feature profile | v2 `new:fig:profile` | HIGH |
| Fig. 5 | pgfplots, 2 panels | T0–T3 κ with CIs and the unchanged recipe in three environments; paired Δκ | `coupling-selection-20261214.md`, `runs.csv` | HIGH (new) |
| Fig. 6 | TikZ schematic | Frozen add-on design: frozen T0, five arms, matched twins, predictions | `frozen-addon-plan-20261215.md` | HIGH (new) |
| Table 1 | table* | Published-protocol benchmarks | v2 `tab:published` | HIGH |
| Table 2 | table | Tokenizer PAC readout by arm | v2 `tab:readout-ablation` left | MEDIUM |
| Table 3 | table | Phase ablations and PAC vs AAC | v2 `tab:design-study` reduced | HIGH |
| Table 4 | table | Add-on arms, predictions and pending results | `frozen-addon-plan-20261215.md` | HIGH (new, `\pending`) |

Hero figure: Fig. 1. Its caption states what is compared (classes grouped by source; mechanism rows by source) and what to notice (discharges carry the coupling; nesting is nearly absent; most pathological units are unassigned).

## Citation Plan

All citations come from the existing `references.bib` (55 entries, audited 2026-12-10 for the 43 then cited; 12 added on 2026-12-13 with `pac-origins-20261213.md`). No new reference is required by the new section; if the writer needs one it is marked `[VERIFY]` and checked before use.

- §1: canolty2010functional, hyafil2015neural, daume2024control, lisman2013theta, staresina2024coupled, sakakura2023developmental, dehemptinne2015therapeutic, wei2025coupled, yang2023biot, jiang2024labram, wang2025cbramod, elouahidi2025reve, pradeepkumar2026tfm, tang2026capture, tang2026conference, wang2026deeperbrain, aru2015untangling, cole2017brain, vaz2017dual, dellavale2020two, siebenhuhner2020genuine, giehl2021dissociating, kovach2018bispectrum.
- §2: v2 keys.
- §3: tort2010measuring, tang2026capture, vaz2017dual, giehl2021dissociating, kovach2018bispectrum, canolty2006high, dellavale2020two.
- §4: ravanelli2018sincnet, vandriel2015phase, vaswani2017attention, su2024roformer, loshchilov2019decoupled.
- §5: dataset and baseline keys of v2 tables.
- §6: no external citation needed beyond tort2010measuring and the dataset keys.

## Page budget

| Section | Pages |
|---|---|
| Abstract + §1 | 1.2 |
| §2 | 0.3 |
| §3 | 1.1 |
| §4 | 1.7 |
| §5 | 2.2 |
| §6 | 1.2 |
| §7–8 | 0.3 |
| Total | 8.0 |

## Revisions after plan review (round 1, Fable, score 5/10, PLAN_READY: no)

Adopted. These override the outline above where they differ.

1. **Consequence (iii) and §6.** (iii) is worded so that all of §6 acts on it: measured coupling is a mixture over source and mechanism, so the tokenizer should neither treat it as one known thing nor suppress a part by assumption; whether training can tell kinds of coupling apart, and whether that helps, is tested. §6 then has three families of arms, each one way of not assuming: T2 gives the model unlabeled means to tell sustained from brief and broadband coupling (from the mechanism measurement); T1 and T3 gate coupling by pair or by supervised source; S1 and S2 try to make a seizure detector less sensitive to non-brain coupling. The paper says plainly that T2 follows from the mechanism side of the measurement (duration and broadband alignment) and that the source-directed arms did not help.
2. **Consequence (ii) and its tension with the sustained finding.** (ii) is stated as: coupling on TUEV is carried by events (each discharge complex or transient is local and broadband), so the moment is estimated per short patch over all lower bands. What a local window cannot register is whether complexes repeat over the window; §3.4 says so. §5.3 gives the window test one sentence (a 5 s moment replacing the 0.25 s moment: κ 0.6964 vs 0.6932, balanced accuracy 0.5885 vs 0.6124; synthetic sustained-coupling AUC 0.525–0.723 at 0.25 s vs 0.909–0.994 at 5 s). §6 adds the long window beside the local one instead of replacing it.
3. **Pending results.** The contribution bullet is phrased as a controlled attribution test that is informative under any outcome. §6.2 states the failure conditions fixed in advance and reports the validation-only pilot (neither addition raised validation κ above T0's 0.6108: A 0.6058, B 0.6089). Fallback if space fails: the design schematic moves to the appendix and the results table carries arms and predictions.
4. **K7.** 0.7134 is paired with the three-seed mean 0.6988 ± 0.0144 in the abstract, §1 and §5.1. §5.1 has one sentence saying that identity reaches 0.6991 and a CBraMod stem on the same encoder 0.7381, so the benchmark standing comes largely from the encoder and recipe; what the tokenizer adds is K8–K9.
5. **K9.** Lead with the large effects (own-band phase −0.1128, magnitude only −0.0516). Rotation − identity has paired test-window intervals in the sources (+0.068 [+0.002, +0.138] at seed 0, +0.014 [−0.018, +0.050] at seed 2) and they are printed. PAC − AAC has no interval and is called a single-run difference.
6. **Add-on limits known in advance** (from the committed plan) are stated in §6.2 or its appendix section: B's scalar is largely predictable from band power (75%) and the plan expects B close to B-ctrl; A's row normalization discards moment magnitude; A-ctrl's shift keeps moment size for a strictly periodic slow rhythm; the test set is not fresh; one run per arm. T2 is described as two additions, the first of which comprises the second window and the projection that mixes it.
7. **Floats.** Table 2 (tokenizer readout) is merged into Table 3: one single-column table of the phase ablations with κ, Δκ and tokenizer readout R². If the body exceeds 8 pages, the operator trace figure and the add-on schematic move to the appendix, in that order.
8. **Minor.** Abstract carries about six numbers. "Preregistered" means a plan committed to the repository before training or before the test statistics were computed, reproduced in the appendix, and is used only for the feature profile, the source and mechanism analyses, the selection study and the add-on test. §3.4 notes that the measurement uses whole-window Tort MI on fixed bands whereas the tokenizer computes a 0.25 s moment over 120 learned pairs. §4.3 says why the main model rotates although the additive arm scored higher in its block (zero fusion parameters; additive readability and a shuffled-coefficient control untested). Related work does not claim priority over Vaz et al. and Giehl et al.; it says they dissociate mechanisms in intracranial and MEG data and that we apply a source-by-mechanism grid to a labelled clinical scalp corpus.
