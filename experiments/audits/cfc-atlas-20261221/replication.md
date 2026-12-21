# Independent audit of CFC atlas E13, E14 and the class breakdown

**A · E13 — holds with a change.** TUEV → IIIC reproduced at **+37.4 mbit [15.6, 55.9]** against perm and **+39.7 [16.9, 58.4]** against perm2. These are target-cross-calibrated, block-clustered estimates on the three selected classes. The source-standardized raw-logit sensitivity was also positive in both comparisons.

**B · E14 — holds with a change.** The gains on frozen embeddings and the spectrum–PAC ridge gap reproduced. The scope of the result is incremental value under the tested frozen embeddings and readouts. CBraMod's TUEV pretraining exposure remains unverified, and the atlas's LaBraM position assignment differs from the authors' TUEV frontend.

**C · Class breakdown — holds with a change.** PLED and LPD were the largest pooled class point estimates in TUEV and IIIC, respectively, against both permutations. PLED also led on test alone and with equal weighting of distinct waveforms. On the IIIC test split, seizure slightly outranked LPD against both permutations.

## Numerical method

I fit independent class-balanced multinomial L2 readouts with a SciPy optimizer, Torch matrix products and a NumPy calibration objective. I used accepted cache order, source training labels, stored recipe C for exact transfer replay and the training-only E14 grid for verification. No atlas fit, gain or general modules were imported. The second control was stored `local_perm2`, a second draw of the same block permutation. I independently fit the temperature and per-class offsets, pairing the same calibration folds across arms. My intervals below are percentile intervals from 10,000 paired, whole-cluster resamples of the scored losses. I also computed delete-one-cluster jackknife intervals in the JSONs. Both condition on the fitted readouts and calibration. TUEV groups are replayed patients. IIIC groups are the available `first exact-waveform row // 368` proxy. The original intervals use a different small-sample t procedure.

## A · Cross-cohort readout on three classes

| Direction and preprocessing | Atlas real − perm | Audit real − perm | Audit real − perm2 |
|---|---:|---:|---:|
| TUEV → IIIC, own scale and target cross-calibration | +37 [17, 58] | +37.4 [15.6, 55.9] | +39.7 [16.9, 58.4] |
| TUEV → IIIC, source scale and target cross-calibration | +37 [17, 57] | +37.0 [15.8, 55.3] | +39.3 [17.2, 57.9] |
| TUEV → IIIC, own scale and raw logits | | +25.8 [−15.8, 65.6] | +34.0 [−8.7, 74.0] |
| TUEV → IIIC, source scale, target median fill and raw logits | | +107.5 [12.1, 198.9] | +102.8 [8.6, 192.6] |
| TUEV → IIIC, source scale, target median fill and source-validation calibration | | +504.1 [392.1, 611.0] | +528.0 [416.0, 635.0] |
| IIIC → TUEV, own scale and target cross-calibration | +179 [−8, 366] | +181.1 [36.2, 286.5] | +188.1 [40.1, 306.5] |
| IIIC → TUEV, source scale and target cross-calibration | +54 [−22, 130] | +54.0 [−6.9, 109.8] | +72.0 [9.3, 133.2] |

The forward fit used 56,382 source rows and scored 15,089 target rows in 85 proxy blocks. The reverse fit used 35,208 source rows and scored 41,103 rows from 126 TUEV patients. In the original forward protocol, the perm-vs-perm2 null was +2.3 [−0.3, 5.0]. The reverse result has a positive point estimate, with inference sensitive to scale, permutation and interval method. The +504 mbit sensitivity is dominated by poor transfer of the source calibrator to the perm arm. In this setting, the real arm scored 1.236 bits, the perm arm 1.740 and chance is 1.585. The raw source-standardized comparison avoids fitting calibration to the target labels. Its missing-value fill still uses the target cohort. When fill also comes exclusively from source training, real − perm is +268.0 [64.7, 522.5] and real − perm2 is +267.4 [60.7, 527.1]. The large change from +107.5 and +102.8 with target median fill makes the raw-logit magnitude sensitive to the imputation of invalid target rows.

