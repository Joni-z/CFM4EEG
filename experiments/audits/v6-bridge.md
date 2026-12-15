# TUEV persistence, PAC readout and recall · 2026-12-15

**The persistence of δ→β coupling did not reliably predict the recall advantage of rotation within GPED or PLED.** Both labels passed the support checks. In each, the adjusted slope changed sign between the two fitted pairs of models. The intervals allow sizable benefits and harms. This post hoc analysis used previously studied test windows, with the [diagnostic plan](v6-bridge-plan.md) fixed before computing the new contrasts. [All estimates, support checks and hashes](v6-bridge.json) are available.

## Focal comparisons

Take the median effective number of 0.25 s patches contributing to coupling across channels exceeding or equaling the training X001 q90 of 0.023871256. In each class and seed, the outcome is correctness with rotation minus correctness with independently trained identity, multiplied by 100. Its mean is a recall difference in percentage points (pp). Slopes express change in that difference per **four additional effective patches**. Linear adjustment uses five channel-mean log band energies and median slow cycles over the selected channels.

| Label | Seed | Raw slope [95%] | Adjusted slope [98.75%] | Adjusted, equal waveform weight [95%] |
|---|---:|---:|---:|---:|
| GPED | 0 | +25.36 [−26.57, +50.74] | −6.09 [−29.30, +18.53] | +2.69 [−9.73, +15.11] |
| GPED | 2 | +5.49 [−13.39, +18.10] | +9.69 [−11.23, +22.29] | +8.08 [−3.16, +14.97] |
| PLED | 0 | −7.06 [−16.65, +3.42] | −6.04 [−15.51, +8.33] | −7.12 [−13.38, +1.45] |
| PLED | 2 | +6.15 [−7.39, +17.97] | +9.81 [−10.62, +29.42] | +2.33 [−6.93, +11.76] |

The primary analysis weights annotations equally. Median persistence [IQR] was 10.88 [8.86, 12.29] in gated GPED and 10.69 [8.99, 11.91] in gated PLED. Residual SDs after adjustment were 2.09 and 2.16 effective patches. All 10,000 bootstrap fits were valid per focal contrast. The 98.75% intervals apply Bonferroni correction to the four primary adjusted slopes. Neither class met the fixed criterion for a consistent positive or negative association.

## Readout and classification on the same windows

The frozen linear PAC probe predicts 18 outputs (six channel summaries for each of X001–X003). For each output, subtract the rotation probe's squared error from the identity probe's and divide by that output's **full-test** variance, then average. Positive values mean lower error with rotation. A subgroup mean can exceed one, since the denominator comes from the whole test set. These quantities use a different scale from within-class R². Intervals below are descriptive 95% intervals.

| Gated windows | Seed | Normalized error reduction | Raw recall difference (pp) |
|---|---:|---:|---:|
| GPED | 0 | +1.274 [+0.555, +1.782] | +22.28 [−17.76, +53.67] |
| GPED | 2 | +0.972 [+0.384, +1.426] | −11.10 [−23.99, −4.16] |
| PLED | 0 | +0.008 [−0.029, +0.043] | −4.20 [−17.45, +8.69] |
| PLED | 2 | −0.004 [−0.041, +0.030] | −1.08 [−6.54, +6.04] |

On gated GPED windows both rotation probes reduced average error, while the observed recall change reversed direction. Equal waveform weighting reduced these probe estimates to +0.578 and +0.441. Across all 29,421 rows, the same calculation yields unclipped ΔR² of +0.1525 and +0.1414. The original [feature-profile](feature-profile-tuev-20261213.md) convention clips each output's R² at zero before averaging and reproduces +0.1555 and +0.1417. The evidence distinguishes PAC readout from recall. No mediation or biological mechanism is identified.

## Coverage and sampling

A window enters the slope analysis if at least one channel reaches the gate. The 21,098 other windows are reported separately in JSON, with no persistence imputation. The last column counts distinct waveforms with different correctness outcomes within each seed pair.

| Label | All annotations | Gated annotations | Gated waveforms | Occupied blocks | Discordant waveforms (s0 / s2) |
|---|---:|---:|---:|---:|---:|
| SPSW | 567 | 102 | 8 | 3 | 2 / 0 |
| GPED | 4,677 | 3,954 | 519 | 27 | 203 / 88 |
| PLED | 1,998 | 1,475 | 517 | 22 | 120 / 92 |
| EYEM | 329 | 19 | 9 | 8 | 1 / 2 |
| ARTF | 2,204 | 381 | 63 | 21 | 17 / 1 |
| BCKG | 19,646 | 2,392 | 123 | 36 | 16 / 14 |

SPSW and EYEM lack sufficient independent waveform support for adjusted slopes. Only 2,528 and 1,271 respective draws retained full rank. SPSW has eight distinct waveform inputs for eight coefficients. Consequently its nominal interval among valid draws degenerates. ARTF seed 2 has one discordant waveform. These numerical fits remain in the JSON with support flags and carry no inferential interpretation.

The cache contains **3,243 distinct 16 × 1,000 signal arrays** by SHA-256. Of these, 144 span multiple labels (2,156 annotation rows), so per-class distinct counts overlap. Preserve all labels. For sensitivity, each annotation receives the reciprocal of the full-split multiplicity of its waveform, including copies in other classes. Following the [source audit](tuev-source-attribution-20261213.md), start with 368-row blocks. Assign all copies to the first occurrence's block, which reassigns 11,890 rows and leaves 77 nonempty blocks. Resample those 77 blocks jointly across all models, seeds and weights with replacement (10,000 draws, RNG 20261215). The manifest lacks a row-to-subject key. Blocks approximate local dependence, and intervals are conditional on the four fitted checkpoints. Patient-level and training-run uncertainty remain unknown.

## Reproduction and verification

Use the original unmodified local cache directories `op-source-attribution-20261213` and `op-mechanism-grid-20261214` below the maintenance root. Only aggregates are published. Run from the repository root with a fresh output path.

```sh
python3 scripts/experiments/v6_bridge.py --maintenance .local/workspace/maintenance --out /tmp/tuev-bridge-replay.json
python3 -m pytest -q tests/test_v6_bridge.py
```

- The [input checker](../../scripts/experiments/v6_bridge_inputs.py) binds the cache, checkpoint, logit, feature and probe digests to prior receipts. Four κ values (s0 0.6846/0.6164, s2 0.7134/0.6991, rotation/identity) and all class recalls matched. All 3,243 distinct waveforms were reprocessed and mapped back to all rows. X001–003, F001–005, persistence, slow cycles and probe targets matched exactly. No models were retrained or run again.
- The [analysis](../../scripts/experiments/v6_bridge.py) uses block cross-products for paired least squares. An independent row-wise weighted least-squares check reproduced the eight adjusted focal estimates, bootstrap endpoints and class/stratum means to within 2 × 10⁻¹². All eight [fixture tests](../../tests/test_v6_bridge.py) passed. Mac mini CPU, one BLAS thread, Python 3.12, NumPy 2.5.1, 26 s for the end-to-end analysis, zero GPU hours.
