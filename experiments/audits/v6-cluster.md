# S3 | What do unassigned TUEV coupling measurements look like?

[Fixed exploratory plan](v6-cluster-plan.md) at `d771fb3` · [aggregate output and SHA-256 receipts](v6-cluster.json) · [implementation](../../scripts/experiments/v6_cluster.py)

**Finding.** Most of the previously unassigned pathological measurements fall into profiles with longer persistence and stronger recurrence. Under the fixed three-profile partition the two longer profiles together account for 89.1% of this residual group after correcting for exact waveform repeats (81.4% under annotation weights). The split into three profiles is sensitive to the features and gate. It does not identify three underlying generators.

## Inputs and method

Using the prior [grid](tuev-mechanism-grid-20261214.md), 52,202 of 470,736 annotation–channel units clear the training q90 gate for δ–β. Exact SHA-256 grouping of 29,421 test annotations gives 3,243 distinct 16-channel waveforms. Of these, 1,227 contribute 5,246 unique gated waveform–channel pairs. Over the q75 sensitivity sample of 12,806 such pairs, recomputed persistence agrees to within 0.000001 patch. The archived MI matches the gated feature array and the six class counts and row shares replay. Labels are used for tabulation only.

For each distinct gated pair take persistence, broadband alignment, carrier resultant length and the peak normalized real autocorrelation of the complex patch contributions at lags 2–8. The contributions use the whole-window centered β envelope and δ phase, independent of learned weights. Standardize over distinct pairs. For 649 pairs with fewer than four cycles, impute the carrier length by the median (0.3603). Fit k-means with 30 starts, seed 1215. Order profiles by increasing persistence. Means below include imputation. Observed quartiles and counts for all partitions are in the JSON.

| Profile | Unique pairs | Missing carrier | Persistence (patches) | Broadband | Carrier | Recurrence |
|---|---:|---:|---:|---:|---:|---:|
| A | 1,382 | 519 | 5.32 | 1.919 | 0.367 | 0.136 |
| B | 2,472 | 130 | 10.91 | 1.145 | 0.267 | 0.372 |
| C | 1,392 | 0 | 12.03 | 1.146 | 0.609 | 0.407 |

## Distribution by label

Each instance of a repeated waveform receives inverse multiplicity weight. This gives each distinct waveform–channel pair total weight one. All annotation labels are retained. The unit is a gated channel, not a patient. Parentheses report percentile 95% intervals for A, conditional on the partition, from 2,000 whole-waveform bootstrap draws. The JSON gives all profile intervals. There were two draws without SPSW support. The other groups retained every draw.

| Group | Distinct waveforms | A, % (95% interval) | B, % | C, % | A, % by annotation |
|---|---:|---:|---:|---:|---:|
| GPED | 519 | 21.2 (17.1–25.4) | 47.7 | 31.1 | 26.8 |
| PLED | 517 | 9.3 (7.2–11.4) | 63.0 | 27.7 | 9.7 |
| SPSW | 8 | 64.3 (20.0–94.1) | 28.6 | 7.1 | 48.5 |
| BCKG | 123 | 91.2 (87.0–94.4) | 7.5 | 1.3 | 91.9 |
| EYEM | 9 | 72.7 (33.3–100) | 9.1 | 18.2 | 59.1 |
| ARTF | 63 | 59.2 (42.1–77.0) | 35.6 | 5.2 | 50.7 |
| Pathological, unassigned | 1,005 | 10.9 (8.8–13.2) | 60.3 | 28.8 | 18.6 |

## Stability and interpretation

For each k, refit normalization, imputation and clustering on each of 100 waveform bootstrap draws with 10 starts. Compare the reference partition and refit on omitted waveforms by adjusted Rand index (ARI). Ranges are empirical 2.5th–97.5th percentiles. All three choices clear the plan's stability criteria.

| k | Median ARI (range) | Silhouette | Units |
|---|---:|---:|---|
| 2 | 0.972 (0.905–0.996) | 0.393 | 1,538 / 3,708 |
| 3, fixed | 0.954 (0.899–0.984) | 0.311 | 1,382 / 2,472 / 1,392 |
| 4 | 0.909 (0.761–0.969) | 0.283 | 720 / 1,428 / 1,879 / 1,219 |

Removing the carrier coordinate gives ARI 0.270 against the three-profile partition. Re-estimating at q75 gives ARI 0.380 on the q90 units. The latter two profiles differ most in carrier locking. The choice of k is descriptive. A and B contain different fractions of missing carrier values. The data support a contrast in persistence and recurrence, with uncertain fine subdivisions. All outcomes are post hoc. Waveforms may share a recording or a patient, so these intervals do not estimate patient-level uncertainty. Neither classifier performance nor mechanism identity is estimated here.

## Reproduction

Mac mini CPU, Python 3.12.4 with NumPy 2.5.1 and scikit-learn 1.9.1. Run from the repository root with access to the two earlier caches. The output must be a fresh path. Two consecutive executions produced byte-identical aggregate JSON. The tests cover deterministic recurrence, the held-out transformation and label-preserving duplicate weights.

```sh
OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 .local/workspace/venv/bin/python scripts/experiments/v6_cluster.py --output /tmp/v6-cluster-replay.json
.local/workspace/venv/bin/python -m pytest -q tests/test_v6_cluster.py
```