## B · Frozen readouts

| Cohort, encoder | Atlas real − perm | Audit real − perm | Audit real − perm2 | Test only, fitted val calibration, real − perm |
|---|---:|---:|---:|---:|
| IIIC, CBraMod | +106 [88, 125] | +106.3 [88.3, 123.5] | +105.9 [88.3, 122.6] | +107.1 [78.5, 133.8] |
| TUEV, CBraMod | +250 [148, 352] | +248.8 [151.1, 310.6] | +241.7 [146.3, 299.3] | +166.3 [99.7, 211.4] |
| IIIC, LaBraM | +112 [87, 138] | +112.4 [89.1, 136.6] | +112.8 [89.0, 137.2] | +108.3 [66.3, 151.8] |
| TUEV, LaBraM | +172 [86, 257] | +171.8 [92.7, 227.0] | +169.2 [91.3, 222.6] | +130.3 [78.7, 171.1] |

### Stronger CBraMod readouts

| Cohort, readout | Embedding-only loss (bits) | Real − perm | Real − perm2 | Test-only real − perm / perm2 |
|---|---:|---:|---:|---:|
| IIIC, per-lead mean and SD, linear | 1.868 | +97.4 [80.6, 113.6] | +97.9 [81.8, 113.7] | +96.8 [68.0, 124.5] / +96.5 [68.5, 123.5] |
| IIIC, released embedding, MLP | 1.827 | +109.9 [85.0, 137.4] | +105.4 [83.9, 129.0] | +100.7 [65.8, 134.1] / +101.2 [73.2, 128.8] |
| IIIC, per-lead mean and SD, MLP | 1.853 | +76.7 [44.7, 108.7] | +83.7 [62.2, 104.3] | +90.1 [32.5, 145.4] / +74.6 [35.7, 108.9] |
| TUEV, per-lead mean and SD, linear | 1.819 | +201.4 [108.7, 256.3] | +198.7 [107.0, 252.1] | +97.1 [38.7, 139.5] / +95.4 [38.6, 136.7] |
| TUEV, released embedding, MLP | 2.055 | +249.5 [122.5, 339.0] | +244.7 [119.1, 330.2] | +148.8 [73.8, 199.0] / +151.7 [78.8, 200.1] |
| TUEV, per-lead mean and SD, MLP | 2.439 | +249.3 [129.7, 327.5] | +198.6 [79.4, 270.7] | +215.8 [111.6, 288.6] / +133.3 [48.0, 189.7] |

Per-lead mean and SD produce 6,400 columns instead of 3,400. The MLP uses one 192-unit GELU layer, 0.25 dropout and AdamW. An inner training fold chooses each arm's stopping epoch, followed by a full-training refit. The TUEV tuning fold is patient-disjoint. IIIC uses the available positional fold. The linear released-embedding losses were 1.843 bits on IIIC and 1.866 on TUEV. Several higher-capacity variants have worse embedding-only loss, especially the TUEV mean/SD MLP. Its two held-test perm arms also differ by 82.5 mbit, so the magnitude is sensitive to the surrogate draw.

**Step 3 in one sentence.** Per-lead pooling and the tested small MLPs retained a gain on either cohort, which supports incremental value for these readouts while leaving encoder-wide absence of coupling unestablished.

### Ridge readout on the released embeddings

Values are the mean of held-out per-column R². The clipped outputs reproduce the reported range. The median is much lower than the mean for TUEV PAC and depends on the mixture of bands and summaries.

| Cohort, encoder | Spectrum clipped / raw | PAC clipped / raw | Median PAC raw |
|---|---:|---:|---:|
| IIIC, CBraMod | .7563 / .7511 | .1914 / .1900 | .1804 |
| TUEV, CBraMod | .6933 / .6890 | .0903 / .0899 | .0137 |
| IIIC, LaBraM | .7905 / .7865 | .2101 / .2093 | .2069 |
| TUEV, LaBraM | .7077 / .7010 | .0468 / .0475 | .0129 |

