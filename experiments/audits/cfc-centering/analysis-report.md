# L1 · Does the phase of stronger patches distinguish periodic discharges?

16 December 2026 · [Plan fixed before L1](../cfc-centering-plan-20261216.md) · [IIIC](iiic.json) · [TUEV](tuev.json) · [Post hoc plan](../cfc-centering-followup-20261216.md) · [Post hoc results](followup.json)

**Keep Couplet's local moment.** On IIIC validation windows the phase pairing helped with fixed δ and β bands, especially for lateralized activity. Its advantage over a matched amplitude correlation was uncertain. The advantage over shuffled directions disappeared for the prespecified learned band pair. The [training criteria](../cfc-centering-plan-20261216.md#estimation-and-decision-before-new-training) failed. No network was trained or evaluated on new test data.

## What would change in the method?

The [event analysis](../v6-atlas.md) found stronger whole-window δ→β modulation in periodic discharges (PD) than in rhythmic delta activity (RDA) within both lateralized and generalized labels. The [time profiles](../v6-cluster.md) used an envelope centered on the whole window. Couplet instead subtracts the mean envelope of each 0.25 s patch. A patch with a high constant envelope can have a zero local moment. We asked whether its strength relative to the rest of the window tends to align with slow phase in a way that distinguishes PD from RDA.

For fast envelope A and slow phase vector p, patch k contributes

    L_k = mean_k[(A − mean_k A) p]
    B_k = (mean_k A − mean_window A) mean_k p
    G_k = mean_k[(A − mean_window A) p] = L_k + B_k

Replacing L with G would change the reference direction used in rotation while keeping patch positions fixed. Before training, we tested a summary of the extra term B. The phase feature is the length of the sum of complex B values divided by the sum of their lengths. It measures consistency of signed contributions. This identity applies before normalization. It does not decompose Tort MI or imply an additive change to tokens.

## IIIC screen

We fit on 73,637 training windows and evaluated 15,778 validation windows. Each comparison has its own balanced logistic readout. The primary outcome is mean AUROC over LPD vs LRDA and GPD vs GRDA with equal weights. The spatial comparisons hold waveform class fixed. L and G in the event names mean lateralized and generalized.

The local baseline includes the [K1](../iiic-shape/analysis-report.md) spectral and lateral features, within-patch moments, envelope summaries and magnitudes of B (160 columns). Each addition has six lead summaries. Shuffle permutes phase directions within windows while preserving each signed envelope offset and phase-vector length. AAC is absolute correlation of slow and fast patch-mean envelopes. Joint adds both true phase and AAC. All differences use unrounded paired values.

| Filters | Comparison | Local | +Phase | +Shuffle | +AAC | Joint | Phase − shuffle, 95% interval |
|---|---|---:|---:|---:|---:|---:|---|
| Fixed | LPD vs LRDA | .8430 | .8596 | .8430 | .8582 | .8712 | +.0166 [.0090, .0257] |
| Fixed | GPD vs GRDA | .9509 | .9540 | .9508 | .9531 | .9564 | +.0031 [−.0012, .0085] |
| Fixed | **Waveform mean** | .8969 | .9068 | .8969 | .9056 | .9138 | **+.0098 [.0055, .0148]** |
| Fixed | Spatial mean | .8996 | .8985 | .8995 | .9041 | .9028 | −.0010 [−.0025, .0000] |
| Learned | LPD vs LRDA | .8066 | .8062 | .8067 | .8396 | .8394 | −.0005 [−.0020, .0010] |
| Learned | GPD vs GRDA | .9409 | .9408 | .9408 | .9465 | .9464 | −.00005 [−.0011, .0009] |
| Learned | **Waveform mean** | .8738 | .8735 | .8737 | .8930 | .8929 | **−.0003 [−.0011, .0006]** |
| Learned | Spatial mean | .8974 | .8966 | .8973 | .9008 | .9000 | −.0007 [−.0016, .0000] |

**Decision.** With fixed bands, phase improved on local by +.0099 [.0056, .0149] and on local plus whole-window MI by +.0028 [.0005, .0054]. Phase and AAC gave similar performance when added separately, with phase minus AAC +.0011 [−.0046, .0074]. Adding phase to AAC gave +.0082 [.0041, .0132]. With the learned pair the corresponding phase minus AAC difference was −.0196 [−.0288, −.0119] and joint minus AAC was −.0002 [−.0011, .0007]. Thus the fixed-band interval criterion and the learned-pair direction criterion both failed. This screen tests one pair of learned filters, out of 120 possible edges.

