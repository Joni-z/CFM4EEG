# S2 · ISRUC sleep contrast · 2026-12-15

**The planned comparison did not resolve an increase in the 30 s slow–sigma candidate rate during N2+N3 relative to wake.** The mean paired difference was +0.0365 percentage points (95% subject bootstrap interval −0.0655 to +0.1261, Holm-adjusted p = 0.50). The detector recognized 598 of 600 synthetic signals with eight aligned packets but only 17 of 600 with two. The low observed rates cannot establish how often physiological nesting occurred.

[Fixed analysis plan](v6-sleep-plan.md) · [Full aggregate data and file hashes](v6-sleep.json) · [Independent calculation](v6-sleep-verification.json)

## Cohort and comparisons

The accepted ISRUC Subgroup I cache has 30 s epochs, six channels and 200 Hz sampling. All 69,420 training epochs were used to fix separate 90th- and 75th-percentile Tort MI thresholds per protocol. Validation data were held aside. The held-out sample comprises 435 sequences of 20 epochs across 10 subjects, totaling 8,700 epochs. Sequence lengths by subject came from the original preprocessing log and numeric sort in the archived code, as specified in the plan. Manifest, signal and label hashes, dimensions and class counts matched. No units were excluded. This analysis reuses an established test set. No neural model was trained.

For the 30 s analysis, a candidate requires MI at or above the training threshold, eight complete cycles, six sigma maxima separated by ≥0.75 s, resultant length of slow phase at these maxima ≥0.80 and sigma selectivity ≥1.25. The two final thresholds came from synthetic calibration, with 28 of 54 pairs satisfying the false-positive criterion. The slow band spans [0.5,1.25) Hz and sigma spans [11,16) Hz. The six maxima measure a repeated pattern. They need not represent six distinct spindles.

### Held-out 30 s results, q90

A unit is a channel–epoch. Counts pool units. Means and intervals weight subjects equally, so the percentages can differ from ratios of pooled counts. The last row pools N2 and N3 within each subject.

| Stage | Valid | Gated | Candidates | Candidate rate among valid, % [95% CI] | Mean MI × 1,000 [95% CI] |
|---|---:|---:|---:|---:|---:|
| Wake | 8,088 | 985 | 5 | 0.0505 [0, 0.1194] | 2.856 [2.620, 3.117] |
| N1 | 6,186 | 457 | 0 | 0 [0, 0] | 2.374 [2.133, 2.637] |
| N2 | 18,720 | 1,660 | 26 | 0.1305 [0.0355, 0.2353] | 2.545 [2.228, 2.907] |
| N3 | 10,848 | 1,486 | 0 | 0 [0, 0] | 2.788 [2.413, 3.201] |
| REM | 8,358 | 640 | 0 | 0 [0, 0] | 2.538 [2.178, 2.953] |
| All | 52,200 | 5,228 | 31 | 0.0595 [0.0223, 0.1013] | 2.650 [2.377, 2.939] |
| N2+N3 | 29,568 | 3,146 | 26 | 0.0869 [0.0235, 0.1596] | 2.650 [2.326, 2.978] |

The two prespecified differences use N2+N3 minus wake. Percentile intervals use 10,000 bootstrap samples of subjects (seed 20261217). Exact two-sided sign-flip tests of the means use all 1,024 sign combinations, assuming independent subjects and symmetric differences under the null. Holm adjustment covers the two contrasts. Each contrast uses ten paired subjects. With all observed counts zero the bootstrap is degenerate and provides no useful upper bound.

| Contrast | Mean | SD | 95% CI | Raw p | Holm p |
|---|---:|---:|---:|---:|---:|
| Candidate rate, percentage points | +0.0365 | 0.1604 | [−0.0655, +0.1261] | 0.50 | 0.50 |
| MI × 1,000 | −0.2061 | 0.5370 | [−0.4971, +0.1253] | 0.25 | 0.50 |

At q75 there were 40 candidates among 52,200 valid units. The paired rate difference was +0.0661 percentage points [−0.0493, +0.1789]. The N2 concentration at q90 (26 of 31) is descriptive. The planned comparison pools N2 with N3 and the two intervals above include zero.

### Window and gate checks

Each 5 s unit is one channel of one of six non-overlapping pieces per epoch. The two 5 s protocols use the [earlier mechanism rule](mechanism-grid-plan-20261214.md). Its N row requires four complete slow cycles, high persistence, low broadband alignment and low carrier locking. The 30 s packet rule uses different indicators. The rows below are pooled counts, with fractions conditional on passing the MI gate. All 313,200 short units and 52,200 full units were valid in each applicable protocol.