### LaBraM position sensitivity

Averaging the two learned electrode position vectors for each bipolar lead gave the following result. The original first-endpoint adapter replay matched the first 64 stored embeddings bit for bit in each of six splits. The alternative is a position sensitivity on the existing waveform cache, with the same checkpoint and a training-only C selection. The gain survived in both cohorts, with a change of −3.9 mbit on IIIC and +9.9 mbit on TUEV against the first permutation.

| Cohort | Real − perm | Real − perm2 | Test embedding shift RMSE |
|---|---:|---:|---:|
| IIIC | +108.5 [86.9, 131.1] | +108.3 [86.0, 131.4] | 1.266 |
| TUEV | +181.7 [105.2, 234.9] | +177.3 [102.6, 228.6] | 1.413 |

## C · Pooled class decomposition on top of M

Pooled means in mbit within each class, before the one-sixth class weight used for the overall score.

| TUEV class | Atlas perm | Audit perm | Audit perm2 | IIIC class | Atlas perm | Audit perm | Audit perm2 |
|---|---:|---:|---:|---|---:|---:|---:|
| SPSW | +63.1 | +63.1 | +51.3 | Other | +60.3 | +60.3 | +67.2 |
| GPED | +200.2 | +200.2 | +195.4 | SZ | +61.2 | +61.1 | +64.3 |
| PLED | +239.9 | +239.9 | +237.1 | LPD | +91.5 | +91.5 | +90.3 |
| EYEM | −11.9 | −11.9 | −2.4 | GPD | −13.7 | −13.6 | −10.6 |
| ARTF | −54.8 | −54.9 | −60.9 | LRDA | +28.1 | +28.2 | +37.6 |
| BCKG | −8.8 | −8.8 | −4.3 | GRDA | +46.9 | +47.0 | +48.6 |

- **TUEV.** Atlas PLED +240 [86, 394] versus replay +239.9 [123.3, 383.2] and +237.1 [115.2, 383.1] against perm and perm2. The 24 PLED patients contribute about 48% of the sum of positive class terms under perm. GPED is the next-largest point estimate, +200.2 [−60.4, 349.5]. Equal waveform weighting increases PLED to +315.4 [210.1, 434.1] and reduces GPED to +79.6 [−65.1, 212.7]. PLED remains largest on test at +335.1 [237.1, 464.3].
- **IIIC.** Atlas LPD +92 [59, 124] versus replay +91.5 [61.0, 119.7] and +90.3 against perm2. LPD accounts for about 32% of the pooled positive class terms under perm. On test alone, LPD was +71.0 mbit against perm and +70.1 against perm2. Seizure was +77.0 and +71.5. Pooled IIIC perm-vs-perm2 differed by +3.8 [0.4, 7.3] mbit. Show the second control and treat the class ordering as descriptive.

## What could change the interpretation