**Sensitivity.** For fixed bands the mean phase advantage over shuffle was +.0100 after removing windows with any flat leads, +.0099 after excluding any waveform seen in training and +.0098 [.0065, .0145] with 736-row blocks. In single-peak and multiple-peak windows the differences were +.0158 and +.0096 respectively. The learned-pair multiple-peak estimate was −.0004. Peak counts use fixed-band fast energy. They cannot identify individual discharges. The [IIIC results](iiic.json) include all subgroup estimates and class-specific matches. Of 1,007 eligible single-peak windows, 1,005 had an energy- and peak-matched multiple-peak window of the same class. The mean resultant differences (multiple minus single) ranged from −.0060 to +.0111 across classes. Multiple peaks did not uniformly increase the resultant.

## TUEV supportive contrasts

We retained 68,445 training annotations and 15,487 validation annotations. The validation set contains 1,028 distinct complete waveforms, including only 23 with an SPSW annotation. Weights give each waveform unit mass within each pair. GPED and PLED form the positive group. A waveform may have multiple labels. Training uses all annotations.

| Other class | Distinct waveforms in pair | Fixed local | Fixed +phase | Fixed phase − shuffle, 95% interval | By annotation | Learned phase − shuffle |
|---|---:|---:|---:|---|---:|---:|
| SPSW | 189 | .2850 | .2800 | −.0085 [−.0700, .0236] | −.0337 | −.0106 |
| Background | 915 | .9665 | .9651 | −.0014 [−.0068, .0024] | −.0027 | −.0002 |
| Artifact | 234 | .8551 | .8723 | +.0169 [.0000, .0375] | +.0013 | −.0064 |

The SPSW comparison was below chance even with spectral and lateral features alone (.3463). We kept the prespecified class direction. The artifact interval touches zero to numerical precision. With 736-row blocks it spans −.0032 to +.0343. None of the three comparisons provides consistent support across filters. The peak-matching check yielded fewer than 30 matches in four of six classes. See [TUEV results](tuev.json) for counts and annotation-weighted estimates.

## Post hoc IIIC diagnostics

We specified [these comparisons](../cfc-centering-followup-20261216.md) after seeing the screen. They use the same validation windows. They do not change the decision above.

### Which filter changes the result?

We kept the same patches, label pairs and direction permutations and changed one filter at a time. The first column of contrasts compares true phase with the shuffled pairing on each filter combination's own local baseline. The second adds phase to a common 256-column baseline with spectral and lateral features plus all four sets of local controls, taking each fast-only descriptor once per fast filter. This common baseline achieved .9071.

| Slow phase | Fast envelope | Phase − shuffle | Phase added to common baseline |
|---|---|---:|---:|
| Fixed | Fixed | +.0098 [.0055, .0148] | +.0080 [.0043, .0121] |
| Fixed | Learned | +.0098 [.0052, .0150] | +.0049 [.0021, .0080] |
| Learned | Fixed | −.0002 [−.0011, .0007] | −.0003 [−.0010, .0004] |
| Learned | Learned | −.0003 [−.0011, .0006] | −.0003 [−.0007, .0001] |

For phase minus shuffle, switching the slow filter from learned to fixed raised the mean contrast by .0100 [.0061, .0149] averaged over the two fast filters. The corresponding fast-side difference was +.0001 [−.0015, .0017] and the interaction was +.0000 [−.0032, .0036]. On the shared baseline, both filter choices mattered, with a larger slow-side difference (+.0067) than fast-side difference (+.0016). These switches change passband, response, phase normalization near zero and boundary handling together. They do not identify bandwidth as the cause.

### Does phase still add to frozen tokens?

The baseline combines 2,048 pooled rotated-token features with the 112 K1 controls. We selected the fixed pair for phase and the learned pair for AAC after seeing L1. The two additions use different filters, so their difference cannot isolate a general advantage of one coupling family.

| Comparison | Baseline | +Phase | +Shuffle | +AAC | Joint |
|---|---:|---:|---:|---:|---:|
| LPD vs LRDA | .9030 | .9030 | .9030 | .9073 | .9071 |
| GPD vs GRDA | .9743 | .9741 | .9744 | .9750 | .9749 |
| **Waveform mean** | .9387 | .9386 | .9387 | .9411 | .9410 |
| LPD vs GPD | .9542 | .9566 | .9541 | .9596 | .9611 |
| LRDA vs GRDA | .8451 | .8449 | .8452 | .8462 | .8461 |
| Spatial mean | .8997 | .9008 | .8996 | .9029 | .9036 |

For waveform discrimination, the change from adding phase was −.0001 [−.0014, .0012]. True minus shuffled phase was −.0001 [−.0014, .0011]. The AAC increment was +.0025 [.0011, .0043], larger in the lateralized pair (+.0043) than the generalized pair (+.0007). Joint minus AAC was −.0002 [−.0014, .0010]. AAC also improved the mean spatial readout by +.0032 [.0002, .0077]. These comparisons describe conditional linear readout. A common event can affect both envelopes. No neural intervention or six-way improvement follows from this comparison.

