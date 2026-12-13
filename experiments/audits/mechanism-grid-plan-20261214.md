# TUEV mechanism grid: plan (2026-12-14)

Written and pushed before any TUEV test-set statistic of this audit was computed. Raw TUEV train and validation signals are not on the Mac mini, so the indicator thresholds below come from synthetic signals only, and the coupling gate from the train-split Tang features. The test signals had been used before for the operator trace figure and the source-attribution logits; no mechanism indicator had been computed on them.

## Question

Measured PAC has three mechanisms (`papers/icml2027/evidence/pac-origins-20261213.md`): **N** nested rhythms (two oscillations, sustained, non-harmonic), **W** the non-sinusoidal waveform of one rhythm (harmonic), **T** sharp transients (brief, broadband phase alignment). The [source-attribution audit](tuev-source-attribution-20261213.md) measured the source columns (pathological SPSW/GPED/PLED, normal BCKG, non-brain EYEM/ARTF). This audit fills the mechanism rows on the TUEV test set (29,421 windows, 16 channels) and adds one post hoc control for Q3 of that audit.

## Unit, coupling and gate

A unit is a (window, channel, band pair) for the three Tang pairs δ→β, θ→γ, α→γ (bands [0.5,4), [4,8), [8,13), [13,30), [30,45) Hz; rectangular FFT masks; analytic signal by doubling positive bins). Coupling strength is the stored Tort MI X001–X003. A unit is **coupled** when its MI is at least the 90th percentile of the train split over windows and channels: 0.02387, 0.003612, 0.001480. For comparison, the 95th percentile of the same MI on synthetic 1/f noise with uncoupled oscillations is about 0.014, 0.004, 0.0015, so the gate sits at or above the estimator's noise floor for δ→β and at it for the other two pairs. A 75th-percentile gate (0.01153, 0.002187, 0.0009208) is run as a sensitivity check.

The α→γ pair cannot hold a full nested coupling: the γ band is 15 Hz wide, so amplitude modulation faster than 7.5 Hz falls outside it.

## Indicators (`scripts/experiments/mechanism_indicators.py`)

- **Persistence** (N, W against T). Contribution of each 0.25 s patch to the window's mean-vector coupling, Σ_t (A_fast − mean A_fast)·exp(iφ_slow) projected on the direction of the window total (Canolty et al. 2006). Persistence is the participation ratio of the positive patch contributions: the effective number of patches, 1 to 20.
- **Broadband alignment** (T). Seven narrow sub-bands from 2 to 45 Hz. A sub-band is elevated at time t when its amplitude is at least twice its window median; B(t) is the length of the sum of unit phasors of the elevated sub-bands (0 to 7). The indicator is the mean of B(t) weighted by the positive instantaneous coupling contribution: how many bands are elevated and phase-aligned at the moments that carry the coupling (Kovach et al. 2018; Aru et al. 2015).
- **Harmonicity** (W against N). Carrier-envelope phase locking: once per slow cycle, the phase of the fast-band analytic signal at its largest amplitude in that cycle; resultant length over cycles and the Rayleigh statistic cycles × length². A fast band made of harmonics repeats the same waveform every cycle; a separate oscillation gives uniform phases. This asks the question of the time-locked index (Dellavale et al. 2020) and of the phase-phase criterion of Giehl et al. 2021. It is our adaptation: the first version, a time-locked index anchored on the slow phase, did not separate W from N on synthetic signals (jitter of the slow phase is multiplied by the harmonic order) and was dropped. Units with fewer than four slow cycles have no harmonicity. Waveform sharpness and asymmetry (Cole et al. 2017) are not computed.

## Row rule

| Row | Rule |
|---|---|
| T | persistence ≤ 6 and broadband ≥ 1.2 |
| W | persistence ≥ 10 and Rayleigh ≥ 4.6 (p < 0.01) |
| N | persistence ≥ 10, Rayleigh ≤ 3.0 (p > 0.05) and broadband ≤ 0.6 |
| unassigned | every other coupled unit |

Thresholds were set by eye on the calibration split (seed 1) and frozen before the evaluation split (seed 2) was generated. Periodic sharp waves are sustained and locked, so they count as W; only isolated events are T.

## Synthetic validation (`scripts/experiments/mechanism_synthetic.py`)

5 s at 200 Hz on 1/f noise, SNR 0–20 dB, 600 signals per class: N (slow phase modulating a separate fast oscillation, one of the three pairs), W (sawtooth, arch-shaped or periodic sharp wave, no fast oscillation), T (one or two spikes, biphasic sharp waves or decaying steps on background with an uncoupled α rhythm), noise (1/f, half with uncoupled slow and amplitude-modulated fast oscillations). N and noise are judged on their generating pair, W and T on all three. Evaluation split, coupled units only:

| Pair | True class | N | W | T | unassigned | Recall | Precision of the row |
|---|---|---:|---:|---:|---:|---:|---:|
| δ→β | N | 133 | 1 | 0 | 14 | 0.90 | 0.94 |
| δ→β | W | 5 | 44 | 1 | 20 | 0.63 | 0.98 |
| δ→β | T | 0 | 0 | 111 | 5 | 0.96 | 0.99 |
| δ→β | noise | 4 | 0 | 0 | 1 | | |
| θ→γ | N | 204 | 2 | 0 | 8 | 0.95 | 0.65 |
| θ→γ | W | 97 | 35 | 0 | 52 | 0.19 | 0.95 |
| θ→γ | T | 4 | 0 | 34 | 18 | 0.61 | 1.00 |
| θ→γ | noise | 8 | 0 | 0 | 4 | | |
| α→γ | N | 83 | 1 | 0 | 2 | 0.97 | 0.55 |
| α→γ | W | 61 | 74 | 0 | 55 | 0.39 | 0.99 |
| α→γ | T | 3 | 0 | 19 | 19 | 0.46 | 1.00 |
| α→γ | noise | 3 | 0 | 0 | 0 | | |

Consequences, fixed here:

- **δ→β is the headline pair.** All three rows separate there (accuracy among assigned units 0.96 on both splits).
- **For θ→γ and α→γ the harmonicity indicator fails.** Most coupled W units are not detected as locked and fall into N. In those pairs a unit assigned W or T can be trusted (precision ≥ 0.95), the N row cannot: it is reported as "sustained, not locked (N or undetected W)" and no nested reading is drawn from it.
- **Coupled noise falls into N** in every pair (2–6% of noise units pass the gate). N occupancy is therefore an upper bound on nested coupling everywhere, and by itself is not evidence of physiological nesting.

## Statistics on the TUEV test set

Every interval is a 95% percentile interval from the block bootstrap of the earlier audits: contiguous blocks of 368 test windows, 2,000 resamples, seed 20261213, the same draw for every statistic.

1. **Occupancy.** Among coupled units, the share in N, W, T and unassigned: per class, per source (units pooled over the source's classes) and overall, per pair and with the three pairs pooled. Also the share of units that are coupled, and the joint share of each row × source cell among all coupled units.
2. **PAC share.** Per pair, the sum of MI over the units of a cell divided by the sum of MI over all test units of that pair, with uncoupled units as their own bin; the same within each class and source.
3. **Label information per row.** Per pair, a window takes the row that holds at least half of the MI of its coupled channels; other windows with a coupled channel are "mixed", windows without one "uncoupled". Within each row, one-vs-BCKG ROC AUC of a class-weighted L2 logistic regression (C = 0.1) on the 18 channel summaries of X001–X003, cross-fitted inside the test set over five contiguous fifths (z-scoring and fit on four, scores on the fifth; out-of-fold scores pooled). Reported for each class and the two pooled sources when the row holds at least 50 positive and 50 BCKG windows; the same design on all windows is the reference. This is descriptive: models are fit on test data, fifths can share subjects at their borders, and the row assignment itself depends on the signal.
4. **Optional, if time allows.** Per row, the tokenizer readout R² of X001–X003 from the stored Task A predictions (rotation and identity, seeds 0 and 2), with the row's own target variance.

Interpretation rules:

- A row **dominates** a class or source when its occupancy exceeds each other row's and the bootstrap interval of each difference excludes zero. Unassigned is reported and never counted as a row.
- A row **carries label information** for a class when the interval of its AUC lies above 0.5.
- Claims about N against W use δ→β only. Every cell is reported, including empty ones and nulls.

## Same-class coupling swap (post hoc control for source-attribution Q3)

Q3 gave each test window the coupling tensor of a random other window and the model collapsed for every class; that cannot tell "uses its own PAC" from "needs a coupling tensor that fits its tokens". This control was not in the source-attribution plan and is post hoc. The frozen rotation checkpoints rot-s0 and rot-s2 are run with `pac_token_mode="sample_shuffle"` on single-class batches: each class's test windows are permuted (seed 20261213), cut into batches of 32, and each window receives the coupling tensor of the preceding window of its batch, a different window of the same class. Outputs return to the original order (`scripts/experiments/source_attribution_logits.py --coupling same_class`; the `real` and `shuffled` paths are unchanged). Check: real coupling on five batches per class reproduces the stored natural-order logits.

Reported per seed with the same bootstrap: κ, per-class recall and one-vs-rest AUC for real, same-class swap, random swap and identity, and the differences real − same-class, same-class − random, same-class − identity. Reading:

- same-class − random positive with an interval excluding zero in both seeds: the collapse under random swap came from coupling of the wrong class, not from losing the window's own coupling.
- real − same-class positive with an interval excluding zero in both seeds, for recall or AUC of a class: the model uses that window's own coupling beyond what is typical of its class.
- The donor is chosen with the label, so the swapped tensor carries class-typical structure; the control bounds the window-specific part only.

## Compute

Mac mini CPU only, at most six cores. No GPU, no 145, no Torch.