| Pair and window | Gate | MI threshold | Gated | Enough cycles among gated | N or candidate among gated |
|---|---|---:|---:|---:|---:|
| δ–β, 5 s | q90 | 0.015646 | 26,891 | 23,467 (87.27%) | 99 (0.368%) |
| δ–β, 5 s | q75 | 0.010189 | 66,713 | 60,580 (90.81%) | 1,101 (1.650%) |
| Slow–sigma, 5 s | q90 | 0.021070 | 31,059 | 7,965 (25.64%) | 460 (1.481%) |
| Slow–sigma, 5 s | q75 | 0.015077 | 76,371 | 21,433 (28.06%) | 1,657 (2.170%) |
| Slow–sigma, 30 s | q90 | 0.004705 | 5,228 | 5,228 (100.00%) | 31 (0.593%) |
| Slow–sigma, 30 s | q75 | 0.003162 | 13,039 | 13,039 (100.00%) | 40 (0.307%) |

At q90 the short δ–β counts were 99 N, 150 waveform, 3,971 transient and 22,671 unassigned. Slow–sigma counts were 460, 1, 2,591 and 28,007 respectively. The δ–β bands and decision rule match the TUEV analysis. Montage, preprocessing passband and numeric MI thresholds differ. Direct ranking across data sets or across the two detector types would confound those changes.

## Synthetic detection checks

Calibration and evaluation use separate random streams (20261215 and 20261216). Each entry gives the number classified into N (5 s) or as a candidate (30 s) among **all 600** generated signals per family on the independent evaluation split at q90. The aggregate JSON gives counts below gate, gated confusion tables and Wilson intervals. Short-window packet controls contain two packets. Full-epoch controls contain eight except in the sparse test. The negative packet control randomizes packet times.

| Synthetic family | δ–β, 5 s | Slow–sigma, 5 s | Slow–sigma, 30 s |
|---|---:|---:|---:|
| Sustained modulation | 555 | 260 | 593 |
| Aligned packets | 0 | 0 | 598 |
| Two aligned packets in 30 s | — | — | 17 |
| Random packets | 0 | 0 | 14 |
| Sawtooth | 46 | 2 | 0 |
| Repeated sharp waves | 15 | 0 | 0 |
| Isolated sharp waves | 0 | 1 | 0 |
| Coloured noise | 0 | 1 | 0 |

The criterion was at least 60% unconditional sensitivity and at most 5% unconditional false positives in every negative family. The 30 s rule qualified for sustained modulation (98.83%, Wilson 95% CI 97.61–99.43%) and eight aligned packets (99.67%, 98.79–99.91%). Its highest false-positive rate was 2.33% [1.39%, 3.88%] on random packets. For two packets sensitivity fell to 2.83% [1.78%, 4.49%]. Actual false-positive rates in sleep are unknown.

Neither 5 s rule qualified here. The δ–β rule had 92.50% sensitivity to sustained modulation but a 7.67% false-positive rate on sawtooth controls. The slow–sigma rule detected 43.33% of sustained positives. Both missed all two-packet positives. These stress tests used the ISRUC thresholds, nominal passband and a changed synthetic family mix. They supplement the prior TUEV simulation. The physiological frequency of nesting remains unresolved.

## Reproduction and verification

Torch CPU partition `cs` ran jobs 26682426 (gates), 26682482 (controls), 26682530 (test) and 26682620 (verification), all completed with exit status 0. The first three used 8 CPUs and the last used 1 CPU. Python 3.12.13 and NumPy 2.0.2 were used. The replay also uses SciPy. No GPU was requested. The source and plan hashes accompany [the results](v6-sleep.json).

Run from the repository root with `ISRUC_CACHE` set to the accepted directory and `S2_WORK` set to a new private output directory. The application refuses to overwrite previous measurements. Keep `private-*.npz` in private storage.

```sh
set -eu
umask 077
mkdir "$S2_WORK"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
E=scripts/experiments
P=experiments/audits/v6-sleep-plan.md
python3 -m unittest tests.test_v6_sleep
python3 "$E/v6_sleep_measure.py" --data "$ISRUC_CACHE" --plan "$P" --out "$S2_WORK/train-gates.json" --workers 8
python3 "$E/v6_sleep_controls.py" --gates "$S2_WORK/train-gates.json" --out "$S2_WORK" --workers 8
python3 "$E/v6_sleep.py" --data "$ISRUC_CACHE" --plan "$P" --work "$S2_WORK" --workers 8
python3 "$E/v6_sleep_verify.py" --data "$ISRUC_CACHE" --work "$S2_WORK"
```

Five unit tests passed. The [secondary calculation](../../scripts/experiments/v6_sleep_verify.py) recalculated all 52,200 full-window MI, cycle, selectivity and phase concentration values using real FFTs, time-domain flank energies and SciPy peak detection. The maximum absolute discrepancy across these indicators was below 1e−14. Both gate-specific stage counts, planned contrast estimates, intervals and p values reproduced. On 600 evenly spaced 5 s samples the historical δ–β implementation reproduced MI and row assignments. The replay result binds the JSON by SHA-256. Future Slurm job IDs and environment metadata will change its byte hash.