### K1 decision scores

These counts come from [K1's original two classifiers](../iiic-shape/analysis-report.md), independently of any L1 probe. The original six-way validation κ values were reproduced at .5629 for identity and .5388 for rotation. Each cell gives the number of windows where the competitor scored above the true class, followed by the number where that competitor won among all six classes. Several competitors can simultaneously exceed the true score. There were no exact ties with other classes in these rows.

| True label | Model | Other | SZ | LPD | GPD | LRDA | GRDA |
|---|---|---:|---:|---:|---:|---:|---:|
| LPD | Identity | 285 / 113 | 216 / 132 | — | 190 / 152 | 156 / 87 | 68 / 11 |
| LPD | Rotation | 378 / 175 | 324 / 231 | — | 251 / 165 | 160 / 91 | 152 / 56 |
| GPD | Identity | 155 / 89 | 379 / 334 | 65 / 6 | — | 42 / 5 | 128 / 73 |
| GPD | Rotation | 146 / 76 | 385 / 353 | 75 / 14 | — | 31 / 0 | 147 / 85 |
| LRDA | Identity | 874 / 387 | 640 / 350 | 395 / 138 | 218 / 2 | — | 658 / 312 |
| LRDA | Rotation | 1108 / 432 | 838 / 467 | 653 / 171 | 445 / 4 | — | 934 / 468 |
| GRDA | Identity | 833 / 484 | 445 / 198 | 217 / 53 | 292 / 177 | 439 / 189 | — |
| GRDA | Rotation | 543 / 339 | 332 / 180 | 168 / 42 | 339 / 207 | 210 / 84 | — |

| Spatial pair | Margin AUROC, identity → rotation | Wrong sign at zero | Wrong counterpart wins all six |
|---|---|---|---|
| LPD vs GPD (4,642) | .9862 → .9803 | 255 → 326 | 158 → 179 |
| LRDA vs GRDA (5,143) | .8709 → .8712 | 1,097 → 1,144 | 501 → 552 |

The LRDA vs GRDA ranking was similar, while the directions of errors changed. For true LRDA, GRDA exceeded it in 276 more windows and won in 156 more. For true GRDA, LRDA exceeded it in 229 fewer and won in 105 fewer. These opposing changes explain the net 47 additional binary errors and 51 additional six-way swaps. They motivate checking class-score offsets separately from ranking and competition with other classes. The models were trained on different hardware. This analysis does not identify the cause of those offsets.

### Does amplitude coupling depend on timing and lead?

We chose this [additional diagnostic](../cfc-centering-aac-20261216.md) after seeing the token result. These [estimates](aac.json) reuse the same validation set. The baseline adds 48 marginal envelope summaries to the 2,160 token and spectral controls. The three alternatives each add six columns and share the same valid leads. We compare simultaneous absolute envelope correlation within each lead to a circular shift of the slow envelope by 10–30 patches and to simultaneous pairing with the mirror lead. The mask requires both partners to be valid. It excludes 7,672 validation lead-windows before training-median imputation.

| IIIC comparison | Marginal controls | Simultaneous | Shifted | Mirrored | Simultaneous − shifted | Simultaneous − mirrored |
|---|---:|---:|---:|---:|---:|---:|
| LPD vs LRDA | .90688 | .90999 | .90690 | .90752 | +.00309 | +.00247 |
| GPD vs GRDA | .97439 | .97478 | .97439 | .97487 | +.00039 | −.00009 |
| **Waveform mean** | .94063 | .94238 | .94065 | .94119 | +.00174 | +.00119 |
| LPD vs GPD | .96032 | .96432 | .96045 | .96530 | +.00387 | −.00097 |
| LRDA vs GRDA | .85134 | .85249 | .85162 | .85098 | +.00087 | +.00150 |
| Spatial mean | .90583 | .90840 | .90604 | .90814 | +.00237 | +.00026 |

The waveform increment over the marginal controls was +.00175 [.00078, .00292]. The differences against shifted and mirrored pairings were +.00174 [.00074, .00296] and +.00119 [.00011, .00227]. Excluding all validation windows with flat leads gave +.00175 and +.00112 against those two controls.

The clearest comparison was **LPD vs LRDA**. Simultaneous pairing beat shifted by .00309 [.00124, .00548] and mirrored by .00247 [.00066, .00443]. For GPD vs GRDA both intervals included zero. We did not test a between-group interaction. This small signal could arise from a common transient affecting both envelopes. Absolute correlation also discards the sign. The analysis does not establish physiological coupling, label specificity across populations or clinical utility.

**Method implication.** The [earlier AAC replacement](../../../docs/3-experiments.md#f3) changed the within-patch phase reference. This experiment kept those tokens and tested correlations **across** patch means. The next falsifiable prediction is that preserving same-time, same-lead envelope products before spatial pooling should help the lateralized comparison on independent data. Keep the phase path fixed. Compare equal-width timing and lead controls, and check six-way predictions separately. We have no evidence yet that this change improves a trained classifier.

## Reproduction and checks

All 50 tasks finished on Torch with one CPU each, using 3,714 allocated CPU seconds in total. The 222 fitted readouts include 126 in the screen, 60 in the filter and shared-baseline comparisons, 20 on tokens and 16 in the final AAC check. Run [verify.py](verify.py) with Python 3 to check the published aggregates. The two plans were committed before their respective stages. Input files and private arrays stayed on Torch. The public JSON reports contain aggregates, job IDs and SHA-256 digests. The IIIC reference has an unbound protocol field in the historical ledger. We used the pinned K1 train and validation arrays here. The exported filters are from the existing best-validation checkpoints, so the validation readouts are exploratory. The two datasets use different event definitions, window lengths and label frequencies.

| Stage | Source commit | Slurm jobs |
|---|---|---|
| [Input and checkpoint verification](../../../scripts/experiments/centering_inputs.py) | 88876ce | 26784846, 26784847 |
| [Extraction](../../../scripts/experiments/centering_features.py) | 408afa5 | 26784995 and 26784996, each 0–7 |
| [Locked screen](../../../scripts/experiments/centering_stats.py) | a98f2aa | 26785148, 26785149 |
| [Filter swaps and token probes](../../../scripts/experiments/centering_followup.py) | 51d1e6b | 26785404 (0–7), 26785405 (0–3) |
| [Combined contrasts and verification](../../../scripts/experiments/centering_compare.py) | bfaa02e | 26785655 |
| [AAC timing and lead controls](../../../scripts/experiments/centering_aac.py) | 8a77dd6 | 26786089 and 26786090 (each 0–7), 26786091 |

Use the [Slurm entry point](../../../scripts/experiments/centering.slurm) in the above order with a hash-checked source tree per stage. Run inputs, features and stats for iiic and tuev, then cross, tokens, compare, aac, aac_fit and aac_collect for iiic. The two original results are hash-bound to the follow-up. A fresh rerun needs a separate private directory and a new binding of receipts because job IDs change.

- **Filters.** The fixed analytic FFT bands cover [0.5, 4) and [13, 30) Hz. The frozen Sinc indices nearest the two reference centers were 5 and 12 on IIIC (2.145–2.955 and 19.060–26.007 Hz) and 4 and 12 on TUEV (1.712–2.365 and 20.641–28.217 Hz). These edges are filter parameters. Actual responses also depend on finite kernel length. Both datasets use 16 leads at 200 Hz.
- **Numerics.** Across all original shards the maximum scaled residual of G − L − B was below 4 × 10⁻¹⁶. In IIIC validation, 6,128 lead-windows had undefined phase statistics, all on flat leads. Of the remaining lead-windows, one patch accounted for more than half of the B magnitude in 2 fixed and 6 learned cases. TUEV validation had zero undefined and zero dominated lead-windows with either filter pair.
- **Duplicates.** IIIC had 15,560 distinct validation waveforms. One waveform was common to train and validation (813 and 219 rows), with every lead flat. TUEV had no exact train–validation overlap. Exact matches do not check subject identity. We grouped repeated TUEV rows at the first occurrence before any pair selection and verified unit total weight in each comparison.
- **Estimation.** Lead-level missing values use training medians before pooling. Each pair uses training-only column imputation, scaling and a balanced logistic classifier with C = 0.1. The four [K1 baselines](../iiic-shape/analysis-report.md) for spectral features, spectral plus MI and spectral plus rotated tokens were reproduced to four decimals. Direction permutations use seed 20261216 with separate shard and dataset streams. One random permutation per window gives one negative control.
- **Intervals.** Paired percentile intervals use 2,000 draws of 368-row blocks (43 IIIC and 38 TUEV blocks), seed 20261215. We average the two IIIC AUROCs within each draw before taking percentiles. The fits are fixed. The blocks approximate local dependence and do not establish subject-level uncertainty. On TUEV, 4 draws lacked one class for SPSW, 1 for background and 1 for artifact. Intervals use the remaining draws. Direct weighted AUROC calculations matched the block code for 168 checks covering both datasets, both filter pairs, phase, shuffle and AAC, each at the original sample and draws 1, 83 and 2,000. There is no adjustment across secondary contrasts.