| Finding and source | Effect on these claims |
|---|---|
| **E13 target labels enter preprocessing and calibration.** `cfc_atlas_general.py:177–199` uses labels to select the three target classes before calculating the target scale. `cfc_atlas_report.py:105–122` then estimates an arm-specific temperature and offsets from the opposite target fold. | The +37 mbit estimates separability in a labeled target evaluation protocol. The source-standardized raw sensitivity supports transfer. The source-val sensitivity is unstable across arms. |
| **IIIC groups are positional proxies.** `cfc_atlas_report.py:126–151` uses the first matching waveform index divided by 368 and offsets validation/test group IDs. No accepted row-to-patient keys were available. Manifest subject sets are disjoint (862 train, 545 val, 540 test), but block-cross-fitted calibration can put a patient on both sides. | IIIC interval coverage at the patient level cannot be verified. Keep “block-clustered” in A, B and C and avoid a patient-level significance claim. TUEV val/test subject sets and exact waveforms are disjoint. |
| **IIIC retains one exact waveform across all splits.** `preprocessing/iiic.py:97–137` deduplicates release keys and splits patients, which does not deduplicate signal content. `cfc_atlas_report.py:132–139` keeps all IIIC rows. The shared waveform is identically zero on all 16 leads and contributes 219 validation and 186 test rows. | The waveform also occurs in 813 training rows. Excluding it changes A from +37.4 to +37.0 [15.0, 55.7] (+39.3 [16.2, 58.1] with perm2), IIIC CBraMod B from +106.3 to +106.7 [88.7, 124.0] (+106.4 [88.8, 123.1] with perm2) and C LPD from +91.5 to +91.4 [61.1, 119.4] (+90.4 [60.4, 117.7] with perm2). The B and C refits also exclude the shared waveform during training. |
| **TUEV annotation multiplicity.** `preprocessing/tuev.py:87–123,143–160` extracts a full multilead row for each annotation, even for repeated event times. I verified 8,650 / 1,028 / 3,243 distinct waveforms in 68,445 / 15,487 / 29,421 train/val/test rows. Zero subjects, EDF names, EDF digests or exact full windows overlap across splits. | The TUEV point estimates weight annotations. PLED survives equal waveform weighting. The GPED class estimate is substantially smaller under that estimand. |
| **Selection folds can mix patients and waveforms.** `cfc_atlas_probe.py:156–179,198–207,290–310` standardizes on all training rows before inner C selection. `cfc_atlas_encoders.py:150–172` selects C on positional train fold 0. Its TUEV fit/held overlap comprises 26 patients and 2,675 held rows with waveforms also in the fit side. For the baseline M C at fold 4, the corresponding counts are 21 and 3,762. IIIC fold 0 and 4 have 97 and 181 overlapping held rows of one waveform, respectively. | In-sample training protocol selection can favor repeatable within-patient structure. The A/B/C readouts use C from the source training split and share it between real/perm arms. E14 independently reselected all four recorded C values. The separate candidate cohort path chooses C on rows also reported in OOF summaries (`cfc_atlas_candidates.py:156–187`, `cfc_atlas_encoders.py:161–187`). Those cohorts are outside this audit. |
| **Calibration fallback and target imputation.** `cfc_atlas_report.py:114–122` falls back to in-sample calibration if no valid two-way split exists. `cfc_atlas_general.py:73–80` uses each cohort's own median even in source-scaling mode. | The independent replay found two usable folds in every reported A–C comparison. All audited TUEV coupling/marginal arrays are finite. IIIC has 813 train, 219 validation and 186 test rows with non-finite values in all coupling and marginal columns, so median imputation applies there. The exact-waveform exclusion sensitivity addresses the cross-split component. The fallback remains relevant to other cohorts. |
| **LaBraM bipolar positions and architecture scope.** `cfc_atlas_encoders.py:70–73,93–103` assigns each bipolar trace the first electrode's position. That gives 14 distinct positions across 16 traces, with FP1 and FP2 repeated. CBraMod's run lambda ignores the supplied names and uses its native index-grid encoder. The official LaBraM TUEV code uses 23 referential channels. | The released LaBraM numbers describe the atlas adapter. The vocabulary assigns the 16 bipolar leads positions 121–136, but the frozen table has only indices 0–128. Eight indices are out of range. The `norm[-16:]` debug print at `cfc_atlas_encoders.py:68–69` mixes eight non-bipolar positions with eight bipolar positions. The endpoint-average sensitivity keeps the same 16-channel input. [LaBraM fine-tuning channel list](https://github.com/935963004/LaBraM/blob/main/run_class_finetuning.py#L197-L203) · [LaBraM position vocabulary](https://github.com/935963004/LaBraM/blob/main/utils.py) |
| **E14 embedding definition and pretraining overlap.** `cfc_atlas_encoders.py:36–43,97–106,146–149` uses default released CBraMod weights, and E contains 3,200 per-lead temporal means plus 200 temporal SDs averaged across leads. The CBraMod paper treats the TUEG default and TUEV-excluded variant separately. The atlas receipt provides a weights hash, with no exclusion manifest. | Use the actual E definition. A clean pretraining-unseen TUEV claim for this CBraMod checkpoint is unverified. LaBraM's authors report excluding the TUAB/TUEV recordings in their main setup, without a patient crosswalk for these stored weights. [CBraMod paper, Appendix E.7](https://proceedings.iclr.cc/paper_files/paper/2025/file/bbbd6d915cb90be21c1254a82d45cedd-Paper-Conference.pdf#page=26) · [LaBraM paper](https://proceedings.iclr.cc/paper_files/paper/2024/file/47393e8594c82ce8fd83adc672cf9872-Paper-Conference.pdf) |
| **Ridge target clipping and inner preprocessing.** `cfc_atlas_encoders.py:110–135` fits training feature scales before the inner split, clips standardized train/evaluation outcomes to ±5 and floors the evaluation sum of squares at 1e−12. The ridge map has no fitted intercept. | The table above gives the measured effect of removing target clipping. The spectrum–PAC gap remains, including on the raw targets. These are columnwise reconstruction scores for the selected summaries. |
| **Permutation numerical paths and limits.** `cfc_atlas_features.py:134–165,228–252,453–466` applies the same local attributes and summaries. Real and perm use the matrix-product diagonal for the four relations. Perm2 uses an algebraically equivalent elementwise product/reduction, with different floating-point reduction order. Both draws move all fast-band leads together and preserve the marginals, but change time correspondence and some between-band transient alignment. `cfc_atlas_features.py:38–43,70–77` makes the six distant PPC specifications three frequency pairs with two ratios each. | Alternate-control numbers are above. The comparison tests the predictive value of preserving cross-frequency alignment under this surrogate, including shared transients or harmonics. Physiological interaction is unidentifiable from this comparison. PPC has the advertised width with three distinct frequency pairs crossed with two ratios. |
| **Labels, files and units.** `cfc_atlas_general.py:29–30,61–70`, `cfc_atlas_data.py:37–44,74–89`, `cfc_atlas_encoders.py:77–103`. The indices match the released label order. TUEV BCKG and IIIC Other are operational negatives with different definitions. TUEV windows are 5 s with a 45 Hz atlas upper edge. IIIC windows are 10 s and 40 Hz. Both use µV/100, consistent with the pinned author pipelines. | E13 is a three-class harmonization under a cohort shift. I found no extra or missing factor of 100. Full CBraMod feature replay matches every stored embedding value across all 220,548 windows. On 294 selected feature rows across six splits, all finite masks matched and the maximum absolute replay error was 1.2e-06. Feature and embedding file hashes matched the recorded digests. [CBraMod loader](https://raw.githubusercontent.com/wjq-learning/CBraMod/main/datasets/tuev_dataset.py) · [LaBraM engine](https://github.com/935963004/LaBraM/blob/main/engine_for_finetuning.py) · [SPaRCNet class order](https://github.com/bdsp-core/Rapid_IIIC_Labeling_GUI_MultipleEEGs) |
| **Cross-cohort overlap.** The IIIC source is Massachusetts General Hospital and the TUEV source is Temple University Hospital. There is no shared manifest identifier, and the local identifiers are dataset-specific. Window duration and preprocessing differ. | No positive evidence of cross-cohort shared recordings. Cross-hospital patient identity and edited-recording overlap cannot be excluded from these files. [SPaRCNet paper](https://bdsp-core.github.io/cdac-downloads/2023_Jing_Neurology_36878708.pdf) · [TUH corpus description](https://isip.piconepress.com/conferences/ieee_spmb/2017/papers/p01_13.pdf) |

## Audit artifacts

Scripts, aggregate JSONs and job receipts stay in the private maintenance folder `op-cfc-atlas-20261221/check/` and on Torch in `check-20261221/`. The feature, readout, report, transfer and encoder source digests match the frozen snapshot `src-14`. No patient codes, row-level arrays, predictions or EEG were copied. The repository was read only at `4ca4b0e`.
