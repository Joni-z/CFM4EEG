# How much does TUEV repetition change the overall token and classification comparisons?

**The two token probe differences remain positive under equal waveform weighting. Their estimates shrink to +0.114 and +0.098. The corresponding classification intervals include zero.** This [post hoc plan](v6-readout-sensitivity-plan.md) followed the [audit of repeated signals](v6-support.md). It leaves the [original feature profile](feature-profile-tuev-20261213.md) and [within-class analysis](v6-bridge.md) unchanged.

The same four separately trained two-axis classifiers and frozen linear probes supply both endpoints. Train and validation stay fixed. For testing, 29,421 annotations map to 3,243 unique waveforms. A waveform may have several labels. Keep every annotation and assign it weight 1 or the reciprocal of its waveform's total count. Assign all copies to the first occurrence's 368-row block, leaving 77 resampling units. Draw 77 units with replacement 10,000 times, paired across arms, seeds and weights (NumPy default RNG 20261215). These are descriptive percentile intervals for the particular fitted models. Blocks approximate local dependence. They do not identify subjects or independent training runs.

| Weighting | Seed | Token R² rotation / identity | ΔR² [95%] | κ rotation / identity | Δκ [95%] |
|---|---:|---:|---:|---:|---:|
| Annotation | 0 | 0.22385 / 0.06831 | +0.1555 [+0.0015, +0.2544] | 0.68460 / 0.61639 | +0.0682 [−0.0237, +0.1649] |
| Annotation | 2 | 0.23913 / 0.09741 | +0.1417 [+0.0492, +0.2036] | 0.71335 / 0.69908 | +0.0143 [−0.0250, +0.0579] |
| Waveform | 0 | 0.20438 / 0.09036 | +0.1140 [+0.0001, +0.1993] | 0.65073 / 0.61022 | +0.0405 [−0.0301, +0.1158] |
| Waveform | 2 | 0.21539 / 0.11734 | +0.0980 [+0.0163, +0.1596] | 0.65169 / 0.63075 | +0.0209 [−0.0129, +0.0581] |

For every draw, recompute the weighted target variance and mean squared error for each of 18 PAC summaries, clip each R² at zero and average the 18 scores. Recompute Cohen κ using the weighted truth and prediction margins and observed agreement. Differences subtract identity from rotation before rounding. All 10,000 draws were valid in every comparison. The seed-0 waveform-weighted readout lower endpoint is near zero. Its last digit is sensitive to resampling noise. Both κ point differences are positive, with intervals also compatible with a small loss. These results do not establish a causal role for PAC readout.

## Replay

Use the [same private inputs](v6-bridge.md) and a fresh output filename. The [script](../../scripts/experiments/v6_readout_sensitivity.py) uses the audited [loader](../../scripts/experiments/v6_bridge_inputs.py), which verifies hashes and replays measured scores. Row-wise scikit-learn checks on every point estimate and ten fixed draws per model and weighting agreed to within 3.3 × 10⁻¹⁴. Two complete CPU passes were byte-identical. The [aggregate](v6-readout-sensitivity.json) includes the individual model intervals and digests. See also the [synthetic tests](../../tests/test_v6_readout_sensitivity.py).

```sh
export OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python3 scripts/experiments/v6_readout_sensitivity.py --out /tmp/tuev-readout-replay.json
cmp /tmp/tuev-readout-replay.json experiments/audits/v6-readout-sensitivity.json
```
