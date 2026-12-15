# Units, contrasts and uncertainty

The analysis plans were fixed before computing each new set of results. Earlier tests on these datasets were already available. All reported intervals condition on the trained models or fitted probes. Only the sleep analysis and the separate ISRUC atlas check resample whole subjects.

## Whole-window probes

The [atlas](../../experiments/audits/v6-atlas.md) uses 96 spectral summaries and 18 PAC summaries per row. Each corpus selects a single regularization strength using spectral-only validation. All probes and scalers fit training data only. Five independently permuted PAC controls preserve the joint distribution of the added columns. Scores use argmax κ on multiclass windows or epochs, trapezoidal PR-AUC for seizure tasks and AUROC on TUAB windows. Percentile intervals use 2,000 draws of paired, consecutive, 368-row blocks, without correction across tasks. The 736-row checks retain the same four positive intervals. All primary draws were valid.

| Dataset | Metric | Validation Δ | Test Δ [95%] | Test Δ over mean of five permutation controls [95%] |
|---|---|---:|---:|---:|
| TUEV | κ | −0.0088 | +0.0680 [0.0384, 0.0986] | +0.0679 [0.0380, 0.0987] |
| IIIC | κ | +0.0542 | +0.0514 [0.0323, 0.0700] | +0.0525 [0.0332, 0.0711] |
| ISRUC | κ | −0.0007 | −0.0048 [−0.0131, 0.0027] | −0.0039 [−0.0125, 0.0037] |
| TUSZ | PR-AUC | +0.0115 | +0.0170 [0.0049, 0.0347] | +0.0173 [0.0052, 0.0352] |
| CHB-MIT enriched | PR-AUC | +0.0325 | +0.1320 [0.0501, 0.2192] | +0.1343 [0.0524, 0.2212] |
| TUAB legacy | AUROC | +0.0016 | +0.0009 [−0.0011, 0.0027] | +0.0010 [−0.0010, 0.0027] |

The TUEV result differs from the [earlier power comparison](../../experiments/audits/pac-power-increment-20261123.md), whose 30 power columns, summaries, regularization and resampling yielded a κ increment of +0.102. The [IIIC mapping](../../experiments/audits/v6-iiic.md) follows the published human-label convention. Enriched CHB-MIT contains 162 added positive windows and two test subjects. The older TUAB train and validation splits share three subjects. Only test-time weights change in the [TUEV duplicate sensitivity](../../experiments/audits/v6-atlas-coblock.md).

## Paired TUEV analysis

The [bridge plan](../../experiments/audits/v6-bridge-plan.md) fixes the adjustment and direction criterion. The [support check](../../experiments/audits/v6-support.md) identifies 144 signals with more than one label. Across 29,421 annotations we keep every label and assign copies to the block containing their first appearance. We sample 77 such blocks with replacement 10,000 times using NumPy generator seed 20261215. The gate selects at least one channel at or above the training δ–β q90. The outcome is 100 times the difference of correctness indicators. Fit linear models within each class and seed, adjusting for five log energies and median gated slow cycles. Interval levels reflect four primary comparisons. Full support, unadjusted contrasts, waveform weights and other classes appear in the [paired results](../../experiments/audits/v6-bridge.md).

| Class | Gated rows / waveforms | Seed 0 adjusted slope [98.75%] | Seed 2 adjusted slope [98.75%] |
|---|---:|---:|---:|
| GPED | 3,954 / 519 | −6.09 [−29.30, +18.53] | +9.69 [−11.23, +22.29] |
| PLED | 1,475 / 517 | −6.04 [−15.51, +8.33] | +9.81 [−10.62, +29.42] |

Slopes use percentage points per four effective patches. With equal waveform weights, GPED estimates become +2.69 and +8.08, again with intervals including zero. For the [pooled readout sensitivity](../../experiments/audits/v6-readout-sensitivity.md), each draw recomputes target variances and clips each summary R² at zero. The per-window error analysis instead uses untruncated errors normalized by full-test target variance. Interpreting the two scales interchangeably would be incorrect.

## Detector and descriptive profiles

- [Sleep](../../experiments/audits/v6-sleep.md) uses a separate synthetic evaluation split, with 600 examples per family and Wilson intervals for synthetic rates. For the planned stage comparison we pool N2 and N3 within subject, subtract wake, and average ten paired differences. The 10,000-draw subject interval for the candidate rate difference is +0.0365 percentage points [−0.0655, +0.1261]. Two-sided exact sign flips assume independent subjects and symmetric null differences. Holm correction covers the rate and MI contrasts. Both adjusted p-values are 0.50.
- [Profiles](../../experiments/audits/v6-cluster.md) use 5,246 distinct waveform–channel pairs from 1,227 waveforms. The primary fit fixes three clusters, 30 starts and seed 1215. Share intervals resample 2,000 sets of whole waveforms with the partition fixed. Stability uses 100 refits evaluated on omitted waveforms. The median adjusted Rand index is 0.954. Agreement with the original fit falls to 0.270 after dropping the carrier coordinate and 0.380 when fitting at q75. This sensitivity limits mechanistic interpretation.
